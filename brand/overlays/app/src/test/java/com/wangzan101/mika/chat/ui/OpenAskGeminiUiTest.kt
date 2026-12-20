package com.wangzan101.mika.chat.ui

import com.wangzan101.mika.i18n.ChineseTexts
import com.wangzan101.mika.ui.components.dialogueWavePulse
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test

/** 校验 OpenAsk 空态固定 4 张系统通用示例卡，以及双声共鸣波交替对话包络。 */
class OpenAskGeminiUiTest {
    @get:Rule val texts = ChineseTexts()

    @Test fun defaultSuggestionsExposeFourSystemExamplesOnly() {
        val items = openAskDefaultSuggestions()
        assertEquals(4, items.size)
        assertEquals(
            listOf("openask-idea-maps", "openask-idea-news", "openask-idea-dark", "openask-idea-meeting"),
            items.map { it.task.id },
        )
        assertEquals(
            listOf("导航去最近的咖啡店", "搜一下今天的科技新闻", "把手机调成深色模式", "明天下午三点加个会议日程"),
            items.map { it.task.title },
        )
        items.forEach { assertEquals(it.task.title, it.task.prompt) }
    }

    @Test fun dialogueWavePulseAlternatesUserAndAiHalves() {
        // 前半拍（提问方）发声峰值时，后半拍（回应方）保持静息
        assertTrue(dialogueWavePulse(phase = 0.17f, start = 0.00f, duration = 0.34f) > 0.99f)
        assertEquals(0f, dialogueWavePulse(phase = 0.17f, start = 0.50f, duration = 0.34f), 1e-4f)
        // 后半拍（回应方）回应峰值时，前半拍（提问方）保持静息
        assertTrue(dialogueWavePulse(phase = 0.67f, start = 0.50f, duration = 0.34f) > 0.99f)
        assertEquals(0f, dialogueWavePulse(phase = 0.67f, start = 0.00f, duration = 0.34f), 1e-4f)
    }

    @Test fun drawerNewChatPillShowsOnlyInDefaultNormalMode() {
        assertTrue(shouldShowDrawerNewChatPill(selecting = false, archivedView = false, searchMode = false))
        assertFalse(shouldShowDrawerNewChatPill(selecting = true, archivedView = false, searchMode = false))
        assertFalse(shouldShowDrawerNewChatPill(selecting = false, archivedView = true, searchMode = false))
        assertFalse(shouldShowDrawerNewChatPill(selecting = false, archivedView = false, searchMode = true))
    }
}
