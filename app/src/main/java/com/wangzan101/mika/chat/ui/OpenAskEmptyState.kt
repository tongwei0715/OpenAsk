package com.wangzan101.mika.chat.ui

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.snap
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imeAnimationTarget
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.wangzan101.mika.R
import com.wangzan101.mika.evolution.OpenAskEvolutionEngine
import com.wangzan101.mika.i18n.tr
import com.wangzan101.mika.settings.RecommendedTask
import com.wangzan101.mika.ui.components.DirectionalIcon
import com.wangzan101.mika.ui.components.OpenAskDialogueWavesLogo
import com.wangzan101.mika.ui.theme.MikaIcons
import com.wangzan101.mika.ui.theme.MikaMotion
import com.wangzan101.mika.ui.theme.MikaTheme
import com.wangzan101.mika.ui.theme.MikaType
import com.wangzan101.mika.ui.theme.OpenAskBrand
import java.time.LocalTime

/** OpenAsk 空对话首页：双声共鸣波动态徽章 + 渐变问候 + 固定 4 张系统通用示例卡（不扫描已装 App，无翻页）。 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
internal fun OpenAskEmptyState(
    conversation: String?,
    modifier: Modifier = Modifier,
    reduceMotion: Boolean = false,
    fieldFocused: Boolean = false,
    onSkydive: (() -> Unit)? = null,
    onPick: (RecommendedTask) -> Unit,
) {
    val c = MikaTheme.colors
    val hour = remember(conversation) { LocalTime.now().hour }
    val configuration = LocalConfiguration.current
    val context = LocalContext.current
    val evolutionEngine = remember(context) { runCatching { OpenAskEvolutionEngine.get(context) }.getOrNull() }
    val quickTasks = evolutionEngine?.state?.collectAsState()?.value?.promotedQuickTasks
        ?.asSequence()
        ?.filter { !it.dismissed }
        ?.sortedByDescending { it.successes }
        ?.take(3)
        ?.toList()
        .orEmpty()
    val visible = remember(configuration) { openAskDefaultSuggestions() }

    val density = LocalDensity.current
    val keyboardStaying = WindowInsets.imeAnimationTarget.getBottom(density) > 0
    val active = fieldFocused && keyboardStaying
    val heroAlpha by animateFloatAsState(
        targetValue = if (active) 0.45f else 1f,
        animationSpec = if (reduceMotion) snap() else tween(260, easing = MikaMotion.Decelerate),
        label = "openask-empty-alpha",
    )

    BoxWithConstraints(
        modifier
            .fillMaxSize()
            .testTag("openask-empty-state"),
    ) {
        val minHeight = maxHeight
        Column(
            Modifier
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .heightIn(min = minHeight)
                .padding(horizontal = 20.dp, vertical = 12.dp),
            horizontalAlignment = Alignment.Start,
            verticalArrangement = Arrangement.Center,
        ) {
            Column(
                Modifier
                    .fillMaxWidth()
                    .graphicsLayer { alpha = heroAlpha },
                horizontalAlignment = Alignment.Start,
            ) {
                OpenAskDialogueWavesLogo(size = 56.dp, reduceMotion = reduceMotion || active)
                Spacer(Modifier.height(18.dp))
                Text(
                    ChatCopy.greeting(hour),
                    style = MikaType.LargeTitle.copy(
                        fontSize = 31.sp,
                        lineHeight = 38.sp,
                        fontWeight = FontWeight.Bold,
                        letterSpacing = (-0.5).sp,
                        brush = OpenAskBrand.heroGradient(c.isDark),
                    ),
                )
                Text(
                    ChatCopy.EMPTY_PROMPT,
                    Modifier
                        .padding(top = 8.dp)
                        .widthIn(max = 320.dp),
                    style = MikaType.Body.copy(fontSize = 15.5.sp, lineHeight = 22.sp),
                    color = c.ink2,
                )
            }

            Spacer(Modifier.height(if (active) 12.dp else 28.dp))

            AnimatedVisibility(
                visible = !active && visible.isNotEmpty(),
                enter = if (reduceMotion) fadeIn(snap()) else fadeIn(tween(240)),
                exit = if (reduceMotion) fadeOut(snap()) else fadeOut(tween(150)),
            ) {
                Column(
                    Modifier.fillMaxWidth(),
                    verticalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    visible.chunked(2).forEachIndexed { rowIdx, rowItems ->
                        Row(
                            Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.spacedBy(10.dp),
                        ) {
                            rowItems.forEachIndexed { colIdx, item ->
                                val cardTag = if (rowIdx == 0 && colIdx == 0) "empty-linked-idea" else "openask-idea-${rowIdx * 2 + colIdx}"
                                OpenAskSuggestionCard(
                                    item = item,
                                    modifier = Modifier
                                        .weight(1f)
                                        .testTag(cardTag),
                                    onClick = { onPick(item.task) },
                                )
                            }
                            if (rowItems.size == 1) Spacer(Modifier.weight(1f))
                        }
                    }
                    if (quickTasks.isNotEmpty()) {
                        FlowRow(
                            Modifier
                                .fillMaxWidth()
                                .padding(top = 4.dp)
                                .testTag("openask-evolved-quick-row"),
                            horizontalArrangement = Arrangement.spacedBy(8.dp),
                            verticalArrangement = Arrangement.spacedBy(8.dp),
                        ) {
                            quickTasks.forEach { wf ->
                                Row(
                                    Modifier
                                        .clip(RoundedCornerShape(16.dp))
                                        .background(c.surface)
                                        .border(0.5.dp, c.edge, RoundedCornerShape(16.dp))
                                        .clickable(role = Role.Button) {
                                            onPick(RecommendedTask(wf.id, wf.title, wf.prompt))
                                        }
                                        .padding(horizontal = 12.dp, vertical = 7.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                                ) {
                                    Icon(MikaIcons.Spark, null, Modifier.size(14.dp), tint = c.accent)
                                    Text(
                                        wf.title,
                                        style = MikaType.Caption.copy(fontWeight = FontWeight.Medium),
                                        color = c.ink,
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                    )
                                }
                            }
                        }
                    }
                    if (onSkydive != null) {
                        val freshSkydive = remember(conversation) { "skydive-entry" !in PromoSeen.all(context) }
                        Row(
                            Modifier
                                .fillMaxWidth()
                                .padding(top = 2.dp)
                                .clip(RoundedCornerShape(18.dp))
                                .background(OpenAskBrand.tonalCardBg(c.isDark))
                                .border(
                                    0.5.dp,
                                    c.accent.copy(alpha = if (c.isDark) 0.36f else 0.24f),
                                    RoundedCornerShape(18.dp),
                                )
                                .clickable(role = Role.Button) {
                                    PromoSeen.mark(context, "skydive-entry")
                                    onSkydive()
                                }
                                .padding(horizontal = 14.dp, vertical = 11.dp)
                                .testTag("empty-skydive"),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(10.dp),
                        ) {
                            Box(
                                Modifier
                                    .size(28.dp)
                                    .clip(CircleShape)
                                    .background(c.surface),
                                contentAlignment = Alignment.Center,
                            ) {
                                Icon(MikaIcons.TouchControl, null, Modifier.size(15.dp), tint = c.accent)
                            }
                            Text(
                                stringResource(R.string.skydive_entry),
                                Modifier.weight(1f),
                                style = MikaType.Caption.copy(fontSize = 13.5.sp, fontWeight = FontWeight.Medium),
                                color = c.ink,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis,
                            )
                            if (freshSkydive) {
                                Text(
                                    stringResource(R.string.skydive_entry_new),
                                    style = MikaType.Micro.copy(fontWeight = FontWeight.SemiBold),
                                    color = OpenAskBrand.sparkText(c.isDark),
                                    modifier = Modifier
                                        .clip(RoundedCornerShape(6.dp))
                                        .background(OpenAskBrand.sparkSoft(c.isDark))
                                        .padding(horizontal = 6.dp, vertical = 2.dp),
                                )
                            }
                            DirectionalIcon(MikaIcons.Chevron, null, Modifier.size(13.dp), tint = c.ink3)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun OpenAskSuggestionCard(
    item: OpenAskSuggestion,
    modifier: Modifier = Modifier,
    onClick: () -> Unit,
) {
    val c = MikaTheme.colors
    val shape = SuggestionCardShape
    Column(
        modifier
            .heightIn(min = 108.dp)
            .clip(shape)
            .background(OpenAskBrand.tonalCardBg(c.isDark))
            .border(0.5.dp, c.edge, shape)
            .clickable(role = Role.Button, onClick = onClick)
            .padding(14.dp),
        verticalArrangement = Arrangement.SpaceBetween,
    ) {
        Row(
            Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            Box(
                Modifier
                    .size(30.dp)
                    .clip(CircleShape)
                    .background(c.surface),
                contentAlignment = Alignment.Center,
            ) {
                Icon(item.icon, null, Modifier.size(16.dp), tint = c.accent)
            }
            DirectionalIcon(MikaIcons.Chevron, null, Modifier.size(13.dp), tint = c.ink3)
        }
        Text(
            item.task.title,
            Modifier.padding(top = 12.dp),
            style = MikaType.BodyStrong.copy(fontSize = 14.sp, lineHeight = 19.sp),
            color = c.ink,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

internal data class OpenAskSuggestion(
    val task: RecommendedTask,
    val icon: ImageVector,
)

/** 主页固定的 4 条系统通用示例（复用 13 语言资源，不依赖已装 App 扫描，升级上游由 Layer 1 overlay 持久化）。 */
internal fun openAskDefaultSuggestions(): List<OpenAskSuggestion> = listOf(
    "openask-idea-maps" to (R.string.chat_idea_maps to MikaIcons.Globe),
    "openask-idea-news" to (R.string.chat_idea_news to MikaIcons.Search),
    "openask-idea-dark" to (R.string.chat_idea_dark to MikaIcons.Moon),
    "openask-idea-meeting" to (R.string.chat_idea_meeting to MikaIcons.Calendar),
).map { (id, spec) ->
    val text = tr(spec.first)
    OpenAskSuggestion(RecommendedTask(id, text, text), spec.second)
}

private val SuggestionCardShape = RoundedCornerShape(20.dp)
