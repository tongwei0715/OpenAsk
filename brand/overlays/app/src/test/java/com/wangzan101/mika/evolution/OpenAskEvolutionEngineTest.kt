package com.wangzan101.mika.evolution

import com.wangzan101.mika.core.agent.FailKind
import com.wangzan101.mika.core.agent.RunOutcome
import com.wangzan101.mika.core.agent.TaskState
import com.wangzan101.mika.core.cap.phone.OperatingPace
import com.wangzan101.mika.core.learn.knowledge.AppKnowledgeDraft
import com.wangzan101.mika.core.learn.knowledge.AppKnowledgeStage
import com.wangzan101.mika.core.learn.replay.Anchors
import com.wangzan101.mika.core.learn.replay.Route
import com.wangzan101.mika.core.learn.replay.RouteStep
import com.wangzan101.mika.core.learn.skills.PersonalSkill
import com.wangzan101.mika.core.learn.skills.SkillStatus
import com.wangzan101.mika.core.run.record.RunEvent
import com.wangzan101.mika.core.run.record.RunMetrics
import com.wangzan101.mika.core.screen.observation.Place
import java.io.File
import java.nio.file.Files
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertSame
import org.junit.Assert.assertTrue
import org.junit.Test

class OpenAskEvolutionEngineTest {

    private class Harness(
        val dir: File,
        var now: Long = 1_700_000_000_000L,
        val advisor: (suspend (String, String) -> String?)? = null,
    ) {
        var policy = EvolutionPolicy()
        var paces = mutableMapOf<String, OperatingPace>()
        val routes = mutableListOf<Route>()
        val skills = mutableListOf<PersonalSkill>()
        val knowledge = mutableListOf<AppKnowledgeDraft>()
        val metrics = mutableListOf<RunMetrics>()
        val recommended = mutableListOf<Pair<String, String>>()

        fun buildEngine(loadOnInit: Boolean = true): OpenAskEvolutionEngine = OpenAskEvolutionEngine(
            dir = dir,
            readPolicy = { policy },
            writePolicy = { policy = it },
            readPaceOverrides = { paces.toMap() },
            writePaceOverrides = { paces = it.toMutableMap() },
            routesReader = { routes.toList() },
            routeRemover = { id -> routes.removeAll { it.id == id } },
            skillsReader = { skills.toList() },
            skillSuspender = { name ->
                val idx = skills.indexOfFirst { it.name == name }
                if (idx >= 0) {
                    skills[idx] = skills[idx].copy(status = SkillStatus.suspended)
                    true
                } else {
                    false
                }
            },
            knowledgeReader = { knowledge.toList() },
            knowledgeRejector = { id ->
                val idx = knowledge.indexOfFirst { it.id == id }
                if (idx >= 0) {
                    knowledge[idx] = knowledge[idx].copy(stage = AppKnowledgeStage.Archived)
                    true
                } else {
                    false
                }
            },
            metricsReader = { metrics.toList() },
            recommendedAdd = { t, p ->
                recommended += (t to p)
                true
            },
            advisorComplete = advisor,
            selfPackage = "ai.openask.app",
            loadOnInit = loadOnInit,
            nowMs = { now },
        )
    }

    private fun failEvents(pkg: String, atMs: Long): List<RunEvent> = listOf(
        RunEvent.Observed(atMs = atMs, step = 1, text = "screen", source = "screen_read", place = Place.app(pkg)),
        RunEvent.Activity(atMs + 10, 1, "tap", "Tap button", failed = true),
    )

    private fun cleanEvents(pkg: String, atMs: Long): List<RunEvent> = listOf(
        RunEvent.Observed(atMs = atMs, step = 1, text = "screen", source = "screen_read", place = Place.app(pkg)),
        RunEvent.Activity(atMs + 10, 1, "tap", "Tap confirm", failed = false),
    )

    @Test
    fun promptCachePreservedWhenCleanAndGuardrailInjectedAfterTwoFailuresThenReset() {
        val root = Files.createTempDirectory("openask-evo-prompt").toFile()
        try {
            val h = Harness(root)
            val engine = h.buildEngine()
            val basePrompt = "SYSTEM PROMPT PREFIX"

            assertSame(basePrompt, engine.augmentSystemPrompt(basePrompt))

            // Single failure stays below threshold: prompt prefix remains untouched.
            engine.recordRun(
                RunSignalInput(
                    runId = "r1",
                    goal = "打开商店下单",
                    end = TaskState.Failed("timeout", FailKind.Model),
                    outcome = RunOutcome.NotPossible,
                    events = failEvents("com.example.shop", h.now),
                ),
            )
            assertSame(basePrompt, engine.augmentSystemPrompt(basePrompt))

            // Second consecutive failure activates compact guardrail.
            h.now += 5_000L
            engine.recordRun(
                RunSignalInput(
                    runId = "r2",
                    goal = "打开商店下单",
                    end = TaskState.Failed("timeout", FailKind.Model),
                    outcome = RunOutcome.NotPossible,
                    events = failEvents("com.example.shop", h.now),
                ),
            )
            val guarded = engine.augmentSystemPrompt(basePrompt, packagesHint = listOf("com.example.shop"))
            assertTrue(guarded.startsWith(basePrompt))
            assertTrue(guarded.contains("[OpenAsk Self-Evolution Guardrail]"))
            assertTrue(guarded.contains("com.example.shop"))

            // Unrelated goal preserves prefix cache invariance (`===` basePrompt).
            assertSame(basePrompt, engine.augmentSystemPrompt(basePrompt, goal = "今天天气怎么样"))
            // Matching goal keyword triggers the app guardrail.
            assertTrue(engine.augmentSystemPrompt(basePrompt, goal = "打开 shop 下单").contains("com.example.shop"))

            // Toggling off guardrail preserves exact basePrompt.
            engine.updatePolicy { it.copy(promptGuardrails = false) }
            assertSame(basePrompt, engine.augmentSystemPrompt(basePrompt))
            engine.updatePolicy { it.copy(promptGuardrails = true) }

            // Clean Done clears failure streak and restores exact prompt-cache invariance.
            h.now += 5_000L
            engine.recordRun(
                RunSignalInput(
                    runId = "r3",
                    goal = "打开商店下单",
                    end = TaskState.Succeeded("已完成下单"),
                    outcome = RunOutcome.Done,
                    events = cleanEvents("com.example.shop", h.now),
                ),
            )
            assertSame(basePrompt, engine.augmentSystemPrompt(basePrompt))
        } finally {
            root.deleteRecursively()
        }
    }

    @Test
    fun loopADowngradesAppPaceAndSupportsOneTapUndo() {
        val root = Files.createTempDirectory("openask-evo-pace").toFile()
        try {
            val h = Harness(root)
            val engine = h.buildEngine()
            val pkg = "com.example.shop"

            repeat(2) { idx ->
                h.now += 1_000L
                engine.recordRun(
                    RunSignalInput(
                        runId = "f$idx",
                        goal = "下单",
                        end = TaskState.Failed("err", FailKind.Model),
                        outcome = RunOutcome.Partial,
                        events = failEvents(pkg, h.now),
                    ),
                )
            }

            assertEquals(OperatingPace.STANDARD, h.paces[pkg])
            val paceAction = engine.state.value.auditLog.first { it.kind == ActionKind.PACE_DOWNGRADE }
            assertEquals(pkg, paceAction.target)
            assertFalse(paceAction.undone)

            assertTrue(engine.undoAction(paceAction.id))
            assertFalse(h.paces.containsKey(pkg))
            assertTrue(engine.state.value.auditLog.first { it.id == paceAction.id }.undone)
        } finally {
            root.deleteRecursively()
        }
    }

    @Test
    fun loopCAdaptiveReviewFollowsRiskAndDecaysOnCleanSuccess() {
        val root = Files.createTempDirectory("openask-evo-review").toFile()
        try {
            val h = Harness(root)
            val engine = h.buildEngine()

            assertFalse(engine.shouldReviewFinalAnswer("帮我点咖啡", listOf("com.example.shop")))

            engine.recordRun(
                RunSignalInput(
                    runId = "u1",
                    goal = "查账单",
                    end = TaskState.Succeeded("大概是 100", verified = true, unconfirmed = listOf("100")),
                    outcome = RunOutcome.Partial,
                    events = cleanEvents("com.example.shop", h.now),
                ),
            )

            assertTrue(engine.shouldReviewFinalAnswer("查账单", listOf("com.example.shop")))
            assertFalse(engine.shouldReviewFinalAnswer("看新闻", listOf("com.social.demo")))

            engine.recordRun(
                RunSignalInput(
                    runId = "c1",
                    goal = "查账单",
                    end = TaskState.Succeeded("账单为 100 元"),
                    outcome = RunOutcome.Done,
                    events = cleanEvents("com.example.shop", h.now + 2_000L),
                ),
            )
            assertFalse(engine.shouldReviewFinalAnswer("查账单", listOf("com.example.shop")))
        } finally {
            root.deleteRecursively()
        }
    }

    @Test
    fun loopDPromotesReliableRoutesCleansOnlyUntitledBrokenRoutesAndExportsRedactedJson() = runBlocking {
        val root = Files.createTempDirectory("openask-evo-routes").toFile()
        try {
            val h = Harness(root) { _, _ -> "建议关注商店支付节奏\n- 保持当前防抖档位" }
            val sampleStep = RouteStep("tap", "{}", null, Anchors("com.example.shop", emptyList()), Anchors("com.example.shop", emptyList()))
            h.routes += Route(
                id = "r_good",
                template = "每天打卡领积分",
                slots = 0,
                packages = listOf("com.example.shop"),
                appVersions = emptyMap(),
                steps = listOf(sampleStep),
                successes = 4,
                disabled = false,
                lastUsedMs = h.now,
            )
            h.routes += Route(
                id = "r_broken",
                template = "失效系统路线",
                slots = 0,
                packages = listOf("com.example.old"),
                appVersions = emptyMap(),
                steps = listOf(sampleStep),
                successes = 0,
                consecutiveMisses = 4,
                disabled = true,
                lastUsedMs = h.now,
                title = null,
            )
            h.routes += Route(
                id = "r_titled",
                template = "用户导入路线",
                slots = 0,
                packages = listOf("com.example.old"),
                appVersions = emptyMap(),
                steps = listOf(sampleStep),
                successes = 0,
                disabled = true,
                lastUsedMs = h.now,
                title = "保留的手工路线",
            )

            val engine = h.buildEngine()
            engine.recordRun(
                RunSignalInput(
                    runId = "r_secret",
                    goal = "使用 sk-testsecret1234567890abcd 和 https://auth.example.com/cb?token=secret123 验证码 482910 查询 Bearer abcdefghij123456 JWT eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3OCJ9.abcDEF123456",
                    end = TaskState.Succeeded("查询完成"),
                    outcome = RunOutcome.Done,
                    events = cleanEvents("cn.demo.wallet.app", h.now),
                ),
            )
            assertEquals(listOf("cn.demo.wallet.app"), engine.state.value.recentRuns.first().packages)

            val quick = engine.quickLaunchTasks()
            assertEquals(1, quick.size)
            assertEquals("r_good", quick.first().routeId)
            assertTrue(engine.pinQuickTaskToRecommended("r_good"))
            assertEquals(1, h.recommended.size)
            assertFalse(engine.pinQuickTaskToRecommended("r_good"))
            assertEquals(1, h.recommended.size)

            assertTrue(engine.dismissQuickTask("r_good"))
            assertTrue(engine.quickLaunchTasks().isEmpty())

            val cleaned = engine.cleanAllBrokenRoutes()
            assertEquals(1, cleaned)
            assertEquals(listOf("r_good", "r_titled"), h.routes.map { it.id })

            val diag = engine.runDiagnosis(useAi = true)
            assertEquals("ai", diag.source)
            assertNotNull(engine.state.value.lastDiagnosis)

            val exported = engine.exportReportJson()
            assertFalse("API key must be redacted", exported.contains("sk-testsecret1234567890abcd"))
            assertFalse("OTP code must be redacted", exported.contains("482910"))
            assertFalse("URL token must be redacted", exported.contains("secret123"))
            assertFalse("JWT must be redacted", exported.contains("eyJhbGciOiJIUzI1NiJ9"))
            assertTrue(exported.contains("promotedQuickTasks"))
        } finally {
            root.deleteRecursively()
        }
    }

    @Test
    fun recoversCleanlyFromCorruptPersistedState() {
        val root = Files.createTempDirectory("openask-evo-corrupt").toFile()
        try {
            File(root, "openask_evolution_state.json").writeText("{not-valid-json!!!")
            val engine = Harness(root).buildEngine()
            assertEquals(0, engine.state.value.totalRunsObserved)
            assertTrue(engine.state.value.auditLog.isEmpty())
        } finally {
            root.deleteRecursively()
        }
    }

    @Test
    fun lazyLoadOnInitFalseHonorsPersistedDisabledPolicyAndStreaksWithoutRace() {
        val root = Files.createTempDirectory("openask-evo-lazy").toFile()
        try {
            val h = Harness(root)
            val engine1 = h.buildEngine()
            repeat(2) { idx ->
                h.now += 1_000L
                engine1.recordRun(
                    RunSignalInput(
                        runId = "f$idx",
                        goal = "打开商店下单",
                        end = TaskState.Failed("timeout", FailKind.Model),
                        outcome = RunOutcome.NotPossible,
                        events = failEvents("com.example.shop", h.now),
                    ),
                )
            }

            val basePrompt = "SYSTEM PROMPT PREFIX"
            h.policy = EvolutionPolicy(promptGuardrails = false, adaptiveAnswerReview = false)
            val engine2 = h.buildEngine(loadOnInit = false)
            assertSame(basePrompt, engine2.augmentSystemPrompt(basePrompt, packagesHint = listOf("com.example.shop")))
            assertFalse(engine2.shouldReviewFinalAnswer("查账单", listOf("com.example.shop")))

            h.policy = EvolutionPolicy(promptGuardrails = true, adaptiveAnswerReview = true)
            val engine3 = h.buildEngine(loadOnInit = false)
            assertTrue(
                engine3.augmentSystemPrompt(basePrompt, packagesHint = listOf("com.example.shop"))
                    .contains("[OpenAsk Self-Evolution Guardrail]"),
            )
            assertTrue(engine3.shouldReviewFinalAnswer("查账单", listOf("com.example.shop")))
        } finally {
            root.deleteRecursively()
        }
    }

    @Test
    fun generalScopeRequiresRepeatedUncertaintyBeforeEnablingGlobalReview() {
        val root = Files.createTempDirectory("openask-evo-general").toFile()
        try {
            val h = Harness(root)
            val engine = h.buildEngine()

            engine.recordRun(
                RunSignalInput(
                    runId = "g1",
                    goal = "查一下明天天气",
                    end = TaskState.Succeeded("大概晴", verified = true, unconfirmed = listOf("x")),
                    outcome = RunOutcome.Partial,
                    events = emptyList(),
                ),
            )
            assertFalse(engine.shouldReviewFinalAnswer("今天天气怎么样"))

            h.now += 1_000L
            engine.recordRun(
                RunSignalInput(
                    runId = "g2",
                    goal = "再查一下降雨概率",
                    end = TaskState.Succeeded("大概无雨", verified = true, unconfirmed = listOf("x")),
                    outcome = RunOutcome.Partial,
                    events = emptyList(),
                ),
            )
            assertTrue(engine.shouldReviewFinalAnswer("今天天气怎么样"))

            h.now += 1_000L
            engine.recordRun(
                RunSignalInput(
                    runId = "g3",
                    goal = "查一下空气质量",
                    end = TaskState.Succeeded("优"),
                    outcome = RunOutcome.Done,
                    events = emptyList(),
                ),
            )
            assertFalse(engine.shouldReviewFinalAnswer("今天天气怎么样"))
        } finally {
            root.deleteRecursively()
        }
    }
}
