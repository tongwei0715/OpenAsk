package com.wangzan101.mika.voice.ondevice

import android.os.Build
import com.k2fsa.sherpa.onnx.OfflineTts
import com.k2fsa.sherpa.onnx.OfflineTtsConfig
import com.k2fsa.sherpa.onnx.OfflineTtsModelConfig
import com.k2fsa.sherpa.onnx.OfflineTtsVitsModelConfig
import com.wangzan101.mika.core.model.TtsResponse
import com.wangzan101.mika.voice.model.VoiceErrorCategory
import com.wangzan101.mika.voice.model.VoiceModelError
import java.io.ByteArrayOutputStream
import java.io.File
import kotlin.coroutines.cancellation.CancellationException
import kotlin.math.roundToInt
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/**
 * Process-shared manager for offline `sherpa-onnx` TTS models (`OfflineTts`).
 * Models stay cached after first synthesis, release synchronously on memory pressure or pack removal,
 * and evict automatically after [idleMs] of inactivity to reclaim native C++ heap.
 */
class SherpaOnnxTtsEngines(
    private val abiSupported: () -> Boolean = { ABI in Build.SUPPORTED_ABIS },
    private val synthesizer: ((InstalledVoicePack, String, Float) -> Pair<FloatArray, Int>)? = null,
    private val scope: CoroutineScope = CoroutineScope(SupervisorJob() + Dispatchers.Default),
    private val idleMs: Long = IDLE_MS,
) {
    private inner class Holder(
        val packId: String,
        val version: Int,
        val dir: File,
        private val tts: OfflineTts,
    ) {
        private val stateLock = Any()
        private val generateLock = Any()
        private var inFlight = 0
        @Volatile private var retired = false
        @Volatile private var closed = false
        private var idleJob: Job? = null

        val isRetired: Boolean get() = retired || closed

        fun generate(text: String, speed: Float): Pair<FloatArray, Int>? {
            synchronized(stateLock) {
                if (retired || closed) return null
                inFlight++
                idleJob?.cancel()
                idleJob = null
            }
            return try {
                synchronized(generateLock) {
                    if (closed) null
                    else tts.generate(text = text, sid = 0, speed = speed).let { it.samples to it.sampleRate }
                }
            } finally {
                val closeNow = synchronized(stateLock) {
                    inFlight--
                    if (retired && !closed && inFlight == 0) {
                        true
                    } else {
                        if (!retired && !closed) scheduleIdleLocked()
                        false
                    }
                }
                if (closeNow) releaseAsync()
            }
        }

        fun retire() {
            val closeNow = synchronized(stateLock) {
                if (retired || closed) return
                retired = true
                idleJob?.cancel()
                idleJob = null
                inFlight == 0
            }
            if (closeNow) releaseAsync()
        }

        private fun releaseAsync() {
            scope.launch {
                synchronized(generateLock) {
                    if (!closed) {
                        closed = true
                        runCatching { tts.release() }
                    }
                }
            }
        }

        private fun scheduleIdleLocked() {
            if (idleMs <= 0L) return
            idleJob?.cancel()
            idleJob = scope.launch {
                delay(idleMs)
                evictIfSame(packId, this@Holder)
            }
        }
    }

    private val lock = Any()
    private val holders = HashMap<String, Holder>()

    fun isAbiSupported(): Boolean = abiSupported()

    suspend fun synthesizeWav(pack: InstalledVoicePack, text: String, speed: Float?): TtsResponse {
        if (!abiSupported()) {
            throw VoiceModelError.OnDeviceFailed("sherpa-onnx TTS needs $ABI")
        }
        if (!OnDeviceCatalog.isTtsFamily(pack.entry.family)) {
            throw VoiceModelError.OnDeviceFailed("unsupported offline TTS family: ${pack.entry.family}")
        }
        val trimmed = text.trim()
        if (trimmed.isEmpty()) {
            throw VoiceModelError.Protocol(VoiceErrorCategory.PROTOCOL_ERROR, "TTS text is blank")
        }
        // Pure punctuation / emoji / symbol chunks (e.g. "---" or "🎉") can cause ONNX empty-audio failures
        // during multi-chunk read-aloud; synthesize a 40ms silent frame without loading native models.
        if (trimmed.none { it.isLetterOrDigit() }) {
            val sampleRate = SILENT_SAMPLE_RATE
            val samples = FloatArray((sampleRate * SILENT_DURATION_MS / 1000L).toInt())
            return TtsResponse(
                bytes = floatSamplesToWav(samples, sampleRate),
                mime = "audio/wav",
                sampleRate = sampleRate,
                durationMs = SILENT_DURATION_MS,
            )
        }
        val normalizedSpeed = speed?.takeIf { it.isFinite() && it > 0f }?.coerceIn(0.25f, 4.0f) ?: 1.0f

        val (samples, sampleRate) = withContext(Dispatchers.Default) {
            try {
                synthesizer?.invoke(pack, trimmed, normalizedSpeed)
                    ?: generateWithRetry(pack, trimmed, normalizedSpeed)
            } catch (e: CancellationException) {
                throw e
            } catch (e: VoiceModelError) {
                throw e
            } catch (e: OutOfMemoryError) {
                throw VoiceModelError.OnDeviceFailed("out of memory running ${pack.entry.id}", e)
            } catch (e: UnsatisfiedLinkError) {
                throw VoiceModelError.OnDeviceFailed("sherpa-onnx native library unavailable", e)
            } catch (e: Throwable) {
                throw VoiceModelError.OnDeviceFailed(e.message ?: "offline TTS failed for ${pack.entry.id}", e)
            }
        }

        if (samples.isEmpty() || sampleRate <= 0) {
            throw VoiceModelError.OnDeviceFailed("sherpa-onnx produced empty audio")
        }
        val wav = floatSamplesToWav(samples, sampleRate)
        val durationMs = (samples.size * 1000L / sampleRate).coerceAtLeast(1L)
        return TtsResponse(
            bytes = wav,
            mime = "audio/wav",
            sampleRate = sampleRate,
            durationMs = durationMs,
        )
    }

    fun release() {
        val current = synchronized(lock) { holders.values.toList().also { holders.clear() } }
        current.forEach { it.retire() }
    }

    fun release(packId: String) {
        synchronized(lock) { holders.remove(packId) }?.retire()
    }

    private fun evictIfSame(packId: String, holder: Holder) {
        val removed = synchronized(lock) {
            if (holders[packId] === holder) holders.remove(packId) else null
        }
        removed?.retire()
    }

    private fun generateWithRetry(pack: InstalledVoicePack, text: String, speed: Float): Pair<FloatArray, Int> {
        val first = holderFor(pack).generate(text, speed)
        if (first != null) return first
        // Holder was retired concurrently while evicted; reload once cleanly.
        return holderFor(pack).generate(text, speed)
            ?: throw VoiceModelError.OnDeviceFailed("sherpa-onnx engine closed during synthesis")
    }

    private fun holderFor(pack: InstalledVoicePack): Holder {
        var stale: Holder? = null
        synchronized(lock) {
            val existing = holders[pack.entry.id]
            if (existing != null && !existing.isRetired && existing.version == pack.entry.version && existing.dir == pack.dir) {
                return existing
            }
            if (existing != null) stale = holders.remove(pack.entry.id)
        }
        stale?.retire()

        val loaded = loadHolder(pack)
        var duplicate: Holder? = null
        val winner = synchronized(lock) {
            val current = holders[pack.entry.id]
            if (current != null && !current.isRetired && current.version == pack.entry.version && current.dir == pack.dir) {
                duplicate = loaded
                current
            } else {
                holders.put(pack.entry.id, loaded)?.let { duplicate = it }
                loaded
            }
        }
        duplicate?.takeIf { it !== winner }?.retire()
        return winner
    }

    private fun loadHolder(pack: InstalledVoicePack): Holder {
        pack.entry.files.map { File(pack.dir, it.name) }.firstOrNull { !it.isFile }?.let {
            throw VoiceModelError.PackMissing(pack.entry.id)
        }
        fun requiredPath(role: String): String =
            pack.entry.files.firstOrNull { it.role == role }?.let { File(pack.dir, it.name).path }
                ?: throw VoiceModelError.PackMissing(pack.entry.id)

        val ruleFsts = RULE_FST_ROLES.mapNotNull { role ->
            pack.entry.files.firstOrNull { it.role == role }?.let { File(pack.dir, it.name).path }
        }.joinToString(",")

        val vits = OfflineTtsVitsModelConfig(
            model = requiredPath("model"),
            lexicon = requiredPath("lexicon"),
            tokens = requiredPath("tokens"),
        )
        val modelConfig = OfflineTtsModelConfig(
            vits = vits,
            numThreads = EngineOptions.default().threads,
            debug = false,
            provider = "cpu",
        )
        val config = OfflineTtsConfig(
            model = modelConfig,
            ruleFsts = ruleFsts,
            maxNumSentences = 1,
        )
        val tts = OfflineTts(assetManager = null, config = config)
        return Holder(pack.entry.id, pack.entry.version, pack.dir, tts)
    }

    companion object {
        const val IDLE_MS = 3 * 60_000L
        private const val SILENT_SAMPLE_RATE = 22050
        private const val SILENT_DURATION_MS = 40L
        private const val ABI = "arm64-v8a"
        private val RULE_FST_ROLES = listOf("phone_fst", "date_fst", "number_fst", "heteronym_fst")
        val shared = SherpaOnnxTtsEngines()

        internal fun floatSamplesToWav(samples: FloatArray, sampleRate: Int): ByteArray {
            val pcmBytes = samples.size * 2
            val out = ByteArrayOutputStream(44 + pcmBytes)
            fun le32(v: Int) {
                out.write(v and 0xFF)
                out.write((v ushr 8) and 0xFF)
                out.write((v ushr 16) and 0xFF)
                out.write((v ushr 24) and 0xFF)
            }
            fun le16(v: Int) {
                out.write(v and 0xFF)
                out.write((v ushr 8) and 0xFF)
            }
            out.write("RIFF".toByteArray(Charsets.ISO_8859_1))
            le32(36 + pcmBytes)
            out.write("WAVE".toByteArray(Charsets.ISO_8859_1))
            out.write("fmt ".toByteArray(Charsets.ISO_8859_1))
            le32(16)
            le16(1) // PCM
            le16(1) // Mono
            le32(sampleRate)
            le32(sampleRate * 2)
            le16(2)
            le16(16)
            out.write("data".toByteArray(Charsets.ISO_8859_1))
            le32(pcmBytes)
            for (sample in samples) {
                val scaled = (sample.coerceIn(-1f, 1f) * 32767f).roundToInt().coerceIn(-32768, 32767)
                out.write(scaled and 0xFF)
                out.write((scaled ushr 8) and 0xFF)
            }
            return out.toByteArray()
        }
    }
}
