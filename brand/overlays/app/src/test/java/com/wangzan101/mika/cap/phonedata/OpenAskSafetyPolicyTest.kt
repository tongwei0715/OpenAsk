package com.wangzan101.mika.cap.phonedata

import android.Manifest
import com.wangzan101.mika.calls.CallConfig
import com.wangzan101.mika.calls.CallSettings
import com.wangzan101.mika.settings.FeatureFlagsCapsuleTest.MemoryPrefs
import kotlinx.coroutines.runBlocking
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.booleanOrNull
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.contentOrNull
import kotlinx.serialization.json.put
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Milestone 2 Phase 3 safety policy regressions (P0-4 sensitive reads & P1-6 call summary default). */
class OpenAskSafetyPolicyTest {
    @Test
    fun smsAndClipboardReadsAreDisabledByDefault() {
        val gate = OpenAskSensitiveDataGate(MemoryPrefs())
        assertFalse(gate.allowSmsRead())
        assertFalse(gate.allowClipboardRead())

        for (kind in listOf("sms", "sms_code", "sms_thread", "clipboard")) {
            val blocked = gate.blockedRead(kind)
            assertNotNull("Expected $kind to be blocked by default", blocked)
            assertEquals(false, (blocked!!["ok"] as? JsonPrimitive)?.booleanOrNull)
            assertEquals(
                OpenAskSensitiveDataGate.ERROR_DISABLED,
                (blocked["error"] as? JsonPrimitive)?.contentOrNull,
            )
        }
        // Non-sensitive phone data categories remain unblocked (they still require on-demand permissions).
        for (kind in listOf("calendar", "contacts", "device_status", "media", "location")) {
            assertNull("Expected $kind not to be blocked by sensitive data gate", gate.blockedRead(kind))
        }
    }

    @Test
    fun sensitiveReadsRespectExplicitOptInAndRevocation() {
        val prefs = MemoryPrefs()
        val gate = OpenAskSensitiveDataGate(prefs)

        gate.setAllowSmsRead(true)
        assertTrue(gate.allowSmsRead())
        assertNull(gate.blockedRead("sms"))
        assertNull(gate.blockedRead("sms_code"))
        assertNull(gate.blockedRead("sms_thread"))
        assertNotNull("Clipboard must stay blocked when only SMS is enabled", gate.blockedRead("clipboard"))

        gate.setAllowClipboardRead(true)
        assertTrue(gate.allowClipboardRead())
        assertNull(gate.blockedRead("clipboard"))

        // Reloading from prefs preserves opt-in; revoking immediately blocks again.
        val reloaded = OpenAskSensitiveDataGate(prefs)
        assertTrue(reloaded.allowSmsRead())
        assertTrue(reloaded.allowClipboardRead())

        reloaded.setAllowSmsRead(false)
        reloaded.setAllowClipboardRead(false)
        assertNotNull(reloaded.blockedRead("sms_code"))
        assertNotNull(reloaded.blockedRead("clipboard"))
    }

    @Test
    fun callSummaryDefaultsToOffUntilExplicitOptIn() {
        assertFalse(CallConfig().summaryEnabled)
        val prefs = MemoryPrefs()
        val settings = CallSettings(prefs)
        assertFalse(settings.state.value.summaryEnabled)

        settings.save(settings.state.value.copy(summaryEnabled = true))
        assertTrue(CallSettings(prefs).state.value.summaryEnabled)
    }

    @Test
    fun smsMutationsAndOtpNotificationsAreBlockedByDefaultAndSendSmsSplitsReadPermission() {
        val prefs = MemoryPrefs()
        val gate = OpenAskSensitiveDataGate(prefs)

        for (kind in listOf("sms_insert", "sms_mark_read", "sms_delete")) {
            val blocked = gate.blockedWrite(kind)
            assertNotNull("Expected write($kind) to be blocked by default", blocked)
            assertEquals(
                OpenAskSensitiveDataGate.ERROR_DISABLED,
                (blocked!!["error"] as? JsonPrimitive)?.contentOrNull,
            )
        }
        assertNull(gate.blockedWrite("clipboard"))

        assertEquals(listOf(Manifest.permission.SEND_SMS), Access.SmsSend.permissions)
        assertFalse(Manifest.permission.READ_SMS in Access.SmsSend.permissions)

        assertTrue(gate.shouldRedactNotification("com.android.mms", null, "Hi", "Message"))
        assertTrue(gate.shouldRedactNotification("com.custom.sms", "com.custom.sms", "Hello", "World"))
        assertTrue(gate.shouldRedactNotification("com.example.bank", null, "Login", "Your verification code is 482910"))
        assertTrue(gate.shouldRedactNotification("com.example.bank", null, "Notice", null, "OTP 918273 in subText", null))
        assertTrue(gate.shouldRedactNotification("com.example.bank", null, "Bank", "Tap to view", null, "验证码：665544"))
        assertTrue(gate.shouldRedactNotification("com.example.bank", null, "Auth", "登录验证 482-913"))
        assertTrue(gate.shouldRedactNotification("com.example.bank", null, "Auth", "2FA PIN: 4 8 2 9 1 3"))
        assertFalse(gate.shouldRedactNotification("com.example.calendar", null, "Meeting", "Starts in 10 minutes"))

        gate.setAllowSmsRead(true)
        assertNull(gate.blockedWrite("sms_delete"))
        assertFalse(gate.shouldRedactNotification("com.android.mms", "com.android.mms", "OTP", "Code 123456"))
    }

    @Test
    fun clipboardWriteNeverReadsClipboardWhenGateIsDisabled() = runBlocking {
        val gate = OpenAskSensitiveDataGate(MemoryPrefs())
        assertFalse(gate.allowClipboardRead())

        var readCalls = 0
        var shellCalls = 0
        var written: String? = null
        val okRes = executeClipboardWrite(
            args = buildJsonObject { put("value", "hello") },
            allowRead = gate.allowClipboardRead(),
            readNow = { readCalls++; "secret-old" },
            writePrimary = { written = it; true },
            writeShellFallback = { shellCalls++; true },
        )
        assertEquals(0, readCalls)
        assertEquals(0, shellCalls)
        assertEquals("hello", written)
        assertNull(okRes["before"])
        assertEquals("hello", (okRes["after"] as? JsonPrimitive)?.contentOrNull)
        assertEquals(true, (okRes["changed"] as? JsonPrimitive)?.booleanOrNull)
        assertEquals(true, (okRes["verified"] as? JsonPrimitive)?.booleanOrNull)

        val failRes = executeClipboardWrite(
            args = buildJsonObject { put("value", "hello") },
            allowRead = gate.allowClipboardRead(),
            readNow = { readCalls++; "secret-old" },
            writePrimary = { false },
            writeShellFallback = { shellCalls++; true },
        )
        assertEquals(0, readCalls)
        assertEquals(0, shellCalls)
        assertNull(failRes["before"])
        assertNull((failRes["after"] as? JsonPrimitive)?.contentOrNull)
        assertEquals(false, (failRes["changed"] as? JsonPrimitive)?.booleanOrNull)
        assertEquals(false, (failRes["verified"] as? JsonPrimitive)?.booleanOrNull)

        gate.setAllowClipboardRead(true)
        val reads = ArrayDeque(listOf("old", "old", "hello"))
        val optInRes = executeClipboardWrite(
            args = buildJsonObject { put("value", "hello") },
            allowRead = gate.allowClipboardRead(),
            readNow = { readCalls++; reads.removeFirst() },
            writePrimary = { false },
            writeShellFallback = { shellCalls++; true },
        )
        assertEquals(3, readCalls)
        assertEquals(1, shellCalls)
        assertEquals("old", (optInRes["before"] as? JsonPrimitive)?.contentOrNull)
        assertEquals("hello", (optInRes["after"] as? JsonPrimitive)?.contentOrNull)
        assertEquals(true, (optInRes["verified"] as? JsonPrimitive)?.booleanOrNull)
    }

    @Test
    fun autonomousModeDefaultsToOffUntilExplicitOptIn() {
        val dir = java.nio.file.Files.createTempDirectory("openask-approvals").toFile()
        try {
            val missing = dir.resolve("approvals.json")
            val store = com.wangzan101.mika.settings.ApprovalStore(missing)
            assertFalse(store.autonomous.value)

            val control = com.wangzan101.mika.settings.ApprovalControl(store)
            val run = control.start()
            assertFalse(run.startedAutonomous)
            assertFalse(run.autonomous())
            assertNotNull(run.gate())

            control.setAutonomous(true)
            assertTrue(com.wangzan101.mika.settings.ApprovalStore(missing).autonomous.value)
            control.setAutonomous(false)
            assertFalse(com.wangzan101.mika.settings.ApprovalStore(missing).autonomous.value)

            val corrupt = dir.resolve("corrupt.json").apply { writeText("{invalid") }
            assertFalse(com.wangzan101.mika.settings.ApprovalStore(corrupt).autonomous.value)
        } finally {
            dir.deleteRecursively()
        }
    }
}
