package com.wangzan101.mika.voice.model.adapters

import android.content.Context
import com.wangzan101.mika.core.model.TtsCapabilities
import com.wangzan101.mika.core.model.TtsModel
import com.wangzan101.mika.core.model.TtsRequest
import com.wangzan101.mika.core.model.TtsResponse
import com.wangzan101.mika.voice.model.ResolvedVoiceModel
import com.wangzan101.mika.voice.model.TtsProtocol
import com.wangzan101.mika.voice.model.VoiceCapability
import com.wangzan101.mika.voice.model.VoiceModelError
import com.wangzan101.mika.voice.ondevice.SherpaOnnxTtsEngines
import com.wangzan101.mika.voice.ondevice.VoicePackCatalog
import com.wangzan101.mika.voice.ondevice.VoicePackEntry
import com.wangzan101.mika.voice.ondevice.VoicePackStore

/**
 * Offline downloadable TTS adapter backed by [SherpaOnnxTtsEngines].
 * Validates ABI + installed files lazily inside [TtsModel.synthesize] so [FallbackTtsModel] can
 * run [VoiceFailover] across backup TTS providers when the offline pack is missing or unsupported.
 */
class OnDeviceTtsAdapter(
    private val catalog: () -> VoicePackCatalog,
    private val store: VoicePackStore,
    private val engines: SherpaOnnxTtsEngines = SherpaOnnxTtsEngines.shared,
) : TtsAdapter {
    override val protocol: TtsProtocol = TtsProtocol.OnDevice

    override fun create(context: Context, model: ResolvedVoiceModel, capabilities: TtsCapabilities): TtsModel {
        val binding = model.model.tts ?: throw VoiceModelError.Unsupported(VoiceCapability.TTS)
        if (binding.protocol != protocol) {
            throw VoiceModelError.Unsupported(VoiceCapability.TTS, binding.protocol.name)
        }
        val packId = binding.endpoint.ifBlank { model.model.id }
        val displayName = runCatching { catalog().entry(packId)?.id }.getOrNull() ?: packId
        val caps = capabilities.copy(voices = emptySet(), formats = setOf("wav"))
        return object : TtsModel {
            override val name: String = displayName
            override val capabilities: TtsCapabilities = caps

            override suspend fun synthesize(request: TtsRequest): TtsResponse {
                if (!engines.isAbiSupported()) {
                    throw VoiceModelError.OnDeviceFailed("sherpa-onnx TTS needs arm64-v8a")
                }
                val entry = resolveEntry(packId)
                val installed = store.installedAny(entry) ?: throw VoiceModelError.PackMissing(packId)
                return engines.synthesizeWav(installed, request.text, request.speed)
            }
        }
    }

    private fun resolveEntry(packId: String): VoicePackEntry {
        val loaded = try {
            catalog()
        } catch (e: Exception) {
            throw VoiceModelError.OnDeviceFailed("voice-pack catalog unreadable", e)
        }
        return loaded.entry(packId) ?: throw VoiceModelError.PackMissing(packId)
    }
}
