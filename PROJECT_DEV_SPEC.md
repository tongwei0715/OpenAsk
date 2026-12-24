# PROJECT_DEV_SPEC.md — OpenAsk 工程规范与标准化操作手册（主文档）

> 本文档固化 OpenAsk **品牌与 UI 规范**、**零侵入三层隔离与深度二开边界**、**四大标准化 SOP（开工 / 打包校验 / 完工门禁 / 升级同步）** 以及 **Milestone 2–3 路线图**。

---

## 一、品牌与 UI 定稿规范（已锁定）

| 维度 | 定稿内容 | 说明与边界 |
| :--- | :--- | :--- |
| **应用名称** | 中英文统一 **OpenAsk**（`OpenAsk Dev` / `OpenAsk Logs`）；字标 `openask.` | 不再另设单独中文别名 |
| **包名（`applicationId`）** | `ai.openask.app` | 仅改 `applicationId`；内部 `namespace = "com.wangzan101.mika"` 保留原样，保证与原版 Mika 共存且升级零路径冲突 |
| **版本号规范** | `<上游版本>-oa.<迭代号>`（当前 `0.1.72-oa.1`、`versionCode = 75`） | 每次发版递增；对外若切换为 `1.0.0` 需同步调整 `tools/brand/brand_config` 配置与发版确认 |
| **终版 Logo 资产** | **OpenAsk Logo Kit v2（方向 2「双声共鸣波 / Reciprocal Dialogue Waves」）**，归档于 `brand/assets/`（同源包 `/Users/stark-tw/Downloads/OpenAsk-Logo-Kit-v2/`） | 造型：4 条等粗圆头对向圆弧、180° 旋转对称、零渐变；替代旧版 `openask-logo-final.zip` 与 `Open Ask App 图标套装.zip` |
| **品牌色彩体系** | **国际钴蓝 `#1B3FE4` + 纯白 `#FFFFFF`**（深色 `#0F1424` / `#5B82FF`）；应用内采用 **瓷白×深海钴**（`#F3F6FB` / `#2454D8`，深色 `#0B0E14` / `#4573F5`） | 桌面图标底色默认 `#FFFFFF`（搭配 `#1B3FE4` 钴蓝前景）；启动页浅/深色背景分别为 `#F3F6FB` / `#0B0E14` |
| **图标生成与适配** | `tools/brand/build_icons.py` 按 `brand/openask.yaml` 自动生成矢量与超采样位图 | `108dp` 前景采用 `0.78` 安全缩放（最大包络半径 `< 33.0dp`）；`24dp` 通知栏 `ic_notification.xml`、Android 13+ `<monochrome>` 与 `ic_openask_mark.xml` 均采用同源 4 弧圆头矢量；Compose 组件为 `OpenAskBrandMark.kt` |
| **默认 UI 主题** | 默认强调色为内置 **`Blue`**（瓷白×深海钴色板），完整保留排版与对比度安全色板 | 深度二开换肤时严格受 `AccentPaletteTest` 与 `OpenAskPaletteTest` 对比度门禁校验 |
| **自有渠道与目录** | 官网 `https://openask.ai`；仓库/更新/语音模型源 `tongwei0715/OpenAsk`；公共导出目录 `Music/OpenAsk`、`Pictures/OpenAsk`、`Movies/OpenAsk`、`Download/OpenAsk`、`Download/OpenAsk/share`、`OpenAsk Browser/` | 隐去原版个人微信群二维码与 X 行（保留 `brand/openask.yaml` 配置开关），清零 `wechat_qr.jpg`，页脚 `OpenAsk · openask.ai · © 2026`，`AutomaticUpdates` 默认关 |

---

## 二、零侵入隔离架构与深度二开分级边界

### 2.1 三层物理隔离 + 一道门禁
- **L0 上游基线层**：只读锁定上游正式 tag（当前 `v0.1.72`），`main` 不设 tracking 分支，严禁 `git merge upstream/*`。
- **L1 生成式换壳与独立文件层**：[brand/openask.yaml](brand/openask.yaml) + `brand/assets/` + `brand/overlays/` + [tools/brand/build_icons.py](tools/brand/build_icons.py) + [tools/brand/apply_brand.py](tools/brand/apply_brand.py)。从干净 tag 幂等重跑，所有 OpenAsk 独立新增文件均由 `brand/overlays/` 托管，要求 `--verify` 零 diff。
- **L2 极薄补丁层**：`brand/patches/*.patch`（由 [tools/brand/manage_patches.py](tools/brand/manage_patches.py) 自动导出与 `--verify` 强校验），收口 `app/` 极薄入口/样式改动及后续安全默认开关，严禁触碰 `core/src/main/`。
- **门禁校验层**：[tools/brand/check_residue.py](tools/brand/check_residue.py)（基于 Kotlin 词法器扫描全仓 13 语言/Kotlin/提示词/技能，非白名单残留为 0 方可放行）。

### 2.2 深度二开（独立 UI / 产品体验升级）冲突分级规范

任何新增品牌体验改动必须对照下表选区，保证后续持续同步上游不被覆盖：

| 层级 | 冲突风险 | 允许改动位置与做法 | 典型二开方向 |
| :--- | :--- | :--- | :--- |
| **Tier 1 零冲突层** | 极低（仅 Token / 数据 / 增量文件） | 修改主题 Token 文件或新增独立资源目录，不改布局代码骨架 | `ui/theme/Colors.kt`（瓷白×深海钴主题色）· `Tokens.kt`（字体/圆角/间距）· `Theme.kt`（`MikaMotion`）· `assets/miniapp-lib/1/mika-ui.css` · `assets/chat/empty_ideas.json` · `settings/ProviderPresets.kt` & `ProviderKeySites.kt`（自有网关置顶）· `assets/mcp/catalog.json` · 新增 `core/src/main/resources/{skills,knowledge}/<自有子目录>` · 独立 `plugins/` 插件 |
| **Tier 2 极薄 Patch 层** | 低（新建文件 + 调用点 1–3 行切换） | 所有新页面/大组件写在独立新 `.kt` 文件，只用 1–3 行补丁切换入口 | `OpenAskWelcomeScreen.kt`（替代 `WelcomeScreen.kt` 入口）· `OpenAskEmptyState.kt`（替代 `ChatEmptyState.kt` 星云空状态）· `OpenAskReadinessCard.kt`（设置首页就绪总览卡）· `OpenAskEvolutionEngine.kt` & `OpenAskEvolutionScreen.kt`（自进化中枢 4 路闭环调优与 Pro 诊断）· `SherpaOnnxTtsEngines.kt` & `OnDeviceTtsAdapter.kt`（可下载离线 TTS）· `OpenAskSensitiveDataGate.kt`（默认隐私门禁）· `ui/components/{Surfaces,Controls,Logo}.kt`（顶栏 `openask.` 字标与卡片质感）· 在 `ChatDrawer.kt` + `Navigation.kt` 挂 1 行独立入口的专属页面 |
| **Tier 3 高冲突禁区** | 高（上游高频重构，禁止改骨架） | **只靠 Tier 1 主题换肤，不改原文件结构** | `ChatComposer.kt`、`ChatCards.kt`、`RunTimelineScreen.kt`、模型/通话/无障碍状态机、`core/` 代理执行循环 |

---

## 三、标准化操作流程（SOP）

> 所有项目前后端协作都围绕本节 4 套固定 SOP 执行，不另起临时流程文档。

### 3.1 每日开工 / 换号接力 SOP
1. 按顺序读取：[AGENTS.md](AGENTS.md) → [AI_DEV_HANDOFF.md](AI_DEV_HANDOFF.md) → 本文件 → [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md) 最新一条，并检查 `git branch --show-current`、当前版本号与 `git log --oneline -n 3`。
2. **新版本前基线上云门禁（D21）**：只要本轮准备开启新迭代版本（递增 `oa.N+1`），动工改代码前必须先核查上一个稳定版本 `v<上一版本>` 是否已 `commit` + `tag` 并 `push` 上传至自有 GitHub 仓库 `origin`（当前远端 `tongwei0715/OpenAsk`，Milestone 2 迁至 `tongwei0715/openask`）；若尚未上传，须先请主人确认把上一稳定版推上云锁死回退点，再开始新版本施工（多文件高风险试错优先另开分支或 `new-child` 子工作树）。
3. 用通俗白话汇报：**当前进度/所在分支/版本号**、**上一版本 GitHub 留底状态**、**本次拟改文件清单与“绝不改 `core/` 核心业务逻辑”承诺**、以及是否拆出独立子任务，等主人确认后再动手改文件。

### 3.2 本地打包与全套校验 SOP

> **前置环境**：JDK 17 + Android SDK（仓库根 `/Users/stark-tw/orca/mika` 执行）。
> **JVM 防崩铁律**：禁止在单条 `./gradlew` 命令中同时混跑 `:core:test` 与 `:app:testDebugUnitTest`（会触发 Gradle Daemon 堆内存崩溃），必须拆开按序执行。

**一键打测试包命令**：
- 标准 Debug 包（输出：`app/build/outputs/apk/debug/app-debug.apk`）：`./gradlew :app:assembleDebug`（USB 装机：`./gradlew :app:installDebug`）
- 并排对比测试包（包名后缀 `.dev`）：`./gradlew :app:assembleDebug -PdevInstall`
- 流畅度优化包（输出 `app/build/outputs/apk/perf/`）：`./gradlew :app:assemblePerf`

**标准全量验证顺序（每步显式报错，严禁 `|| true`）**：
1. 品牌与防覆盖门禁：
   - `python3 tools/brand/build_icons.py --self-test`
   - `python3 tools/brand/apply_brand.py --verify`（必须 zero diff，含 `brand/overlays/` 逐字节校验）
   - `python3 tools/brand/manage_patches.py --verify`（必须 0 unaccounted diffs，严禁 `core/src/main/` 越界）
   - `python3 tools/brand/check_residue.py`（必须 0 unallowlisted hits）
   - `python3 tools/i18n/translations.py check`
2. 分端测试与 Lint：
   - `./tools/check.sh core`（`:core:repoTest` + `:core:test`）
   - `./tools/check.sh cli`（`:core:cliTest` + `tools/*` & `plugins` Python 单测）
   - `./tools/check.sh app`（`:app:testDebugUnitTest` + `:app:assembleDebug` + `:app:compileDebugAndroidTestKotlin` + `:app:lintDebug`）
3. 产物与仓库卫生核查：
   - `aapt2 dump badging app/build/outputs/apk/debug/app-debug.apk`（核实 `applicationId = ai.openask.app`、`versionCode`、`versionName`、`application-label:'OpenAsk'`）
   - `git diff --cached --name-only`（确认无 `*.jks`/`*.keystore`/`.env`）与 `git diff --stat -- core/src/main/kotlin/`（仅允许 `apply_brand.py` 注册的展示常量/前缀变更）
4. 若有意调整提示词导致核心快照变化：依次重生成 `-PupdateSnapshots`（`PromptSurface*`/`PromptLayoutTest`/`LoopScenarioTest`）与 `UPDATE_GOLDEN=1`（`SystemPromptAssemblyTest`），并用差异审核确认 `loop-snapshots/` **仅文案/字节/Hash 变化，无工具调用或行为漂移**。
5. **独立纯只读代码审查与修复清零硬门禁（D23，`/互审`）**：每次制作新版本跑通上述 1–4 自动化校验后，**上传推送前必须执行 100% 纯只读独立代码审查**（优先通过 `gemini-app-run` + 临时目录 `/Users/stark-tw/orca/.gemini-review-tmp/mika` 直读原仓审查、审完即 `rm -rf` 清理，遇锁屏 `exit 11/16/17` 自动降级独立只读 `research` 子代理）；主力逐条核实 `P0/P1/P2` 发现，若需修代码先列 1-2-3 清单经确认后修复，并重跑 1–4 校验与复审直至真实隐患 100% 清零。

### 3.3 每日完工与真机验收门禁 SOP
1. **自动检查、独立代码审查清零与打包**：按 §3.2 跑通全部适用的门禁、单测、密钥/核心源码边界核查及 **第 5 步独立纯只读代码审查（D23）并修复复验清零**后打包，给出 APK 明确路径与代码审查清零结论。
2. **小白真机验收门禁**：附上 6 项真机冒烟清单（① 桌面白底钴蓝「双声共鸣波」图标与多开共存；② 瓷白/夜墨启动页与 `Blue` 主题；③ 首页/空状态/引导页无 Mika 或原个人引流；④ 关于页显示 `openask.ai`、隐藏微信群与 X、默认关闭自动更新；⑤ 状态栏 24dp 通知小图标清晰反白不糊成一团；⑥ 配置模型后对话自称 OpenAsk 且链路正常）。**在独立代码审查问题修复清零且主人明确回复「真机确认通过」前，严禁执行 `git commit` / `git push`**。
3. **确认通过后回写收尾与上云留底**：按需递增版本号 → 在 [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md) **顶部追加** 5 栏记录（① 本轮做了哪些 ② 踩坑与流程沉淀 ③ 新发现问题 ④ 下一步路径 ⑤ 真机结果与版本号；超 10 条将早期归档至 `docs/openask/archive/DEVELOPMENT_LOG_ARCHIVE.md`）→ **覆盖更新** [AI_DEV_HANDOFF.md](AI_DEV_HANDOFF.md) → 若本轮有通用新规律直接提炼合并回本文件（不新增零散 md）→ 确认 D23 代码审查已清零后执行 `git commit` + `git tag v<版本>`，并经主人许可立即 `git push origin <分支> --tags` 上传 GitHub 留底（确保后续试错可随时从仓库拉回）。
4. **结尾格式**：固定输出 **「✅ 已完成」** 与 **「🚦 状态判断」**，明确告知是否可安全切号/关窗。

### 3.4 上游升级同步 SOP（[tools/brand/sync_upstream.sh](tools/brand/sync_upstream.sh) + [tools/release/auto_sync_upstream.py](tools/release/auto_sync_upstream.py)）
- **常规上游正式 Release 自动同步流水线（D22 + D23）**：本机 Orca Automation 每 6 小时执行零 Token `--precheck`（`auto_sync_upstream.py precheck` 仅用 `gh api` 比对上游最新正式 Release 与本地 `brand/openask.yaml` 基线）；发现新版本且非 draft/prerelease 时自动唤醒执行：
  1. `auto_sync_upstream.py sync`：校验客户端与 `openask-site` 工作区干净及上一版已上云（D21）→ 只读 `git fetch upstream --tags` → 调用 `tools/brand/sync_upstream.sh <tag>` 从干净 tag 切出 `openask/sync-<tag>` 并重放 Layer 1/Layer 2 → 递增 `brand/openask.yaml` 至 `<X.Y.Z>-oa.1`（`version_code + 1`）并恢复 `tools/release/release.py` 锚点后重跑 `apply_brand.py`；
  2. 依次独立执行全部门禁（严禁 `|| true` 或混跑测试）：`apply_brand.py --verify` → `manage_patches.py --verify --base <tag>` → `check_residue.py` → `translations.py check` → `:core:repoTest` → `./tools/check.sh core` → `cli` → `app` → `./gradlew :app:assembleRelease` → `release.py verify <version>`；
  3. **发布前独立纯只读代码审查（D23）**：调 `gemini-app-run`（临时 `--dir /Users/stark-tw/orca/.gemini-review-tmp/mika`，审完即删；锁屏降级独立只读审查）对本次新版本二开变更与红线合规做 100% 纯只读审计；若检出二开层可自动修复瑕疵则在允许边界内修复并重跑第 2 步门禁与复审清零；
  4. **熔断与自动发布（`auto_sync_upstream.py publish`）**：任一门禁失败、D23 代码审查仍有未消解 `P0/P1` 隐患或上游触碰许可证/核心业务逻辑红线，即刻熔断停止推送并向主人告警；全套门禁 + 代码审查清零 100% 绿灯时才自动生成双语更新说明、提交打标推送 `origin`、发布 GitHub Release（含 `arm64` + 通用双正式包）、调用 [sync_site.py](tools/release/sync_site.py) 同步 `openask-site`、部署 Cloudflare Pages 并刷新缓存及校验三条直链 `200 OK`。
- **手工同步补充步骤**（锚点漂移或自研二开冲突时）：`git apply --reject brand/patches/<name>.patch` 修复后重导出 `manage_patches.py export --base <tag>`；如有意调整提示词快照需逐个审核 `loop-snapshots/` / `prompt-surface/` / `prompts/golden/` 差异。

---

## 四、剩余路线图（Milestone 2 → Milestone 3）

### Milestone 2：合规安全补丁、一键同步脚本与正式发布闭环
1. **Phase 3 装配层薄安全补丁**（依据 [openask-safety-compliance-report.md](docs/openask/research/openask-safety-compliance-report.md)，已于 `0.1.61-oa.4` 落地至 `brand/overlays/` + `brand/patches/`，**不重写 `core/`**，不接遥测 SDK）：
   - **P0-1（已落地）**：`MikaApp.kt` 移除助手连上后的自动批量 `grantAll()`，仅在实际调用具体工具时由 `AndroidPhoneData` 按需单项申请，并在设置页提供敏感数据开关与撤权入口。
   - **P0-2（已收口，D20 默认关闭）**：上游 `v0.1.69` 重新引入 `ApprovalStore` 自主模式（上游默认 `true`）；OpenAsk 在 Layer-2 `app/` 补丁层将其默认值覆盖锁死为 `false`（付款、打电话、卸载或清空 App 默认必走 `ConfirmationGate()` 询问确认，仅用户在「设置 › 手机操作」显式开启后放行）。
   - **P0-4（已落地）**：新增 `OpenAskSensitiveDataGate`（默认关闭短信/验证码与剪贴板读取，在 `shell.ensure` 前拦截避免误授短信权限），并在「设置 › 手机操作」提供显式开关；网页只读脚本仍维持非安全隔离定位。
   - **P1-5 / P1-6 / P1-8（已闭环/评估）**：`CallPolicy.summaryEnabled` 与 `CallSettings` 持久化默认值均改为 `false`；`relay` 与远程解锁维持默认关闭；`reviewFinalAnswer` 评估后暂维持 `false`（待独立核查 UI 与成本策略明确后再引入用户开关）。
2. **Phase 4 发布工程化**：
   - `tools/brand/sync_upstream.sh <tag>`（已落地并完成 `v0.1.59` → `v0.1.61` → `v0.1.67` → `v0.1.68` → `v0.1.71` → `v0.1.72` 实战验证）。
   - 已在本机 `~/.openask-signing/openask-release.p12` 生成自有正式发布密钥（口令存 `~/.gradle/gradle.properties`，证书 SHA-256 `11179c2388da43651208d883d56d51e0aa6ea47cda4ea54da03e7ec5823ee1f3` 已回填 `brand/openask.yaml` / `tools/release/release.py`）；后续需在 `release.py verify` 中把 `openask-<版本>-gpl-sources.tar.gz` 核验补全为强门禁。
   - 公开仓库 `tongwei0715/OpenAsk` 已启用，正式 Release 最新版为 `v0.1.72-oa.1`（`arm64` + 通用版，基于上游 `v0.1.72`）。

### Milestone 3：官网分发与深度品牌 UI 升级
1. **Phase 5 官网上线（已上线主干）**：`openask.ai`（含 `www.openask.ai`）已上线 W33 产品站、三通道正式签名 APK 直链下载（EdgeOne / GH-Proxy / GitHub）、`tools/release/sync_site.py` 双 JSON 自动同步与《隐私与安全说明》（明确独立包名 `ai.openask.app` 与签名升级规则）。
2. **UI 差异化升级**：按 §2.2 Tier 1（瓷白×深海钴全套视觉语言、`empty_ideas.json` 场景化、自有网关与 MCP 预置）→ Tier 2（独立 `OpenAskBrandMark`、`OpenAskWelcomeScreen` + `OpenAskEmptyState`）分批推进。
