package com.wangzan101.mika.cap.phonedata

import android.content.Context
import android.content.SharedPreferences
import kotlinx.serialization.json.JsonObject

/**
 * OpenAsk sensitive phone-data policy (Milestone 2 P0-1 / P0-4):
 * SMS/OTP and clipboard tool reads stay off by default until the user explicitly opts in.
 * Checked before [ShellBroker.ensure] so disabled categories never trigger silent shell grants.
 */
class OpenAskSensitiveDataGate(private val prefs: SharedPreferences) {
    fun allowSmsRead(): Boolean = prefs.getBoolean(KEY_ALLOW_SMS_READ, false)

    fun setAllowSmsRead(allow: Boolean) {
        prefs.edit().putBoolean(KEY_ALLOW_SMS_READ, allow).apply()
    }

    fun allowClipboardRead(): Boolean = prefs.getBoolean(KEY_ALLOW_CLIPBOARD_READ, false)

    fun setAllowClipboardRead(allow: Boolean) {
        prefs.edit().putBoolean(KEY_ALLOW_CLIPBOARD_READ, allow).apply()
    }

    internal fun blockedRead(kind: String): JsonObject? = when {
        kind in SMS_READ_KINDS && !allowSmsRead() -> failResult(
            ERROR_DISABLED,
            "Reading SMS and verification codes is disabled by default in OpenAsk. " +
                "Enable 'Read SMS & verification codes' in Settings > Phone operations to allow it.",
        )
        kind == CLIPBOARD_KIND && !allowClipboardRead() -> failResult(
            ERROR_DISABLED,
            "Reading the clipboard is disabled by default in OpenAsk. " +
                "Enable 'Read clipboard' in Settings > Phone operations to allow it.",
        )
        else -> null
    }

    internal fun blockedWrite(kind: String): JsonObject? = when {
        kind in SMS_MUTATION_KINDS && !allowSmsRead() -> failResult(
            ERROR_DISABLED,
            "Modifying SMS records is disabled by default in OpenAsk. " +
                "Enable 'Read SMS & verification codes' in Settings > Phone operations to allow it.",
        )
        else -> null
    }

    internal fun shouldRedactNotification(
        pkg: String,
        defaultSmsPkg: String?,
        vararg texts: String?,
    ): Boolean {
        if (allowSmsRead()) return false
        if (pkg == defaultSmsPkg || pkg in KNOWN_SMS_PACKAGES) return true
        val combined = texts.asSequence()
            .filterNotNull()
            .filter { it.isNotBlank() }
            .joinToString(" ")
        return combined.isNotEmpty() && (
            com.wangzan101.mika.core.cap.phonedata.VerificationCode.find(combined) != null ||
                com.wangzan101.mika.core.run.record.Redactor.evidence(combined) !=
                com.wangzan101.mika.core.run.record.Redactor.text(combined)
            )
    }

    companion object {
        const val PREFS = "openask_sensitive_data_policy"
        const val ERROR_DISABLED = "sensitive_data_disabled"
        private const val KEY_ALLOW_SMS_READ = "allow_sms_read"
        private const val KEY_ALLOW_CLIPBOARD_READ = "allow_clipboard_read"
        private const val CLIPBOARD_KIND = "clipboard"
        private val SMS_READ_KINDS = setOf("sms", "sms_code", "sms_thread")
        private val SMS_MUTATION_KINDS = setOf("sms_insert", "sms_mark_read", "sms_delete")
        private val KNOWN_SMS_PACKAGES = setOf(
            "com.android.mms",
            "com.google.android.apps.messaging",
            "com.samsung.android.messaging",
            "com.miui.mms",
            "com.xiaomi.mms",
            "com.huawei.message",
            "com.hihonor.mms",
            "com.coloros.mms",
            "com.oplus.mms",
            "com.vivo.message",
            "com.android.messaging",
        )

        fun get(context: Context): OpenAskSensitiveDataGate =
            OpenAskSensitiveDataGate(context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE))
    }
}
