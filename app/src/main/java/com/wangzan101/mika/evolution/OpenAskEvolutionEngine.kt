package com.wangzan101.mika.evolution

import android.content.Context
import android.content.SharedPreferences
import com.wangzan101.mika.MikaApp
import com.wangzan101.mika.core.agent.RunOutcome
import com.wangzan101.mika.core.agent.TaskState
import com.wangzan101.mika.core.cap.phone.OperatingPace
import com.wangzan101.mika.core.learn.knowledge.AppKnowledgeDraft
import com.wangzan101.mika.core.learn.knowledge.AppKnowledgeStage
import com.wangzan101.mika.core.learn.replay.Route
import com.wangzan101.mika.core.learn.skills.PersonalSkill
import com.wangzan101.mika.core.learn.skills.SkillStatus
import com.wangzan101.mika.core.model.Author
import com.wangzan101.mika.core.model.ChatModel
import com.wangzan101.mika.core.model.Message
import com.wangzan101.mika.core.model.ModelRole
import com.wangzan101.mika.core.model.Part
import com.wangzan101.mika.core.model.Role
import com.wangzan101.mika.core.run.record.Redactor
import com.wangzan101.mika.core.run.record.RunEvent
import com.wangzan101.mika.core.run.record.RunMetrics
import com.wangzan101.mika.core.run.record.RunStats
import com.wangzan101.mika.core.screen.observation.PlaceKind
import com.wangzan101.mika.core.workspace.AtomicFiles
import com.wangzan101.mika.knowledge.FileRouteStore
import com.wangzan101.mika.memory.MemoryRuntime
import com.wangzan101.mika.record.RunRecordStore
import com.wangzan101.mika.settings.FeatureFlags
import com.wangzan101.mika.settings.ProviderStore
import com.wangzan101.mika.settings.modelFor
import java.io.File
import java.util.UUID
import java.util.concurrent.ConcurrentHashMap
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import kotlinx.coroutines.withTimeoutOrNull
import kotlinx.serialization.Serializable
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json

@Serializable
enum class ActionKind {
    PACE_DOWNGRADE,
    PROMPT_GUARD,
    ROUTE_CLEANUP,
    SKILL_SUSPEND,
    KNOWLEDGE_ARCHIVE,
    QUICK_PROMOTE,
}

@Serializable
data class EvolutionPolicy(
    val autoPaceAdaptation: Boolean = true,
    val promptGuardrails: Boolean = true,
    val adaptiveAnswerReview: Boolean = true,
    val autoPromoteWorkflows: Boolean = true,
)

@Serializable
data class RiskRecord(
    val score: Int,
    val updatedAtMs: Long,
)

@Serializable
data class QuickWorkflow(
    val id: String,
    val routeId: String,
    val title: String,
    val prompt: String,
    val packageName: String = "",
    val successes: Int = 0,
    val dismissed: Boolean = false,
    val pinnedToRecommended: Boolean = false,
    val promotedAtMs: Long = 0L,
)

@Serializable
data class RunSignal(
    val runId: String,
    val atMs: Long,
    val goalPreview: String,
    val outcome: String,
    val succeeded: Boolean,
    val packages: List<String> = emptyList(),
    val retryWaitMs: Long = 0L,
    val totalMs: Long = 0L,
    val failureKey: String? = null,
    val failureSummary: String? = null,
)

@Serializable
data class EvolutionAction(
    val id: String,
    val atMs: Long,
    val kind: ActionKind,
    val target: String,
    val title: String,
    val detail: String,
    val previousValue: String? = null,
    val newValue: String? = null,
    val undone: Boolean = false,
)

@Serializable
data class AdvisorDiagnosis(
    val atMs: Long,
    val source: String,
    val summary: String,
    val recommendations: List<String> = emptyList(),
)

@Serializable
data class EvolutionState(
    val version: Int = 1,
    val totalRunsObserved: Int = 0,
    val patternStreaks: Map<String, Int> = emptyMap(),
    val riskRecords: Map<String, RiskRecord> = emptyMap(),
    val promotedQuickTasks: List<QuickWorkflow> = emptyList(),
    val recentRuns: List<RunSignal> = emptyList(),
    val auditLog: List<EvolutionAction> = emptyList(),
    val lastDiagnosis: AdvisorDiagnosis? = null,
)

data class RunSignalInput(
    val runId: String,
    val goal: String,
    val end: TaskState,
    val outcome: RunOutcome,
    val events: List<RunEvent>,
    val packages: List<String> = emptyList(),
    val durationMs: Long = 0L,
)

data class RouteHealthItem(
    val id: String,
    val title: String,
    val packages: List<String>,
    val successes: Int,
    val misses: Int,
    val blocked: Int,
    val disabled: Boolean,
)

data class SkillHealthItem(
    val name: String,
    val status: SkillStatus,
    val failureCount: Int,
)

data class KnowledgeHealthItem(
    val id: String,
    val appLabel: String,
    val stage: AppKnowledgeStage,
    val failureCount: Int,
)

data class EvolutionHealthReport(
    val stats: RunStats,
    val totalRoutes: Int,
    val brokenRoutes: List<RouteHealthItem>,
    val activeSkills: Int,
    val trialSkills: Int,
    val suspendedSkills: Int,
    val riskySkills: List<SkillHealthItem>,
    val verifiedKnowledge: Int,
    val trialKnowledge: Int,
    val draftKnowledge: Int,
    val staleKnowledge: List<KnowledgeHealthItem>,
    val paceOverrides: Map<String, OperatingPace>,
)

@Serializable
private data class DiagnosticsExport(
    val generatedAtMs: Long,
    val policy: EvolutionPolicy,
    val totalRunsObserved: Int,
    val metricsRuns: Int,
    val successRatePercent: Int,
    val medianDurationMs: Long,
    val patternStreaks: Map<String, Int>,
    val riskRecords: Map<String, RiskRecord>,
    val paceOverrides: Map<String, String>,
    val promotedQuickTasks: List<QuickWorkflow>,
    val brokenRouteCount: Int,
    val suspendedSkillCount: Int,
    val recentAudit: List<EvolutionAction>,
    val lastDiagnosis: AdvisorDiagnosis?,
)

/**
 * OpenAsk Pro Self-Evolution Engine ("OpenAsk 自进化中枢").
 *
 * Isolates all self-optimizing loops in the app-layer overlay without touching core business logic:
 * - Loop A: Auto-adapts per-app [OperatingPace] on repeated failures (fully reversible).
 * - Loop B: Prompt-cache-safe system prompt guardrails (returns `basePrompt` verbatim when clean).
 * - Loop C: Adaptive final-answer review gate for historically uncertain/failing packages (keeps D20 default false).
 * - Loop D: Auto-curation of reliable >= 3-success routes into quick-launch workflows + experience hygiene & Pro advisor.
 */
class OpenAskEvolutionEngine(
    private val dir: File,
    private val readPolicy: () -> EvolutionPolicy,
    private val writePolicy: (EvolutionPolicy) -> Unit,
    private val readPaceOverrides: () -> Map<String, OperatingPace>,
    private val writePaceOverrides: (Map<String, OperatingPace>) -> Unit,
    private val routesReader: () -> List<Route>,
    private val routeRemover: (String) -> Unit,
    private val skillsReader: () -> List<PersonalSkill>,
    private val skillSuspender: (String) -> Boolean,
    private val knowledgeReader: () -> List<AppKnowledgeDraft>,
    private val knowledgeRejector: (String) -> Boolean,
    private val metricsReader: () -> List<RunMetrics>,
    private val recommendedAdd: ((title: String, prompt: String) -> Boolean)? = null,
    private val advisorComplete: (suspend (system: String, user: String) -> String?)? = null,
    private val selfPackage: String = DEFAULT_SELF_PACKAGE,
    private val loadOnInit: Boolean = true,
    private val nowMs: () -> Long = { System.currentTimeMillis() },
) {
    private val lock = Any()
    private val policyLock = Any()
    private val stateFile = File(dir, STATE_FILE)
    private val ownPackages = setOf(selfPackage, DEFAULT_SELF_PACKAGE)
    private val ioScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    @Volatile private var policyLoaded = loadOnInit
    @Volatile private var stateLoaded = loadOnInit

    private val _policy = MutableStateFlow(if (loadOnInit) readPolicy() else EvolutionPolicy())
    val policy: StateFlow<EvolutionPolicy> = _policy.asStateFlow()

    private val _state = MutableStateFlow(if (loadOnInit) loadStateFromDisk() else EvolutionState())
    val state: StateFlow<EvolutionState> = _state.asStateFlow()

    init {
        if (!loadOnInit) {
            ioScope.launch {
                ensurePolicyLoaded()
                synchronized(lock) { ensureLoadedLocked() }
            }
        }
    }

    fun updatePolicy(transform: (EvolutionPolicy) -> EvolutionPolicy) {
        synchronized(policyLock) {
            if (!policyLoaded) {
                _policy.value = readPolicy()
                policyLoaded = true
            }
            val next = transform(_policy.value)
            writePolicy(next)
            _policy.value = next
        }
    }

    fun quickLaunchTasks(limit: Int = 4): List<QuickWorkflow> =
        ensureStateLoaded().promotedQuickTasks
            .asSequence()
            .filter { !it.dismissed }
            .sortedWith(compareByDescending<QuickWorkflow> { it.successes }.thenByDescending { it.promotedAtMs })
            .take(limit)
            .toList()

    /**
     * Prompt-cache invariant hook:
     * Returns [basePrompt] verbatim unless `promptGuardrails` is active AND an active streak (>= 2) matches
     * [packagesHint], [goal], or general scope — preserving prefix cache hits on unrelated turns.
     */
    fun augmentSystemPrompt(basePrompt: String, goal: String = "", packagesHint: List<String> = emptyList()): String {
        val currentPolicy = ensurePolicyLoaded()
        if (!currentPolicy.promptGuardrails) return basePrompt
        val lowerGoal = goal.lowercase()
        val activeKeys = ensureStateLoaded().patternStreaks
            .asSequence()
            .filter { (_, count) -> count >= STREAK_THRESHOLD }
            .map { it.key }
            .filter { key ->
                val scope = key.substringBefore(':')
                when {
                    scope == GENERAL_SCOPE -> true
                    packagesHint.isNotEmpty() -> scope in packagesHint
                    else -> packageMatchesGoal(scope, lowerGoal)
                }
            }
            .sorted()
            .take(MAX_GUARDRAILS)
            .toList()
        if (activeKeys.isEmpty()) return basePrompt

        val bullets = activeKeys.joinToString("\n") { key -> "- ${guardrailText(key)}" }
        return "$basePrompt\n\n[OpenAsk Self-Evolution Guardrail]\n$bullets"
    }

    /**
     * Preserves D20 default-false fast execution on clean tasks; enables `reviewFinalAnswer` only when
     * `adaptiveAnswerReview` is enabled and target context carries recent non-expired uncertainty/failure risk.
     */
    fun shouldReviewFinalAnswer(goal: String = "", packagesHint: List<String> = emptyList()): Boolean {
        if (!ensurePolicyLoaded().adaptiveAnswerReview) return false
        val now = nowMs()
        val activeRisks = ensureStateLoaded().riskRecords.filterValues { rec ->
            rec.score >= 1 && (now - rec.updatedAtMs) <= RISK_TTL_MS
        }
        if (activeRisks.isEmpty()) return false
        if (packagesHint.isNotEmpty()) {
            return packagesHint.any { pkg -> pkg !in ownPackages && activeRisks.containsKey(pkg) }
        }
        val generalRisk = activeRisks[GENERAL_SCOPE]
        if (generalRisk != null && generalRisk.score >= STREAK_THRESHOLD && (now - generalRisk.updatedAtMs) <= GENERAL_RISK_WINDOW_MS) {
            return true
        }
        val lowerGoal = goal.lowercase()
        if (lowerGoal.isBlank()) return false
        return activeRisks.any { (pkg, rec) ->
            pkg != GENERAL_SCOPE && rec.score >= STREAK_THRESHOLD && (now - rec.updatedAtMs) <= GENERAL_RISK_WINDOW_MS && packageMatchesGoal(pkg, lowerGoal)
        }
    }

    fun recordRun(input: RunSignalInput) {
        val curPolicy = ensurePolicyLoaded()
        synchronized(lock) {
            ensureLoadedLocked()
            val now = nowMs()
            val prevState = pruneExpiredRisks(_state.value, now)
            val observedPackages = extractPackages(input.packages, input.events)
            val isSucceeded = input.end is TaskState.Succeeded
            val unconfirmedCount = (input.end as? TaskState.Succeeded)?.unconfirmed?.size ?: 0
            val doubtful = (input.end as? TaskState.Succeeded)?.doubtful == true
            val isCleanSuccess = isSucceeded && input.outcome == RunOutcome.Done && unconfirmedCount == 0 && !doubtful

            val failedTools = input.events.count { it is RunEvent.Activity && it.failed }
            val ineffectiveActions = input.events.count { it is RunEvent.ActionTarget && !it.effective }
            val replayMisses = input.events.count { it is RunEvent.Replay && !it.matched }
            val retryWaitMs = input.events.filterIsInstance<RunEvent.ModelReply>().sumOf { it.retryWaitMs }

            val failureCategory: String? = when {
                isCleanSuccess && failedTools < 2 && ineffectiveActions < 2 && replayMisses < 2 -> null
                replayMisses >= 2 -> CAT_REPLAY_MISS
                ineffectiveActions >= 2 -> CAT_ACTION_INEFFECTIVE
                unconfirmedCount > 0 || doubtful -> CAT_UNCONFIRMED
                failedTools >= 1 -> CAT_TOOL_ERROR
                !isSucceeded || input.outcome == RunOutcome.Partial || input.outcome == RunOutcome.NotPossible -> CAT_PARTIAL
                else -> null
            }

            val primaryScope = observedPackages.firstOrNull() ?: GENERAL_SCOPE
            val failureKey = failureCategory?.let { "$primaryScope:$it" }
            val streaks = prevState.patternStreaks.toMutableMap()
            val risks = prevState.riskRecords.toMutableMap()
            val audit = prevState.auditLog.toMutableList()

            if (failureKey == null) {
                val clearedScopes = observedPackages.toSet() + GENERAL_SCOPE
                streaks.keys.removeAll { key -> clearedScopes.any { scope -> key.startsWith("$scope:") } }
                for (scope in clearedScopes) {
                    val cur = risks[scope] ?: continue
                    val nextScore = cur.score - 1
                    if (nextScore <= 0) risks.remove(scope) else risks[scope] = cur.copy(score = nextScore)
                }
            } else {
                val prevStreak = streaks[failureKey] ?: 0
                val nextStreak = (prevStreak + 1).coerceAtMost(MAX_STREAK)
                streaks[failureKey] = nextStreak
                trimStreaks(streaks)

                val riskTargets = observedPackages.ifEmpty {
                    if (unconfirmedCount > 0 || doubtful) listOf(GENERAL_SCOPE) else emptyList()
                }
                for (target in riskTargets) {
                    val old = risks[target]?.score ?: 0
                    risks[target] = RiskRecord((old + 1).coerceAtMost(MAX_RISK_SCORE), now)
                }

                // Loop B log when threshold crosses 1 -> 2
                if (curPolicy.promptGuardrails && prevStreak < STREAK_THRESHOLD && nextStreak >= STREAK_THRESHOLD) {
                    audit.add(
                        0,
                        EvolutionAction(
                            id = newId(),
                            atMs = now,
                            kind = ActionKind.PROMPT_GUARD,
                            target = failureKey,
                            title = sanitizeText("启用防错护栏 · $primaryScope", 64),
                            detail = sanitizeText(guardrailText(failureKey), 160),
                            previousValue = prevStreak.toString(),
                            newValue = nextStreak.toString(),
                        ),
                    )
                }

                // Loop A: Step down per-app OperatingPace when concrete app repeats failures >= 2
                if (curPolicy.autoPaceAdaptation && nextStreak >= STREAK_THRESHOLD && primaryScope != GENERAL_SCOPE) {
                    val overrides = readPaceOverrides().toMutableMap()
                    val prevPace = overrides[primaryScope]
                    val nextPace = when (prevPace) {
                        null, OperatingPace.FAST -> OperatingPace.STANDARD
                        OperatingPace.STANDARD -> OperatingPace.HUMAN
                        OperatingPace.HUMAN -> null
                    }
                    if (nextPace != null) {
                        overrides[primaryScope] = nextPace
                        writePaceOverrides(overrides)
                        audit.add(
                            0,
                            EvolutionAction(
                                id = newId(),
                                atMs = now,
                                kind = ActionKind.PACE_DOWNGRADE,
                                target = primaryScope,
                                title = sanitizeText("降速防抖 · $primaryScope", 64),
                                detail = sanitizeText(
                                    "${prevPace?.name ?: OperatingPace.FAST.name} → ${nextPace.name}（连续问题：$failureCategory）",
                                    140,
                                ),
                                previousValue = prevPace?.name ?: "",
                                newValue = nextPace.name,
                            ),
                        )
                    }
                }
            }

            val failureSummary = failureCategory?.let {
                sanitizeText("$it · fail=$failedTools, miss=$replayMisses, retry=${retryWaitMs}ms", 120)
            }
            val runSignal = RunSignal(
                runId = input.runId,
                atMs = now,
                goalPreview = sanitizeText(input.goal, 60),
                outcome = input.outcome.wire,
                succeeded = isSucceeded,
                packages = observedPackages,
                retryWaitMs = retryWaitMs,
                totalMs = input.durationMs,
                failureKey = failureKey,
                failureSummary = failureSummary,
            )

            val updatedRecent = (listOf(runSignal) + prevState.recentRuns.filterNot { it.runId == input.runId }).take(MAX_RECENT_RUNS)
            val draftState = prevState.copy(
                totalRunsObserved = prevState.totalRunsObserved + 1,
                patternStreaks = streaks,
                riskRecords = risks,
                recentRuns = updatedRecent,
                auditLog = audit.take(MAX_AUDIT_LOG),
            )
            val synced = syncWorkflowsLocked(draftState, curPolicy, now)
            persistStateLocked(synced)
        }
    }

    fun refresh(): EvolutionHealthReport {
        val curPolicy = ensurePolicyLoaded()
        synchronized(lock) {
            ensureLoadedLocked()
            val now = nowMs()
            val cur = pruneExpiredRisks(_state.value, now)
            val synced = syncWorkflowsLocked(cur, curPolicy, now)
            if (synced != _state.value) persistStateLocked(synced)
            return inspectHealthLocked()
        }
    }

    fun inspectHealth(): EvolutionHealthReport = synchronized(lock) {
        ensureLoadedLocked()
        inspectHealthLocked()
    }

    fun undoAction(actionId: String): Boolean = synchronized(lock) {
        ensureLoadedLocked()
        val st = _state.value
        val idx = st.auditLog.indexOfFirst { it.id == actionId && !it.undone }
        if (idx < 0) return@synchronized false
        val action = st.auditLog[idx]
        var nextQuickTasks = st.promotedQuickTasks
        val nextStreaks = st.patternStreaks.toMutableMap()

        when (action.kind) {
            ActionKind.PACE_DOWNGRADE -> {
                val overrides = readPaceOverrides().toMutableMap()
                val prevName = action.previousValue.orEmpty()
                if (prevName.isBlank()) {
                    overrides.remove(action.target)
                } else {
                    OperatingPace.entries.firstOrNull { it.name == prevName }?.let { overrides[action.target] = it }
                        ?: overrides.remove(action.target)
                }
                writePaceOverrides(overrides)
            }
            ActionKind.PROMPT_GUARD -> {
                nextStreaks.remove(action.target)
            }
            ActionKind.QUICK_PROMOTE -> {
                nextQuickTasks = nextQuickTasks.map { wf ->
                    if (wf.routeId == action.target) wf.copy(dismissed = true) else wf
                }
            }
            ActionKind.ROUTE_CLEANUP,
            ActionKind.SKILL_SUSPEND,
            ActionKind.KNOWLEDGE_ARCHIVE -> Unit
        }

        val updatedLog = st.auditLog.toMutableList().apply {
            this[idx] = action.copy(undone = true)
        }
        persistStateLocked(
            st.copy(
                patternStreaks = nextStreaks,
                promotedQuickTasks = nextQuickTasks,
                auditLog = updatedLog,
            ),
        )
        true
    }

    fun dismissQuickTask(routeId: String): Boolean = synchronized(lock) {
        ensureLoadedLocked()
        val st = _state.value
        if (st.promotedQuickTasks.none { it.routeId == routeId }) return@synchronized false
        val next = st.promotedQuickTasks.map { if (it.routeId == routeId) it.copy(dismissed = true) else it }
        persistStateLocked(st.copy(promotedQuickTasks = next))
        true
    }

    fun pinQuickTaskToRecommended(routeId: String): Boolean = synchronized(lock) {
        ensureLoadedLocked()
        val adder = recommendedAdd ?: return@synchronized false
        val st = _state.value
        val wf = st.promotedQuickTasks.firstOrNull { it.routeId == routeId && !it.dismissed } ?: return@synchronized false
        if (wf.pinnedToRecommended) return@synchronized false
        if (!adder(wf.title, wf.prompt)) return@synchronized false
        val next = st.promotedQuickTasks.map { if (it.routeId == routeId) it.copy(pinnedToRecommended = true) else it }
        persistStateLocked(st.copy(promotedQuickTasks = next))
        true
    }

    fun cleanBrokenRoute(routeId: String): Boolean = synchronized(lock) {
        ensureLoadedLocked()
        val route = routesReader().firstOrNull { it.id == routeId } ?: return@synchronized false
        routeRemover(routeId)
        val label = sanitizeText(route.title ?: route.template, 48)
        val audit = (
            listOf(
                EvolutionAction(
                    id = newId(),
                    atMs = nowMs(),
                    kind = ActionKind.ROUTE_CLEANUP,
                    target = routeId,
                    title = sanitizeText("清理失效路线 · $label", 64),
                    detail = sanitizeText("miss=${route.consecutiveMisses}, blocked=${route.consecutiveBlocked}", 120),
                ),
            ) + _state.value.auditLog
            ).take(MAX_AUDIT_LOG)
        val nextQuick = _state.value.promotedQuickTasks.filterNot { it.routeId == routeId }
        persistStateLocked(_state.value.copy(promotedQuickTasks = nextQuick, auditLog = audit))
        true
    }

    fun cleanAllBrokenRoutes(): Int = synchronized(lock) {
        ensureLoadedLocked()
        val targets = routesReader().filter { it.title == null && (it.disabled || it.consecutiveMisses >= 3 || it.consecutiveBlocked >= 3) }
        if (targets.isEmpty()) return@synchronized 0
        targets.forEach { routeRemover(it.id) }
        val removedIds = targets.map { it.id }.toSet()
        val audit = (
            listOf(
                EvolutionAction(
                    id = newId(),
                    atMs = nowMs(),
                    kind = ActionKind.ROUTE_CLEANUP,
                    target = "batch:${targets.size}",
                    title = "批量清理失效自动路线（${targets.size} 条）",
                    detail = "已移除连续失败或停用的系统自建路线，用户导入标题路线未动。",
                ),
            ) + _state.value.auditLog
            ).take(MAX_AUDIT_LOG)
        val nextQuick = _state.value.promotedQuickTasks.filterNot { it.routeId in removedIds }
        persistStateLocked(_state.value.copy(promotedQuickTasks = nextQuick, auditLog = audit))
        targets.size
    }

    fun suspendSkill(name: String): Boolean = synchronized(lock) {
        ensureLoadedLocked()
        if (!skillSuspender(name)) return@synchronized false
        val audit = (
            listOf(
                EvolutionAction(
                    id = newId(),
                    atMs = nowMs(),
                    kind = ActionKind.SKILL_SUSPEND,
                    target = name,
                    title = sanitizeText("停用低效技能 · $name", 64),
                    detail = "已在技能目录标为停用，可随时在技能页恢复。",
                ),
            ) + _state.value.auditLog
            ).take(MAX_AUDIT_LOG)
        persistStateLocked(_state.value.copy(auditLog = audit))
        true
    }

    fun rejectKnowledge(id: String): Boolean = synchronized(lock) {
        ensureLoadedLocked()
        val draft = knowledgeReader().firstOrNull { it.id == id } ?: return@synchronized false
        if (!knowledgeRejector(id)) return@synchronized false
        val appLabel = sanitizeText(draft.display.ifBlank { draft.appName }, 40)
        val audit = (
            listOf(
                EvolutionAction(
                    id = newId(),
                    atMs = nowMs(),
                    kind = ActionKind.KNOWLEDGE_ARCHIVE,
                    target = id,
                    title = sanitizeText("归档低效应用经验 · $appLabel", 64),
                    detail = "已回退或归档试用/草稿知识，避免误导后续步骤。",
                ),
            ) + _state.value.auditLog
            ).take(MAX_AUDIT_LOG)
        persistStateLocked(_state.value.copy(auditLog = audit))
        true
    }

    suspend fun runDiagnosis(useAi: Boolean): AdvisorDiagnosis {
        val health = inspectHealth()
        val curState = _state.value
        val heuristic = buildLocalDiagnosis(health, curState)
        if (!useAi || advisorComplete == null) {
            synchronized(lock) {
                persistStateLocked(_state.value.copy(lastDiagnosis = heuristic))
            }
            return heuristic
        }

        val promptContext = buildString {
            appendLine("runs=${health.stats.runs}, succeeded=${health.stats.succeeded}, successRate=${(health.stats.successRate * 100).toInt()}%")
            appendLine("medianMs=${health.stats.medianTotalMs}, avgCalls=${"%.1f".format(health.stats.avgModelCalls)}, avgTokens=${health.stats.avgTokens.toInt()}")
            appendLine("routes=${health.totalRoutes}, brokenRoutes=${health.brokenRoutes.size}")
            appendLine("skills: active=${health.activeSkills}, trial=${health.trialSkills}, suspended=${health.suspendedSkills}")
            appendLine("knowledge: verified=${health.verifiedKnowledge}, trial=${health.trialKnowledge}, draft=${health.draftKnowledge}")
            appendLine("activeStreaks=${curState.patternStreaks}")
            appendLine("paceOverrides=${health.paceOverrides.mapValues { it.value.name }}")
        }
        val system = "You are OpenAsk's optimization advisor. Reply in concise Chinese with: 1) one-sentence health verdict; 2) up to 3 concrete actionable suggestions based strictly on the redacted telemetry."
        val reply = try {
            withTimeoutOrNull(ADVISOR_TIMEOUT_MS) { advisorComplete.invoke(system, sanitizeText(promptContext, 1200)) }
        } catch (e: CancellationException) {
            throw e
        } catch (_: Throwable) {
            null
        }
        val cleaned = reply?.trim()?.takeIf { it.isNotBlank() }?.let { sanitizeText(it, 800) }
        val diagnosis = if (cleaned != null) {
            val lines = cleaned.lines().map { it.trim().trimStart('-', '*', '•', ' ') }.filter { it.isNotBlank() }
            AdvisorDiagnosis(
                atMs = nowMs(),
                source = "ai",
                summary = lines.firstOrNull() ?: heuristic.summary,
                recommendations = lines.drop(1).take(4).ifEmpty { heuristic.recommendations },
            )
        } else {
            heuristic
        }
        synchronized(lock) {
            persistStateLocked(_state.value.copy(lastDiagnosis = diagnosis))
        }
        return diagnosis
    }

    fun exportReportJson(): String {
        val curPolicy = ensurePolicyLoaded()
        return synchronized(lock) {
            ensureLoadedLocked()
            val st = _state.value
            val health = inspectHealthLocked()
            val export = DiagnosticsExport(
                generatedAtMs = nowMs(),
                policy = curPolicy,
                totalRunsObserved = st.totalRunsObserved,
                metricsRuns = health.stats.runs,
                successRatePercent = (health.stats.successRate * 100).toInt(),
                medianDurationMs = health.stats.medianTotalMs,
                patternStreaks = st.patternStreaks,
                riskRecords = st.riskRecords,
                paceOverrides = health.paceOverrides.mapValues { it.value.name },
                promotedQuickTasks = st.promotedQuickTasks,
                brokenRouteCount = health.brokenRoutes.size,
                suspendedSkillCount = health.suspendedSkills,
                recentAudit = st.auditLog.take(20),
                lastDiagnosis = st.lastDiagnosis,
            )
            PRETTY_JSON.encodeToString(export)
        }
    }

    private fun buildLocalDiagnosis(health: EvolutionHealthReport, st: EvolutionState): AdvisorDiagnosis {
        val recs = mutableListOf<String>()
        if (health.brokenRoutes.isNotEmpty()) {
            recs += "发现 ${health.brokenRoutes.size} 条失效或卡顿的操作路线，建议一键清理以免回放误触发。"
        }
        if (health.riskySkills.isNotEmpty()) {
            recs += "有 ${health.riskySkills.size} 项个人技能近期失败较多或已停用，可在下方经验台账核对。"
        }
        if (health.staleKnowledge.isNotEmpty()) {
            recs += "有 ${health.staleKnowledge.size} 条试用/草稿应用经验长期未转化或屡次未生效，建议归档。"
        }
        val activeGuardCount = st.patternStreaks.count { it.value >= STREAK_THRESHOLD }
        if (activeGuardCount > 0) {
            recs += "当前激活 $activeGuardCount 条自愈防错护栏，系统已在连续失败的应用上下文注入紧凑提醒。"
        }
        if (recs.isEmpty()) {
            recs += if (health.stats.runs == 0) {
                "暂无足够任务样本；多运行几次日常任务后，中枢会自动沉淀高复用快捷流程与节奏调优。"
            } else {
                "整体运行健康（成功率 ${(health.stats.successRate * 100).toInt()}%），无需额外干预。"
            }
        }
        val summary = "共分析 ${health.stats.runs} 次任务执行，成功率 ${(health.stats.successRate * 100).toInt()}%，中位耗时 ${health.stats.medianTotalMs / 1000L}s。"
        return AdvisorDiagnosis(atMs = nowMs(), source = "heuristic", summary = summary, recommendations = recs.take(4))
    }

    private fun inspectHealthLocked(): EvolutionHealthReport {
        val metrics = metricsReader()
        val stats = RunStats.of(metrics)
        val routes = routesReader()
        val brokenRoutes = routes.filter {
            it.disabled || it.consecutiveMisses >= 2 || it.consecutiveBlocked >= 2
        }.map { r ->
            RouteHealthItem(
                id = r.id,
                title = sanitizeText(r.title ?: r.template, 48),
                packages = r.packages,
                successes = r.successes,
                misses = r.consecutiveMisses,
                blocked = r.consecutiveBlocked,
                disabled = r.disabled,
            )
        }
        val skills = skillsReader()
        val riskySkills = skills.filter {
            it.status == SkillStatus.suspended || it.outcomes.count { o -> o != SKILL_VERIFIED } >= 2
        }.map { s ->
            SkillHealthItem(
                name = s.name,
                status = s.status,
                failureCount = s.outcomes.count { o -> o != SKILL_VERIFIED },
            )
        }
        val knowledge = knowledgeReader()
        val now = nowMs()
        val staleKnowledge = knowledge.filter { d ->
            (d.stage == AppKnowledgeStage.Draft && (now - d.createdAt) >= STALE_DRAFT_MS) ||
                (d.stage == AppKnowledgeStage.Trial && d.trialOutcomes.count { !it } >= 2)
        }.map { d ->
            KnowledgeHealthItem(
                id = d.id,
                appLabel = sanitizeText(d.display.ifBlank { d.appName }, 40),
                stage = d.stage,
                failureCount = d.trialOutcomes.count { !it },
            )
        }
        return EvolutionHealthReport(
            stats = stats,
            totalRoutes = routes.size,
            brokenRoutes = brokenRoutes,
            activeSkills = skills.count { it.status == SkillStatus.active },
            trialSkills = skills.count { it.status == SkillStatus.trial },
            suspendedSkills = skills.count { it.status == SkillStatus.suspended },
            riskySkills = riskySkills,
            verifiedKnowledge = knowledge.count { it.stage == AppKnowledgeStage.Verified },
            trialKnowledge = knowledge.count { it.stage == AppKnowledgeStage.Trial },
            draftKnowledge = knowledge.count { it.stage == AppKnowledgeStage.Draft },
            staleKnowledge = staleKnowledge,
            paceOverrides = readPaceOverrides(),
        )
    }

    private fun syncWorkflowsLocked(st: EvolutionState, curPolicy: EvolutionPolicy, now: Long): EvolutionState {
        if (!curPolicy.autoPromoteWorkflows) return st
        val existingByRoute = st.promotedQuickTasks.associateBy { it.routeId }.toMutableMap()
        val audit = st.auditLog.toMutableList()
        var changed = false

        val qualified = routesReader()
            .filter { !it.disabled && it.successes >= PROMOTE_THRESHOLD }
            .sortedByDescending { it.successes }

        for (r in qualified) {
            val prev = existingByRoute[r.id]
            val title = sanitizeText((r.title ?: r.template).replace(SLOT_RE, "…"), 26)
            val prompt = sanitizeText(r.template.replace(SLOT_RE, "…"), 240)
            if (prev == null) {
                if (existingByRoute.values.count { !it.dismissed } >= MAX_QUICK_WORKFLOWS) continue
                val item = QuickWorkflow(
                    id = "wf_${r.id}",
                    routeId = r.id,
                    title = title,
                    prompt = prompt,
                    packageName = r.packages.firstOrNull().orEmpty(),
                    successes = r.successes,
                    promotedAtMs = now,
                )
                existingByRoute[r.id] = item
                audit.add(
                    0,
                    EvolutionAction(
                        id = newId(),
                        atMs = now,
                        kind = ActionKind.QUICK_PROMOTE,
                        target = r.id,
                        title = sanitizeText("沉淀快捷流程 · $title", 64),
                        detail = "路线已稳定成功 ${r.successes} 次，已置入对话首页快捷启动。",
                    ),
                )
                changed = true
            } else if (!prev.dismissed && prev.successes != r.successes) {
                existingByRoute[r.id] = prev.copy(successes = r.successes)
                changed = true
            }
        }
        if (!changed) return st
        val sorted = existingByRoute.values
            .sortedWith(compareByDescending<QuickWorkflow> { !it.dismissed }.thenByDescending { it.successes }.thenByDescending { it.promotedAtMs })
            .take(MAX_QUICK_WORKFLOW_STORAGE)
        return st.copy(promotedQuickTasks = sorted, auditLog = audit.take(MAX_AUDIT_LOG))
    }

    private fun extractPackages(explicit: List<String>, events: List<RunEvent>): List<String> {
        val raw = LinkedHashSet<String>()
        explicit.forEach { if (isAndroidPackage(it)) raw.add(it) }
        for (ev in events) {
            when (ev) {
                is RunEvent.Observed -> ev.place?.takeIf { it.kind == PlaceKind.App }?.name?.let { candidate ->
                    if (isAndroidPackage(candidate, trustedAppKind = true)) raw.add(candidate.trim())
                }
                is RunEvent.Media -> ev.place?.let { candidate ->
                    if (isAndroidPackage(candidate)) raw.add(candidate.trim())
                }
                else -> Unit
            }
        }
        return raw.toList()
    }

    private fun isAndroidPackage(candidate: String, trustedAppKind: Boolean = false): Boolean {
        val s = candidate.trim()
        if (s.isEmpty() || ' ' in s || s in ownPackages) return false
        if (!PACKAGE_RE.matches(s)) return false
        if (trustedAppKind) return true
        val tld = s.substringAfterLast('.').lowercase()
        return tld !in NON_PACKAGE_TLDS
    }

    private fun packageMatchesGoal(pkg: String, goalLower: String): Boolean {
        if (pkg == GENERAL_SCOPE || goalLower.isBlank()) return false
        val shortToken = pkg.substringAfterLast('.').lowercase()
        return pkg.lowercase() in goalLower || (shortToken.length >= 3 && shortToken in goalLower)
    }

    private fun ensurePolicyLoaded(): EvolutionPolicy {
        if (policyLoaded) return _policy.value
        synchronized(policyLock) {
            if (!policyLoaded) {
                _policy.value = readPolicy()
                policyLoaded = true
            }
            return _policy.value
        }
    }

    private fun ensureStateLoaded(): EvolutionState {
        if (stateLoaded) return _state.value
        synchronized(lock) {
            ensureLoadedLocked()
            return _state.value
        }
    }

    private fun ensureLoadedLocked() {
        if (stateLoaded) return
        _state.value = loadStateFromDisk()
        stateLoaded = true
    }

    private fun pruneExpiredRisks(st: EvolutionState, now: Long): EvolutionState {
        val kept = st.riskRecords.filterValues { (now - it.updatedAtMs) <= RISK_TTL_MS }
        return if (kept.size == st.riskRecords.size) st else st.copy(riskRecords = kept)
    }

    private fun trimStreaks(streaks: MutableMap<String, Int>) {
        if (streaks.size <= MAX_STREAK_KEYS) return
        val dropKeys = streaks.entries.sortedBy { it.value }.take(streaks.size - MAX_STREAK_KEYS).map { it.key }
        dropKeys.forEach { streaks.remove(it) }
    }

    private fun loadStateFromDisk(): EvolutionState {
        if (!stateFile.isFile) return EvolutionState()
        return try {
            JSON.decodeFromString(EvolutionState.serializer(), stateFile.readText())
        } catch (_: Throwable) {
            EvolutionState()
        }
    }

    private fun persistStateLocked(next: EvolutionState) {
        _state.value = next
        dir.mkdirs()
        runCatching {
            val encoded = JSON.encodeToString(EvolutionState.serializer(), next)
            AtomicFiles.write(
                stateFile,
                encoded,
                durable = false,
                move = AtomicFiles.Move.Rename,
                fallback = AtomicFiles.Fallback.WriteDirect,
            )
        }
    }

    private fun newId(): String = UUID.randomUUID().toString()

    private fun guardrailText(key: String): String {
        val target = key.substringBefore(':')
        return when (key.substringAfter(':', "")) {
            CAT_REPLAY_MISS -> "[$target] 历史回放步骤易漂移：操作前请先核对当前界面控件锚点，避免沿用失效步骤。"
            CAT_ACTION_INEFFECTIVE -> "[$target] 页面控件点击易失效：请检查可点击父容器与滚动位置，避免重复盲点。"
            CAT_TOOL_ERROR -> "[$target] 工具调用近期频繁异常：执行前请核验参数完整性与页面就绪状态。"
            CAT_UNCONFIRMED -> "[$target] 回答曾出现未核实声明：仅陈述工具确认到的事实，未确认项如实说明。"
            else -> "[$target] 近期任务曾多次未一次完成：每推进关键一步后核对结果再继续下一步。"
        }
    }

    companion object {
        private const val PREFS = "openask_evolution_policy"
        private const val DIR_NAME = "evolution"
        private const val STATE_FILE = "openask_evolution_state.json"
        private const val KEY_AUTO_PACE = "auto_pace"
        private const val KEY_PROMPT_GUARD = "prompt_guard"
        private const val KEY_ADAPTIVE_REVIEW = "adaptive_review"
        private const val KEY_AUTO_PROMOTE = "auto_promote"
        private const val DEFAULT_SELF_PACKAGE = "ai.openask.app"
        private const val GENERAL_SCOPE = "general"

        private const val CAT_REPLAY_MISS = "replay_miss"
        private const val CAT_ACTION_INEFFECTIVE = "action_ineffective"
        private const val CAT_TOOL_ERROR = "tool_error"
        private const val CAT_UNCONFIRMED = "unconfirmed"
        private const val CAT_PARTIAL = "partial_outcome"
        private const val SKILL_VERIFIED = "verified"

        const val STREAK_THRESHOLD = 2
        const val PROMOTE_THRESHOLD = 3
        private const val MAX_GUARDRAILS = 2
        private const val MAX_STREAK = 10
        private const val MAX_STREAK_KEYS = 30
        private const val MAX_RISK_SCORE = 3
        private const val MAX_RECENT_RUNS = 40
        private const val MAX_AUDIT_LOG = 50
        private const val MAX_QUICK_WORKFLOWS = 6
        private const val MAX_QUICK_WORKFLOW_STORAGE = 18
        private const val RISK_TTL_MS = 14L * 24 * 60 * 60_000L
        private const val GENERAL_RISK_WINDOW_MS = 6L * 60 * 60_000L
        private const val STALE_DRAFT_MS = 7L * 24 * 60 * 60_000L
        private const val ADVISOR_TIMEOUT_MS = 20_000L

        private val SLOT_RE = Regex("\\{\\d+\\}")
        private val PACKAGE_RE = Regex("^[a-zA-Z][a-zA-Z0-9_]*(\\.[a-zA-Z0-9_]+)+$")
        private val NON_PACKAGE_TLDS = setOf("local", "html", "htm", "json", "txt", "xml", "png", "jpg", "jpeg", "webp", "svg")
        private val URL_TOKEN_RE = Regex("https?://[^\\s\"'<>]+")

        private val JSON = Json { ignoreUnknownKeys = true; encodeDefaults = true }
        private val PRETTY_JSON = Json { prettyPrint = true; encodeDefaults = true }
        private val INSTANCES = ConcurrentHashMap<String, OpenAskEvolutionEngine>()

        internal fun sanitizeText(raw: String, maxLen: Int): String {
            val urlsMasked = URL_TOKEN_RE.replace(raw) { m -> Redactor.network(url = m.value).url ?: m.value }
            val redacted = Redactor.evidence(Redactor.pageData(urlsMasked))
            val cleaned = redacted.replace('\n', ' ').replace(Regex("\\s+"), " ").trim()
            return if (cleaned.length <= maxLen) cleaned else cleaned.take(maxLen - 1) + "…"
        }

        fun get(context: Context): OpenAskEvolutionEngine {
            val appCtx = context.applicationContext ?: context
            val evoDir = File(appCtx.filesDir, DIR_NAME)
            return INSTANCES.computeIfAbsent(evoDir.absolutePath) {
                val prefs: SharedPreferences = appCtx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                val flags = FeatureFlags.get(appCtx)
                val routeStore = (appCtx as? FileRouteStore.Owner)?.routes ?: FileRouteStore.create(appCtx)
                val memoryRuntime = MemoryRuntime.of(appCtx)
                val runStore = (appCtx as? MikaApp)?.runRecords ?: RunRecordStore(appCtx)
                val recommended = (appCtx as? MikaApp)?.recommendedTasks
                val providers = (appCtx as? ProviderStore.Owner)?.providers
                OpenAskEvolutionEngine(
                    dir = evoDir,
                    readPolicy = {
                        EvolutionPolicy(
                            autoPaceAdaptation = prefs.getBoolean(KEY_AUTO_PACE, true),
                            promptGuardrails = prefs.getBoolean(KEY_PROMPT_GUARD, true),
                            adaptiveAnswerReview = prefs.getBoolean(KEY_ADAPTIVE_REVIEW, true),
                            autoPromoteWorkflows = prefs.getBoolean(KEY_AUTO_PROMOTE, true),
                        )
                    },
                    writePolicy = { p ->
                        prefs.edit()
                            .putBoolean(KEY_AUTO_PACE, p.autoPaceAdaptation)
                            .putBoolean(KEY_PROMPT_GUARD, p.promptGuardrails)
                            .putBoolean(KEY_ADAPTIVE_REVIEW, p.adaptiveAnswerReview)
                            .putBoolean(KEY_AUTO_PROMOTE, p.autoPromoteWorkflows)
                            .apply()
                    },
                    readPaceOverrides = { flags.appPaceOverrides() },
                    writePaceOverrides = { flags.setAppPaceOverrides(it) },
                    routesReader = { routeStore.all() },
                    routeRemover = { routeStore.remove(it) },
                    skillsReader = { memoryRuntime.skills().list() },
                    skillSuspender = { name ->
                        memoryRuntime.skills().update(name) { it.copy(status = SkillStatus.suspended) } != null
                    },
                    knowledgeReader = { memoryRuntime.appKnowledge().all() },
                    knowledgeRejector = { id -> memoryRuntime.appKnowledge().reject(id) },
                    metricsReader = { runStore.metrics.all() },
                    recommendedAdd = recommended?.let { store ->
                        { title, prompt -> store.add(title, prompt) == null }
                    },
                    advisorComplete = providers?.let { store ->
                        { system, user -> completeWithAdvisor(store, system, user) }
                    },
                    selfPackage = appCtx.packageName ?: DEFAULT_SELF_PACKAGE,
                    loadOnInit = false,
                )
            }
        }

        private suspend fun completeWithAdvisor(store: ProviderStore, system: String, user: String): String? {
            val chatModel: ChatModel = store.modelFor(ModelRole.Light) ?: store.modelFor(ModelRole.Main) ?: return null
            val reply = chatModel.complete(
                system = system,
                messages = listOf(Message(Role.User, listOf(Part.Text(user)), Author.User)),
                tools = emptyList(),
            )
            return reply.parts.filterIsInstance<Part.Text>().joinToString("\n") { it.text }.trim().takeIf { it.isNotBlank() }
        }
    }
}
