package com.wangzan101.mika.evolution.ui

import android.content.ClipData
import android.content.ClipboardManager
import android.widget.Toast
import androidx.compose.foundation.ScrollState
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.wangzan101.mika.R
import com.wangzan101.mika.evolution.ActionKind
import com.wangzan101.mika.evolution.EvolutionHealthReport
import com.wangzan101.mika.evolution.OpenAskEvolutionEngine
import com.wangzan101.mika.settings.ui.SettingsFocusKey
import com.wangzan101.mika.ui.components.ButtonKind
import com.wangzan101.mika.ui.components.ButtonSize
import com.wangzan101.mika.ui.components.FooterNote
import com.wangzan101.mika.ui.components.GroupCard
import com.wangzan101.mika.ui.components.GroupLabel
import com.wangzan101.mika.ui.components.ListRow
import com.wangzan101.mika.ui.components.MikaButton
import com.wangzan101.mika.ui.components.MikaCard
import com.wangzan101.mika.ui.components.MikaSwitch
import com.wangzan101.mika.ui.components.OpenAskBrandMark
import com.wangzan101.mika.ui.components.PageScaffold
import com.wangzan101.mika.ui.components.PillTone
import com.wangzan101.mika.ui.components.RowValue
import com.wangzan101.mika.ui.components.StatusPill
import com.wangzan101.mika.ui.components.focusHighlightTarget
import com.wangzan101.mika.ui.theme.MikaIcons
import com.wangzan101.mika.ui.theme.MikaTheme
import com.wangzan101.mika.ui.theme.MikaType
import com.wangzan101.mika.ui.theme.OpenAskBrand
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

@Composable
internal fun OpenAskEvolutionScreen(
    onBack: () -> Unit,
    scrollState: ScrollState = rememberScrollState(),
) {
    val context = LocalContext.current
    val engine = remember(context) { OpenAskEvolutionEngine.get(context) }
    val state by engine.state.collectAsState()
    val policy by engine.policy.collectAsState()
    val scope = rememberCoroutineScope()
    val zh = LocalConfiguration.current.locales[0]?.language?.startsWith("zh") == true
    fun bi(zhText: String, enText: String): String = if (zh) zhText else enText

    var health by remember { mutableStateOf<EvolutionHealthReport?>(null) }
    var diagnosing by remember { mutableStateOf(false) }

    suspend fun reloadHealth() {
        health = withContext(Dispatchers.IO) { engine.refresh() }
    }

    LaunchedEffect(Unit) { reloadHealth() }

    PageScaffold(stringResource(R.string.openask_evolution_title), onBack, scrollState = scrollState) {
        val c = MikaTheme.colors
        val report = health

        // 1. Hero telemetry overview card
        MikaCard(
            Modifier
                .fillMaxWidth()
                .testTag("openask-evolution-hero"),
        ) {
            Column(
                Modifier
                    .background(OpenAskBrand.tonalCardBg(c.isDark))
                    .padding(16.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                Row(
                    Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    Box(
                        Modifier
                            .size(34.dp)
                            .clip(CircleShape)
                            .background(OpenAskBrand.activePillBg(c.isDark)),
                        contentAlignment = Alignment.Center,
                    ) {
                        OpenAskBrandMark(
                            size = 16.dp,
                            tint = OpenAskBrand.activePillInk(c.isDark),
                            contentDescription = null,
                        )
                    }
                    Column(Modifier.weight(1f)) {
                        Text(
                            stringResource(R.string.openask_evolution_title),
                            style = MikaType.BodyStrong,
                            color = c.ink,
                        )
                        Text(
                            stringResource(R.string.openask_evolution_sub),
                            style = MikaType.Caption,
                            color = c.ink3,
                            maxLines = 2,
                            overflow = TextOverflow.Ellipsis,
                        )
                    }
                    val activeGuardCount = state.patternStreaks.count { it.value >= OpenAskEvolutionEngine.STREAK_THRESHOLD }
                    StatusPill(
                        text = if (activeGuardCount > 0) bi("防护 $activeGuardCount", "Guard $activeGuardCount")
                        else bi("自适应中", "Adaptive"),
                        tone = if (activeGuardCount > 0) PillTone.Warn else PillTone.Ok,
                    )
                }

                val rate = report?.let { "${(it.stats.successRate * 100).toInt()}%" } ?: "--"
                val medianSec = report?.let { "${it.stats.medianTotalMs / 1000L}s" } ?: "--"
                val runs = report?.stats?.runs ?: state.totalRunsObserved
                val routesCount = report?.totalRoutes ?: 0
                val skillsCount = report?.let { it.activeSkills + it.trialSkills } ?: 0

                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    HeroMetricCell(bi("成功率", "Success"), rate, Modifier.weight(1f))
                    HeroMetricCell(bi("中位耗时", "Median"), medianSec, Modifier.weight(1f))
                    HeroMetricCell(bi("样本数", "Runs"), runs.toString(), Modifier.weight(1f))
                    HeroMetricCell(bi("路线/技能", "Routes"), "$routesCount/$skillsCount", Modifier.weight(1f))
                }
            }
        }

        // 2. Pro Optimization Advisor + JSON export
        GroupLabel(bi("Pro 诊断顾问与数据导出", "Pro Optimization Advisor"))
        GroupCard {
            val diag = state.lastDiagnosis
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text(
                    diag?.summary ?: bi(
                        "支持本地零流量体检与轻量模型深度分析，所有诊断内容均自动脱敏，绝不修改核心任务逻辑。",
                        "Run zero-cost local checks or AI-assisted telemetry diagnosis. All diagnostics are redacted locally.",
                    ),
                    style = MikaType.Body,
                    color = c.ink,
                )
                diag?.recommendations?.forEach { rec ->
                    Text(
                        "• $rec",
                        style = MikaType.Caption,
                        color = c.ink2,
                    )
                }
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    MikaButton(
                        text = bi("本地快速体检", "Local Check"),
                        enabled = !diagnosing,
                        kind = ButtonKind.Secondary,
                        size = ButtonSize.Medium,
                        modifier = Modifier.weight(1f),
                        onClick = {
                            diagnosing = true
                            scope.launch {
                                try {
                                    withContext(Dispatchers.IO) { engine.runDiagnosis(useAi = false) }
                                    reloadHealth()
                                } finally {
                                    diagnosing = false
                                }
                            }
                        },
                    )
                    MikaButton(
                        text = if (diagnosing) bi("分析中…", "Analyzing…") else bi("AI 深度诊断", "AI Diagnose"),
                        enabled = !diagnosing,
                        kind = ButtonKind.Primary,
                        size = ButtonSize.Medium,
                        modifier = Modifier.weight(1f),
                        onClick = {
                            diagnosing = true
                            scope.launch {
                                try {
                                    withContext(Dispatchers.IO) { engine.runDiagnosis(useAi = true) }
                                    reloadHealth()
                                } finally {
                                    diagnosing = false
                                }
                            }
                        },
                    )
                }
                MikaButton(
                    text = bi("复制脱敏诊断报告 JSON", "Copy Redacted Diagnostics JSON"),
                    kind = ButtonKind.Tonal,
                    size = ButtonSize.Small,
                    modifier = Modifier.fillMaxWidth(),
                    onClick = {
                        scope.launch {
                            val json = withContext(Dispatchers.IO) { engine.exportReportJson() }
                            context.getSystemService(ClipboardManager::class.java)
                                ?.setPrimaryClip(ClipData.newPlainText("openask-evolution-diagnostics", json))
                            Toast.makeText(
                                context,
                                bi("已复制脱敏诊断报告（不含短信/密钥）", "Copied redacted diagnostics JSON"),
                                Toast.LENGTH_SHORT,
                            ).show()
                        }
                    },
                )
            }
        }

        // 3. Four closed-loop self-optimization toggles
        GroupLabel(bi("自进化闭环策略（可随时开关与撤销）", "Self-Optimization Policies"))
        GroupCard {
            val paceLabel = stringResource(R.string.openask_evolution_auto_pace)
            ListRow(
                MikaIcons.Sliders,
                paceLabel,
                stringResource(R.string.openask_evolution_auto_pace_sub),
                first = true,
                onClick = { scope.launch(Dispatchers.IO) { engine.updatePolicy { it.copy(autoPaceAdaptation = !it.autoPaceAdaptation) } } },
                modifier = Modifier
                    .focusHighlightTarget(SettingsFocusKey.OPENASK_EVO_PACE)
                    .testTag("openask-evo-pace"),
            ) {
                MikaSwitch(
                    checked = policy.autoPaceAdaptation,
                    onCheckedChange = { v -> scope.launch(Dispatchers.IO) { engine.updatePolicy { it.copy(autoPaceAdaptation = v) } } },
                    modifier = Modifier.semantics { contentDescription = paceLabel },
                )
            }

            val guardLabel = stringResource(R.string.openask_evolution_prompt_guard)
            ListRow(
                MikaIcons.Shield,
                guardLabel,
                stringResource(R.string.openask_evolution_prompt_guard_sub),
                onClick = { scope.launch(Dispatchers.IO) { engine.updatePolicy { it.copy(promptGuardrails = !it.promptGuardrails) } } },
                modifier = Modifier
                    .focusHighlightTarget(SettingsFocusKey.OPENASK_EVO_PROMPT)
                    .testTag("openask-evo-prompt"),
            ) {
                MikaSwitch(
                    checked = policy.promptGuardrails,
                    onCheckedChange = { v -> scope.launch(Dispatchers.IO) { engine.updatePolicy { it.copy(promptGuardrails = v) } } },
                    modifier = Modifier.semantics { contentDescription = guardLabel },
                )
            }

            val reviewLabel = stringResource(R.string.openask_evolution_adaptive_review)
            ListRow(
                MikaIcons.Check,
                reviewLabel,
                stringResource(R.string.openask_evolution_adaptive_review_sub),
                onClick = { scope.launch(Dispatchers.IO) { engine.updatePolicy { it.copy(adaptiveAnswerReview = !it.adaptiveAnswerReview) } } },
                modifier = Modifier
                    .focusHighlightTarget(SettingsFocusKey.OPENASK_EVO_REVIEW)
                    .testTag("openask-evo-review"),
            ) {
                MikaSwitch(
                    checked = policy.adaptiveAnswerReview,
                    onCheckedChange = { v -> scope.launch(Dispatchers.IO) { engine.updatePolicy { it.copy(adaptiveAnswerReview = v) } } },
                    modifier = Modifier.semantics { contentDescription = reviewLabel },
                )
            }

            val promoteLabel = stringResource(R.string.openask_evolution_auto_promote)
            ListRow(
                MikaIcons.Spark,
                promoteLabel,
                stringResource(R.string.openask_evolution_auto_promote_sub),
                onClick = { scope.launch(Dispatchers.IO) { engine.updatePolicy { it.copy(autoPromoteWorkflows = !it.autoPromoteWorkflows) } } },
                modifier = Modifier
                    .focusHighlightTarget(SettingsFocusKey.OPENASK_EVO_PROMOTE)
                    .testTag("openask-evo-promote"),
            ) {
                MikaSwitch(
                    checked = policy.autoPromoteWorkflows,
                    onCheckedChange = { v -> scope.launch(Dispatchers.IO) { engine.updatePolicy { it.copy(autoPromoteWorkflows = v) } } },
                    modifier = Modifier.semantics { contentDescription = promoteLabel },
                )
            }
        }

        // 4. Promoted quick workflows & Experience Health Ledger
        val activeQuick = state.promotedQuickTasks.filter { !it.dismissed }
        GroupLabel(bi("经验健康台账与快捷流程", "Experience Ledger & Workflows"))
        GroupCard {
            ListRow(
                MikaIcons.ListChecks,
                bi("自动沉淀的首页快捷流程", "Promoted Home Quick Workflows"),
                bi("稳定成功 ≥ 3 次的路线会出现在空对话首页", "Routes with >= 3 clean successes"),
                first = true,
            ) {
                RowValue("${activeQuick.size}")
            }
            activeQuick.take(4).forEach { wf ->
                ListRow(
                    icon = null,
                    title = wf.title,
                    subtitle = if (wf.pinnedToRecommended) {
                        bi("已成功 ${wf.successes} 次 · 已钉选至常用任务", "${wf.successes} clean runs · Pinned")
                    } else {
                        bi("已成功 ${wf.successes} 次", "${wf.successes} clean runs")
                    },
                    onClick = {
                        if (wf.pinnedToRecommended) {
                            Toast.makeText(
                                context,
                                bi("已在侧栏「常用任务」中", "Already in Recommended Tasks"),
                                Toast.LENGTH_SHORT,
                            ).show()
                        } else {
                            scope.launch {
                                val pinned = withContext(Dispatchers.IO) { engine.pinQuickTaskToRecommended(wf.routeId) }
                                val msg = if (pinned) {
                                    bi("已添加到侧栏「常用任务」", "Pinned to Recommended Tasks")
                                } else {
                                    bi("未能添加（常用任务已满或已在列表中）", "Could not pin (Recommended Tasks full or already pinned)")
                                }
                                Toast.makeText(context, msg, Toast.LENGTH_SHORT).show()
                            }
                        }
                    },
                ) {
                    MikaButton(
                        text = bi("移除", "Dismiss"),
                        kind = ButtonKind.Text,
                        size = ButtonSize.Small,
                        onClick = {
                            scope.launch {
                                withContext(Dispatchers.IO) { engine.dismissQuickTask(wf.routeId) }
                            }
                        },
                    )
                }
            }

            val broken = report?.brokenRoutes.orEmpty()
            ListRow(
                MikaIcons.Refresh,
                bi("异常或卡顿路线", "Broken or Stale Routes"),
                if (broken.isEmpty()) bi("所有已保存路线状态健康", "All saved routes are healthy")
                else bi("${broken.size} 条路线多次未命中或停用", "${broken.size} routes disabled or missing"),
            ) {
                if (broken.isNotEmpty()) {
                    MikaButton(
                        text = bi("清理全部", "Clean All"),
                        kind = ButtonKind.Tonal,
                        size = ButtonSize.Small,
                        onClick = {
                            scope.launch {
                                val count = withContext(Dispatchers.IO) { engine.cleanAllBrokenRoutes() }
                                reloadHealth()
                                Toast.makeText(
                                    context,
                                    bi("已清理 $count 条失效自动路线", "Cleaned $count broken auto-routes"),
                                    Toast.LENGTH_SHORT,
                                ).show()
                            }
                        },
                    )
                } else {
                    RowValue("0")
                }
            }

            val riskySkills = report?.riskySkills.orEmpty()
            riskySkills.take(3).forEach { sk ->
                ListRow(
                    MikaIcons.Wrench,
                    sk.name,
                    bi("状态：${sk.status.name} · 失败 ${sk.failureCount} 次", "Status: ${sk.status.name}, failures: ${sk.failureCount}"),
                ) {
                    if (sk.status.name != "suspended") {
                        MikaButton(
                            text = bi("停用", "Suspend"),
                            kind = ButtonKind.Tonal,
                            size = ButtonSize.Small,
                            onClick = {
                                scope.launch {
                                    withContext(Dispatchers.IO) { engine.suspendSkill(sk.name) }
                                    reloadHealth()
                                }
                            },
                        )
                    } else {
                        StatusPill(bi("已停用", "Suspended"), PillTone.Warn)
                    }
                }
            }

            val staleNotes = report?.staleKnowledge.orEmpty()
            staleNotes.take(3).forEach { note ->
                ListRow(
                    MikaIcons.Book,
                    note.appLabel,
                    bi("应用经验（${note.stage.name} · 失败 ${note.failureCount}）", "${note.stage.name} · failures: ${note.failureCount}"),
                ) {
                    MikaButton(
                        text = bi("归档", "Archive"),
                        kind = ButtonKind.Tonal,
                        size = ButtonSize.Small,
                        onClick = {
                            scope.launch {
                                withContext(Dispatchers.IO) { engine.rejectKnowledge(note.id) }
                                reloadHealth()
                            }
                        },
                    )
                }
            }
        }

        // 5. Reversible Evolution Audit Log
        GroupLabel(bi("自动优化审计日志（支持一键撤销）", "Audit Log & One-Tap Undo"))
        GroupCard {
            val actions = state.auditLog
            if (actions.isEmpty()) {
                ListRow(
                    MikaIcons.Info,
                    bi("暂无自动调优记录", "No automatic adjustments yet"),
                    bi("当同一应用连续遇到卡顿、未核实结论或成功沉淀高频流程时，记录会出现在这里", "Self-tuning actions appear here with instant undo"),
                    first = true,
                )
            } else {
                actions.take(15).forEachIndexed { idx, action ->
                    val undoable = !action.undone && action.kind in UNDOABLE_KINDS
                    ListRow(
                        icon = null,
                        title = action.title,
                        subtitle = action.detail,
                        first = idx == 0,
                    ) {
                        when {
                            action.undone -> StatusPill(bi("已撤销", "Undone"), PillTone.Neutral)
                            undoable -> MikaButton(
                                text = bi("撤销", "Undo"),
                                kind = ButtonKind.Tonal,
                                size = ButtonSize.Small,
                                onClick = {
                                    scope.launch {
                                        withContext(Dispatchers.IO) { engine.undoAction(action.id) }
                                        reloadHealth()
                                    }
                                },
                            )
                        }
                    }
                }
            }
        }

        FooterNote(
            bi(
                "所有调优严格在 OpenAsk 独立扩展层运行：未出现连续异常时不会改动系统提示词（保持 100% 提示词前缀缓存命中），且每一步自动调整均可随时撤销。",
                "Runs strictly in OpenAsk's extension layer: prompt prefixes stay untouched on healthy runs to preserve cache hits, and every automatic change can be undone.",
            ),
        )
        Spacer(Modifier.height(24.dp))
    }
}

@Composable
private fun HeroMetricCell(label: String, value: String, modifier: Modifier = Modifier) {
    val c = MikaTheme.colors
    Column(
        modifier
            .clip(RoundedCornerShape(12.dp))
            .background(c.surface)
            .border(0.5.dp, c.edge, RoundedCornerShape(12.dp))
            .padding(horizontal = 10.dp, vertical = 8.dp),
        verticalArrangement = Arrangement.spacedBy(2.dp),
    ) {
        Text(label, style = MikaType.Micro, color = c.ink3, maxLines = 1, overflow = TextOverflow.Ellipsis)
        Text(value, style = MikaType.BodyStrong, color = c.ink, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

private val UNDOABLE_KINDS = setOf(
    ActionKind.PACE_DOWNGRADE,
    ActionKind.PROMPT_GUARD,
    ActionKind.QUICK_PROMOTE,
)
