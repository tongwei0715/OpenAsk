package com.wangzan101.mika.ui.theme

import androidx.compose.ui.graphics.Color
import com.wangzan101.mika.settings.ThemeAccent
import com.wangzan101.mika.ui.components.OpenAskBrandColors
import com.wangzan101.mika.ui.components.OpenAskBrandMarkDrawableRes
import com.wangzan101.mika.ui.components.OpenAskBrandMarkVector
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** 校验 OpenAsk 瓷白×深海钴色板 Token、模式切换派生色与朱砂文本可读性。 */
class OpenAskPaletteTest {
    @Test fun porcelainAndObsidianTokensMatchSpec() {
        assertEquals(Color(0xFFF3F6FB), LightColors.bg)
        assertEquals(Color(0xFFFFFFFF), LightColors.surface)
        assertEquals(Color(0xFFE8EEF7), LightColors.fill)
        assertEquals(Color(0xFF2454D8), LightColors.accent)
        assertEquals(Color(0xFFFFFFFF), LightColors.onAccent)

        assertEquals(Color(0xFF0B0E14), DarkColors.bg)
        assertEquals(Color(0xFF141824), DarkColors.surface)
        assertEquals(Color(0xFF1F2536), DarkColors.fill)
        assertEquals(Color(0xFF4573F5), DarkColors.accent)
        assertEquals(Color(0xFFFFFFFF), DarkColors.onAccent)

        val lightChat = LightColors.forChat()
        assertEquals(Color(0xFFF6F8FC), lightChat.bg)
        assertEquals(Color(0xFFFFFFFF), lightChat.answer)

        val darkChat = DarkColors.forChat()
        assertEquals(Color(0xFF0B0E14), darkChat.bg)
        assertEquals(Color(0xFF151A26), darkChat.answer)

        val lightPlain = LightColors.forPlainList()
        assertEquals(Color(0xFFEDF1F8), lightPlain.bg)
        assertEquals(Color(0xFFFFFFFF), lightPlain.surface)

        val darkPlain = DarkColors.forPlainList()
        assertEquals(Color(0xFF000000), darkPlain.bg)
        assertEquals(Color(0xFF141824), darkPlain.surface)
    }

    @Test fun sparkTextMeetsWcagAaContrast() {
        val lightRatio = contrast(OpenAskBrand.sparkText(dark = false), LightColors.bg)
        val darkRatio = contrast(OpenAskBrand.sparkText(dark = true), DarkColors.bg)
        assertTrue("light sparkText ratio=$lightRatio < 4.5", lightRatio >= 4.5)
        assertTrue("dark sparkText ratio=$darkRatio < 4.5", darkRatio >= 4.5)
    }

    @Test fun activePillTextMeetsWcagAaContrast() {
        val lightRatio = contrast(OpenAskBrand.activePillInk(dark = false), OpenAskBrand.activePillBg(dark = false))
        val darkRatio = contrast(OpenAskBrand.activePillInk(dark = true), OpenAskBrand.activePillBg(dark = true))
        assertTrue("light activePill ratio=$lightRatio < 4.5", lightRatio >= 4.5)
        assertTrue("dark activePill ratio=$darkRatio < 4.5", darkRatio >= 4.5)
    }

    @Test fun defaultAccentIsDeepCobaltBlue() {
        assertEquals(ThemeAccent.Blue, ThemeAccent.parse(null))
        assertEquals(ThemeAccent.Blue, ThemeAccent.parse("Unknown"))
    }

    @Test fun brandMarkV2TokensAndVectorMatchSpec() {
        assertEquals(Color(0xFF1B3FE4), OpenAskBrandColors.BrandCobalt)
        assertEquals(24f, OpenAskBrandMarkVector.viewportWidth, 0.001f)
        assertEquals(24f, OpenAskBrandMarkVector.viewportHeight, 0.001f)
        assertNotEquals(0, OpenAskBrandMarkDrawableRes)
    }
}
