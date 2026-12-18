package com.wangzan101.mika.ui.components

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.semantics.ProgressBarRangeInfo
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.progressBarRangeInfo
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextDirection
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.wangzan101.mika.ui.theme.MikaMotion
import com.wangzan101.mika.ui.theme.MikaTheme
import com.wangzan101.mika.ui.theme.MikaType
import com.wangzan101.mika.ui.theme.OpenAskBrand

/** OpenAsk 品牌字标：open（常规）+ ask（加粗）+ 朱砂火花句点。 */
@Composable
fun OpenAskWordmark(
    fontSize: TextUnit = 17.sp,
    modifier: Modifier = Modifier,
) {
    val c = MikaTheme.colors
    val wordmark = remember(c.ink, c.isDark) {
        buildAnnotatedString {
            withStyle(SpanStyle(color = c.ink, fontWeight = FontWeight.Normal)) { append("open") }
            withStyle(SpanStyle(color = c.ink, fontWeight = FontWeight.Bold)) { append("ask") }
            withStyle(SpanStyle(color = OpenAskBrand.spark(c.isDark), fontWeight = FontWeight.Bold)) { append(".") }
        }
    }
    Text(
        wordmark,
        modifier = modifier.semantics { contentDescription = "OpenAsk" },
        style = TextStyle(
            fontSize = fontSize,
            letterSpacing = (-0.4).sp,
            textDirection = TextDirection.Ltr,
        ),
        maxLines = 1,
        overflow = TextOverflow.Ellipsis,
    )
}

/** OpenAsk 回复顶部轻量署名行：使用最新 OpenAsk 对话波纹标志 + 字标。 */
@Composable
fun OpenAskAnswerHeader(modifier: Modifier = Modifier) {
    val c = MikaTheme.colors
    Row(
        modifier
            .clearAndSetSemantics {}
            .padding(bottom = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(7.dp),
    ) {
        Box(
            Modifier
                .size(22.dp)
                .clip(CircleShape)
                .background(OpenAskBrand.activePillBg(c.isDark)),
            contentAlignment = Alignment.Center,
        ) {
            OpenAskBrandMark(
                size = 13.dp,
                tint = OpenAskBrand.activePillInk(c.isDark),
                contentDescription = null,
            )
        }
        OpenAskWordmark(fontSize = 13.sp)
    }
}

/** 欢迎页英雄区下方的轻量品牌胶囊（纯装饰标识，合并进英雄区整体语义）。 */
@Composable
fun OpenAskBrandPill(modifier: Modifier = Modifier) {
    val c = MikaTheme.colors
    Row(
        modifier
            .clearAndSetSemantics {}
            .background(c.fill, CircleShape)
            .border(0.5.dp, c.edge, CircleShape)
            .padding(horizontal = 10.dp, vertical = 3.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        OpenAskBrandMark(size = 14.dp, tint = c.accent, contentDescription = null)
        Text(
            "openask.",
            style = MikaType.Micro.copy(fontWeight = FontWeight.SemiBold, textDirection = TextDirection.Ltr),
            color = c.ink2,
            maxLines = 1,
        )
    }
}

/** 任务步骤进度数字胶囊（等宽数字），只读展示现有进度或步数。 */
@Composable
fun TaskRatioPill(text: String, modifier: Modifier = Modifier) {
    val c = MikaTheme.colors
    Text(
        text,
        modifier
            .background(c.accentSoft, CircleShape)
            .padding(horizontal = 7.dp, vertical = 2.dp),
        style = MikaType.Micro.copy(
            fontWeight = FontWeight.SemiBold,
            fontFeatureSettings = "tnum",
            textDirection = TextDirection.Ltr,
        ),
        color = c.accent,
        maxLines = 1,
        softWrap = false,
    )
}

/** 3dp 极简细进度条，用于有明确目标总数时的视觉反馈。 */
@Composable
fun ThinTaskProgressBar(progress: Float, modifier: Modifier = Modifier) {
    val c = MikaTheme.colors
    val clamped = progress.coerceIn(0f, 1f)
    val anim by animateFloatAsState(
        targetValue = clamped,
        animationSpec = MikaMotion.switch(MikaTheme.reduceMotion),
        label = "task-progress",
    )
    Box(
        modifier
            .semantics { progressBarRangeInfo = ProgressBarRangeInfo(clamped, 0f..1f) }
            .fillMaxWidth()
            .height(3.dp)
            .clip(CircleShape)
            .background(c.fill),
    ) {
        Box(
            Modifier
                .fillMaxWidth(anim)
                .fillMaxHeight()
                .background(c.accent, CircleShape),
        )
    }
}
