package com.wangzan101.mika.voice.ondevice

import android.content.ContextWrapper
import com.wangzan101.mika.about.UpdateMirror
import com.wangzan101.mika.core.model.TtsCapabilities
import com.wangzan101.mika.core.model.TtsModel
import com.wangzan101.mika.core.model.TtsRequest
import com.wangzan101.mika.core.model.TtsResponse
import com.wangzan101.mika.download.DownloadUrls
import com.wangzan101.mika.i18n.AppLanguage
import com.wangzan101.mika.voice.model.FallbackTtsModel
import com.wangzan101.mika.voice.model.FakeVoiceOwnedAccountSource
import com.wangzan101.mika.voice.model.FakeVoiceProviderAccountSource
import com.wangzan101.mika.voice.model.ResolvedAccount
import com.wangzan101.mika.voice.model.ResolvedVoiceModel
import com.wangzan101.mika.voice.model.TtsBinding
import com.wangzan101.mika.voice.model.TtsProtocol
import com.wangzan101.mika.voice.model.TtsSelectionController
import com.wangzan101.mika.voice.model.VoiceAccount
import com.wangzan101.mika.voice.model.VoiceAccountResolver
import com.wangzan101.mika.voice.model.VoiceCapability
import com.wangzan101.mika.voice.model.VoiceCatalogBackend
import com.wangzan101.mika.voice.model.VoiceCatalogStore
import com.wangzan101.mika.voice.model.VoiceErrorCategory
import com.wangzan101.mika.voice.model.VoiceModel
import com.wangzan101.mika.voice.model.VoiceModelError
import com.wangzan101.mika.voice.model.VoiceModelRef
import com.wangzan101.mika.voice.model.VoiceService
import com.wangzan101.mika.voice.model.adapters.OnDeviceTtsAdapter
import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.file.Files
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.async
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.supervisorScope
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test

class OpenAskOfflineTtsTest {

    private val ttsCatalogJson = File("src/main/assets/voice-models/tts_catalog.json").readText()

    private class MemoryCatalogBackend : VoiceCatalogBackend {
        private var saved: String? = null
        override fun read(): String? = saved
        override fun write(value: String): Boolean {
            saved = value
            return true
        }
        override fun clear() {
            saved = null
        }
    }

    @Test
    fun bundledTtsCatalogIsValidAndUrlsAreTrusted() {
        val backends = OnDeviceBackends()
        val catalog = VoicePackCatalog.parse(ttsCatalogJson, backends::supports)
        val entry = catalog.entry("melo-tts-zh-en-int8")
        assertNotNull(entry)
        entry!!
        assertEquals(SherpaOnnxBackend.ID, entry.backend)
        assertEquals(OnDeviceCatalog.FAMILY_VITS_MELO, entry.family)
        assertTrue(OnDeviceCatalog.isTtsFamily(entry.family))

        val shaRegex = Regex("^[0-9a-f]{64}$")
        val mirrors = listOf(UpdateMirror("ghfast", "GhFast", "https://ghfast.top/"))
        entry.files.forEach { file ->
            assertTrue("${file.name} sha256", shaRegex.matches(file.sha256))
            assertTrue("${file.name} size", file.size > 0L)
            val release = catalog.releaseUrl(entry, file)
            DownloadUrls.requireTrusted(release, release, mirrors, null)
            DownloadUrls.requireTrusted("https://ghfast.top/$release", release, mirrors, null)
            val upstream = catalog.upstreamUrl(entry, file)
            DownloadUrls.requireTrusted(upstream, upstream, mirrors, null)
            val hfMirror = upstream.replace("https://huggingface.co/", "https://hf-mirror.com/")
            DownloadUrls.requireTrusted(hfMirror, hfMirror, mirrors, null)
        }
    }

    @Test
    fun catalogMapsTtsPackToOnDeviceTtsBindingAndAutoExcludesIt() {
        val catalog = VoicePackCatalog.parse(ttsCatalogJson, OnDeviceBackends()::supports)
        val entry = catalog.entry("melo-tts-zh-en-int8")!!
        val model = OnDeviceCatalog.model(entry)

        assertNull(model.stt)
        assertEquals(TtsProtocol.OnDevice, model.tts?.protocol)
        assertEquals("melo-tts-zh-en-int8", model.tts?.endpoint)
        assertNull(OnDeviceAuto.pick(speechTag = "zh-CN", app = AppLanguage.SimplifiedChinese, catalog = catalog) { true })
    }

    @Test
    fun floatSamplesToWavWritesValidPcm16HeaderAndSamples() {
        val wav = SherpaOnnxTtsEngines.floatSamplesToWav(floatArrayOf(0f, 1f, -1f), 44100)
        assertEquals(44 + 6, wav.size)
        assertEquals("RIFF", String(wav, 0, 4, Charsets.ISO_8859_1))
        assertEquals("WAVE", String(wav, 8, 4, Charsets.ISO_8859_1))
        assertEquals("fmt ", String(wav, 12, 4, Charsets.ISO_8859_1))
        assertEquals("data", String(wav, 36, 4, Charsets.ISO_8859_1))

        val buf = ByteBuffer.wrap(wav).order(ByteOrder.LITTLE_ENDIAN)
        assertEquals(36 + 6, buf.getInt(4))
        assertEquals(16, buf.getInt(16))
        assertEquals(1.toShort(), buf.getShort(20))
        assertEquals(1.toShort(), buf.getShort(22))
        assertEquals(44100, buf.getInt(24))
        assertEquals(16.toShort(), buf.getShort(34))
        assertEquals(6, buf.getInt(40))
        assertEquals(0.toShort(), buf.getShort(44))
        assertEquals(32767.toShort(), buf.getShort(46))
        assertEquals((-32767).toShort(), buf.getShort(48))
    }

    @Test
    fun removingSelectedTtsPackFallsBackToSystemTts() {
        val catalog = VoicePackCatalog.parse(ttsCatalogJson, OnDeviceBackends()::supports)
        val entry = catalog.entry("melo-tts-zh-en-int8")!!
        val store = VoiceCatalogStore(MemoryCatalogBackend())
        store.installVoicePack(entry)
        store.setTtsSelection(OnDeviceCatalog.ttsRef(entry.id))

        store.removeVoicePack(entry.id)

        assertEquals(TtsSelectionController.SYSTEM_TTS_REF, store.state.value.selections.tts)
        assertTrue(store.state.value.models.isEmpty())
    }

    @Test
    fun adapterValidatesMissingFilesSynthesizesWavAndRejectsBlankText() = runBlocking {
        val root = Files.createTempDirectory("openask-tts-test").toFile()
        try {
            val pack = VoicePackEntry(
                id = "melo-tts-zh-en-int8",
                version = 1,
                backend = SherpaOnnxBackend.ID,
                family = OnDeviceCatalog.FAMILY_VITS_MELO,
                displayName = "MeloTTS (ZH/EN)",
                languages = listOf("zh", "en"),
                recommendedFor = emptyList(),
                files = listOf(
                    VoicePackFile("model.int8.onnx", "model", 4, "a".repeat(64)),
                    VoicePackFile("lexicon.txt", "lexicon", 4, "b".repeat(64)),
                    VoicePackFile("tokens.txt", "tokens", 4, "c".repeat(64)),
                ),
                license = VoicePackLicense("MIT", "LICENSE", "test"),
                upstream = "https://huggingface.co/x/y/resolve/${"0".repeat(40)}/",
            )
            val catalog = VoicePackCatalog("https://github.com/tongwei0715/OpenAsk/releases/download/v1/", listOf(pack))
            val store = VoicePackStore(root)
            var observedSpeed: Float? = null
            val engines = SherpaOnnxTtsEngines(
                abiSupported = { true },
                synthesizer = { _, _, speed ->
                    observedSpeed = speed
                    floatArrayOf(0f, 1f, -1f) to 22050
                },
            )
            val adapter = OnDeviceTtsAdapter({ catalog }, store, engines)
            val resolved = ResolvedVoiceModel(
                service = VoiceService(OnDeviceCatalog.SERVICE_ID, "On-device", VoiceAccount.None),
                model = OnDeviceCatalog.model(pack),
                account = ResolvedAccount.None,
                configurationFingerprint = "fp",
            )
            val ctx = ContextWrapper(null)

            val lazyModel = adapter.create(ctx, resolved, TtsCapabilities())
            try {
                lazyModel.synthesize(TtsRequest("你好 OpenAsk"))
                fail("expected PackMissing")
            } catch (e: VoiceModelError.PackMissing) {
                assertEquals(pack.id, e.packId)
            }

            val packDir = File(root, "${pack.id}/${pack.version}").apply { mkdirs() }
            pack.files.forEach { f -> File(packDir, f.name).writeBytes(ByteArray(f.size.toInt())) }

            val ttsModel = adapter.create(ctx, resolved, TtsCapabilities())
            val res = ttsModel.synthesize(TtsRequest("你好 OpenAsk", speed = 1.25f))
            assertEquals("audio/wav", res.mime)
            assertEquals(22050, res.sampleRate)
            assertEquals("RIFF", String(res.bytes, 0, 4, Charsets.ISO_8859_1))
            assertEquals(1.25f, observedSpeed)

            observedSpeed = null
            val silent = ttsModel.synthesize(TtsRequest("--- 🎉 ---"))
            assertEquals("audio/wav", silent.mime)
            assertEquals(40L, silent.durationMs)
            assertNull("Punctuation-only chunk should not invoke ONNX synthesizer", observedSpeed)

            try {
                ttsModel.synthesize(TtsRequest("   "))
                fail("expected Protocol error on blank text")
            } catch (e: VoiceModelError.Protocol) {
                assertEquals(VoiceErrorCategory.PROTOCOL_ERROR, e.category)
            }
        } finally {
            root.deleteRecursively()
        }
    }

    @Test
    fun fallbackTtsFailsOverToBackupWhenPackMissingOrAbiUnsupported() = runBlocking {
        val root = Files.createTempDirectory("openask-tts-failover").toFile()
        try {
            val pack = VoicePackEntry(
                id = "melo-tts-zh-en-int8",
                version = 1,
                backend = SherpaOnnxBackend.ID,
                family = OnDeviceCatalog.FAMILY_VITS_MELO,
                displayName = "MeloTTS (ZH/EN)",
                languages = listOf("zh", "en"),
                recommendedFor = emptyList(),
                files = listOf(
                    VoicePackFile("model.int8.onnx", "model", 4, "a".repeat(64)),
                    VoicePackFile("lexicon.txt", "lexicon", 4, "b".repeat(64)),
                    VoicePackFile("tokens.txt", "tokens", 4, "c".repeat(64)),
                ),
                license = VoicePackLicense("MIT", "LICENSE", "test"),
                upstream = "https://huggingface.co/x/y/resolve/${"0".repeat(40)}/",
            )
            val catalog = VoicePackCatalog("https://github.com/tongwei0715/OpenAsk/releases/download/v1/", listOf(pack))
            val store = VoicePackStore(root)
            val offlineRef = VoiceModelRef(OnDeviceCatalog.SERVICE_ID, pack.id, VoiceCapability.TTS)
            val backupRef = VoiceModelRef("system", "backup-tts", VoiceCapability.TTS)
            val offlineResolved = ResolvedVoiceModel(
                service = VoiceService(OnDeviceCatalog.SERVICE_ID, "On-device", VoiceAccount.None),
                model = OnDeviceCatalog.model(pack),
                account = ResolvedAccount.None,
                configurationFingerprint = "fp-offline",
            )
            val backupResolved = ResolvedVoiceModel(
                service = VoiceService("system", "Backup", VoiceAccount.None),
                model = VoiceModel("system", "backup-tts", "Backup TTS", tts = TtsBinding(TtsProtocol.AndroidSystem)),
                account = ResolvedAccount.None,
                configurationFingerprint = "fp-backup",
            )
            val resolvedMap = mapOf(offlineRef to offlineResolved, backupRef to backupResolved)
            val resolver = VoiceAccountResolver(FakeVoiceProviderAccountSource(), FakeVoiceOwnedAccountSource())
            val backupModel = object : TtsModel {
                override val name: String = "backup"
                override val capabilities: TtsCapabilities = TtsCapabilities()
                override suspend fun synthesize(request: TtsRequest): TtsResponse =
                    TtsResponse("backup".toByteArray(), "audio/wav", 16000, 100L)
            }
            val ctx = ContextWrapper(null)

            // 1. Missing pack at head cleanly fails over to backup instead of crashing in FallbackTtsModel.of
            val adapterMissing = OnDeviceTtsAdapter({ catalog }, store, SherpaOnnxTtsEngines(abiSupported = { true }))
            val missingChain = FallbackTtsModel.of(
                listOf(offlineRef, backupRef),
                offlineResolved,
                resolvedMap::getValue,
                resolver,
            ) { rm ->
                if (rm.model.id == pack.id) adapterMissing.create(ctx, rm, TtsCapabilities()) else backupModel
            }
            assertEquals("backup", String(missingChain.synthesize(TtsRequest("hi")).bytes))

            // 2. Installed pack on unsupported ABI throws retryable OnDeviceFailed and fails over
            val packDir = File(root, "${pack.id}/${pack.version}").apply { mkdirs() }
            pack.files.forEach { f -> File(packDir, f.name).writeBytes(ByteArray(f.size.toInt())) }
            val adapterUnsupportedAbi = OnDeviceTtsAdapter({ catalog }, store, SherpaOnnxTtsEngines(abiSupported = { false }))
            val abiChain = FallbackTtsModel.of(
                listOf(offlineRef, backupRef),
                offlineResolved,
                resolvedMap::getValue,
                resolver,
            ) { rm ->
                if (rm.model.id == pack.id) adapterUnsupportedAbi.create(ctx, rm, TtsCapabilities()) else backupModel
            }
            assertEquals("backup", String(abiChain.synthesize(TtsRequest("hi")).bytes))
        } finally {
            root.deleteRecursively()
        }
    }

    @Test
    fun floatSamplesToWavSanitizesNonFiniteSamplesAndAllNanThrowsOnDeviceFailed() = runBlocking {
        val wav = SherpaOnnxTtsEngines.floatSamplesToWav(
            floatArrayOf(Float.NaN, Float.POSITIVE_INFINITY, Float.NEGATIVE_INFINITY, 0.5f),
            22050,
        )
        val buf = ByteBuffer.wrap(wav).order(ByteOrder.LITTLE_ENDIAN)
        assertEquals(0.toShort(), buf.getShort(44))
        assertEquals(0.toShort(), buf.getShort(46))
        assertEquals(0.toShort(), buf.getShort(48))
        assertEquals(16384.toShort(), buf.getShort(50))

        val root = Files.createTempDirectory("openask-tts-nan").toFile()
        try {
            val catalog = VoicePackCatalog.parse(ttsCatalogJson, OnDeviceBackends()::supports)
            val entry = catalog.entry("melo-tts-zh-en-int8")!!
            val packDir = File(root, "${entry.id}/${entry.version}").apply { mkdirs() }
            entry.files.forEach { f -> File(packDir, f.name).writeBytes(ByteArray(4)) }
            val engines = SherpaOnnxTtsEngines(
                abiSupported = { true },
                synthesizer = { _, _, _ -> floatArrayOf(Float.NaN, Float.POSITIVE_INFINITY) to 22050 },
            )
            try {
                engines.synthesizeWav(InstalledVoicePack(entry, packDir), "你好", 1.0f)
                fail("expected VoiceModelError.OnDeviceFailed on all-non-finite audio")
            } catch (_: VoiceModelError.OnDeviceFailed) {
                // expected
            }
        } finally {
            root.deleteRecursively()
        }
    }

    @Test
    fun concurrentReleaseDuringLoadRetiresNativeHandleWithoutLeakingIntoCache() = runBlocking {
        val root = Files.createTempDirectory("openask-tts-race").toFile()
        try {
            val catalog = VoicePackCatalog.parse(ttsCatalogJson, OnDeviceBackends()::supports)
            val entry = catalog.entry("melo-tts-zh-en-int8")!!
            val packDir = File(root, "${entry.id}/${entry.version}").apply { mkdirs() }
            entry.files.forEach { f -> File(packDir, f.name).writeBytes(ByteArray(4)) }

            val enteredLoad = CountDownLatch(1)
            val finishLoad = CountDownLatch(1)
            val releasedCount = AtomicInteger(0)
            val engines = SherpaOnnxTtsEngines(
                abiSupported = { true },
                nativeLoader = {
                    enteredLoad.countDown()
                    check(finishLoad.await(5, TimeUnit.SECONDS))
                    object : NativeTtsHandle {
                        override fun generate(text: String, speed: Float) = floatArrayOf(0.25f) to 22050
                        override fun release() {
                            releasedCount.incrementAndGet()
                        }
                    }
                },
            )

            supervisorScope {
                val deferred = async(Dispatchers.IO) {
                    engines.synthesizeWav(InstalledVoicePack(entry, packDir), "你好", 1.0f)
                }
                assertTrue(enteredLoad.await(5, TimeUnit.SECONDS))
                engines.release(entry.id)
                packDir.deleteRecursively()
                finishLoad.countDown()

                try {
                    deferred.await()
                    fail("expected VoiceModelError.PackMissing when pack deleted mid-load")
                } catch (e: VoiceModelError.PackMissing) {
                    assertEquals(entry.id, e.packId)
                }
            }
            assertEquals(1, releasedCount.get())
        } finally {
            root.deleteRecursively()
        }
    }
}
