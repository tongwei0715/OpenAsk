# DEVELOPMENT_LOG_ARCHIVE.md — OpenAsk 历史开发日志归档

> 当 [DEVELOPMENT_LOG.md](../../DEVELOPMENT_LOG.md) 记录超过 10 条时，早期记录按时间顺次归档至此文件。

---

## 【2026-12-15】Gemini 只读审查 3 P1 + 5 P2 全量闭环，升级至 `0.1.61-oa.2`

- **版本号**：`versionName = "0.1.61-oa.2"`（`versionCode = 67`，`applicationId = "ai.openask.app"`，`namespace = "com.wangzan101.mika"`）
- **所属阶段**：第一批深度二开精修收尾（对 `0.1.61-oa.1` 的本机 Gemini App 只读代码审查 3 P1 / 5 P2 全部落地）

### ① 本轮做了哪些
1. **P1-1 双声共鸣波每帧全树重组消除**：[OpenAskBrandMark.kt](../../../brand/overlays/app/src/main/java/com/wangzan101/mika/ui/components/OpenAskBrandMark.kt) 将 `OpenAskDialogueWavesLogo` 的 `animateFloat(...).value` 从 Composable 函数体读取改为持有 `State<Float>?`，延后到 `Canvas` 绘制阶段读取，彻底消除首页/欢迎页停留时每帧外层 `Box`+`shadow`+`clip`+`border` 重组（性能/耗电优化）。
2. **P1-2 首页顶栏无障碍/窄屏/「稍后再说」空态**：[ChatScreen.kt](../../../app/src/main/java/com/wangzan101/mika/chat/ui/ChatScreen.kt) 补齐右侧静默热区 `contentDescription`、优化布局避免 360dp 窄屏挤压长模型名、无模型态在顶栏中部展示轻量可点「配置模型」胶囊（复用 13 语种 `R.string.model_setup_title`）并保留 `chat-usage-title` 用量测试锚点。
3. **P1-3 设备 UI 测试去硬编码**：[apply_brand.py](../../../tools/brand/apply_brand.py) 补齐 4 个 `androidTest` 替换规则（`SettingsScreenTest` / `AboutScreenTest` / `BackupRestoredDialogTest` / `A11yOnDisplayTest`），消除真机 `connectedDebugAndroidTest` 的文案/包名硬编码失败。
4. **P2 五连收口**：[ChatDrawer.kt](../../../app/src/main/java/com/wangzan101/mika/chat/ui/ChatDrawer.kt) 移除已废 `HazeState`/`.hazeSource`；[OpenAskEmptyState.kt](../../../brand/overlays/app/src/main/java/com/wangzan101/mika/chat/ui/OpenAskEmptyState.kt) 精简 `sanitizeSuggestionIcon`；[OpenAskGeminiUiTest.kt](../../../brand/overlays/app/src/test/java/com/wangzan101/mika/chat/ui/OpenAskGeminiUiTest.kt) 补单测钉住侧栏归档/搜索态隐藏「新对话」胶囊；[manage_patches.py](../../../tools/brand/manage_patches.py) 新文件扫描范围扩至 `app/`+`core/`（排除 `build/`）；[sync_upstream.sh](../../../tools/brand/sync_upstream.sh) 增加 `import yaml, PIL` 依赖预检。
5. **重导补丁 + 全量校验 + 打包**：`apply_brand.py` 同步 overlay 与设备测试（8 文件）→ `manage_patches.py export --base v0.1.61` 重导 28 UI + 43 测试快照 → 7 项品牌/保险箱门禁全绿 → `./tools/check.sh core`/`cli`/`app` 串行通过 → `aapt2` 验证 `ai.openask.app`/`v67`/`0.1.61-oa.2`/`OpenAsk`，产出 [OpenAsk-v0.1.61-oa.2-debug.apk](../../../app/build/outputs/apk/debug/OpenAsk-v0.1.61-oa.2-debug.apk)（`174,290,868` 字节）。

### ② 哪些没做好 / 踩坑经验总结
1. 会话切号/`/compact` 后沙箱降级为 `workspace-write`（只许写工作区），Gradle 构建需写 `~/.gradle` 被 `Operation not permitted` 拦下；需以 `danger-full-access` 一次性授权才能跑 `check.sh cli/app`。后续换号接力若见 wrapper `*.lck (Operation not permitted)`，即沙箱权限不足，直接申请全量访问而非改 Gradle 配置。

### ③ 新发现了哪些问题
1. 尚未在物理真机安装 `OpenAsk-v0.1.61-oa.2-debug.apk` 目视验收（本轮为静态代码审查闭环，`connectedDebugAndroidTest` 亦未连真机运行）。

### ④ 下一步的具体解决路径
1. 主人真机安装 `app/build/outputs/apk/debug/OpenAsk-v0.1.61-oa.2-debug.apk` 完成 6 项冒烟清单并回复「真机确认通过」。
2. 真机确认通过后：将 `openask/sync-v0.1.61` 本地提交并合回 `main` 存档（`git push` 须再获许可）。
3. 推进第二批深度二开（默认服务商/自有网关预置、场景化建议与 MCP 预置、Phase 3 安全合规薄补丁、正式签名与 `tongwei0715/openask` 独立仓）。

### ⑤ 真机验收结果与版本号
- **真机验收**：🟡 待主人真机冒烟确认（本机 7 项品牌/保险箱门禁、`core`/`cli`/`app` 全量单测、Lint 与 `aapt2` 已全部通过；工作区无密钥文件，`core/src/main/kotlin/` 维持 51 份审计展示字面量 `92+/92-`；**未执行 `git push`**）。
- **当前版本号**：`0.1.61-oa.2`（`versionCode = 67`，基于上游 `v0.1.61`，位于分支 `openask/sync-v0.1.61` 未提交工作区）。

---

## 【2026-12-15】上游干净重放升级至 `v0.1.61`（52 提交全量合入 + 二开成果零丢失）

- **版本号**：`versionName = "0.1.61-oa.1"`（`versionCode = 66`，`applicationId = "ai.openask.app"`，`namespace = "com.wangzan101.mika"`）
- **所属阶段**：上游干净 tag 重放升级（`v0.1.59` → `v0.1.61`，分支 `openask/sync-v0.1.61`；`main` 保留 `e49897cae` `0.1.59-oa.5` 本地留底）

### ① 本轮做了哪些
1. **本地留底 + 干净 tag 重放（禁用 `git merge upstream/*`）**：
   - 将已验证的 `0.1.59-oa.5` 在 `main` 本地留底提交（`e49897cae`，未 push），随后通过 [sync_upstream.sh](../../../tools/brand/sync_upstream.sh) 从上游正式 tag `v0.1.61` 切出干净同步分支 `openask/sync-v0.1.61` 并完整恢复 OpenAsk 三层保险箱；
   - 顺手修正 [sync_upstream.sh](../../../tools/brand/sync_upstream.sh) 步骤顺序：先跑 `apply_brand.py` 生成图标再跑 `build_icons.py --self-test`。
2. **Layer-1 品牌脚本与配置适配 `v0.1.61`**：
   - [brand/openask.yaml](../../../brand/openask.yaml) 升级为 `version_name: "0.1.61-oa.1"`、`version_code: 66`（高于 `0.1.59-oa.5` 的 65，保证真机无损覆盖安装）；
   - [tools/brand/apply_brand.py](../../../tools/brand/apply_brand.py) 清理 5 处上游已删除/改写锚点（`TriggerRuntime.kt`、`HelperHub.kt`、`PauseFlag.kt`、`LocalMiniAppPort.kt`、`MemoryViewModelTest.kt`/`AppKnowledgeWiringTest.kt`、`SedimentationWiringTest.kt`），并补齐 `v0.1.61` 唯一 1 处新增品牌链接锚点（`McpScreen.kt` `DOCS_BASE`）；
   - 7 份独立品牌组件（[brand/overlays/](../../../brand/overlays/)）**零冲突**全量同步。
3. **Layer-2 UI 补丁零丢失合并与重新导出**：
   - 28 份 UI 补丁文件中 22 份零冲突直接应用，仅 6 份局部上下文漂移文件（`ChatDrawer.kt`、`ChatScreen.kt`、`DrawerGlass.kt`、`DrawerBars.kt`、`LanguageScreen.kt`、`SettingsScreen.kt`、`Icons.kt`）完成精确合并，100% 保留双声共鸣波对话动效、去标极简顶栏、全 App 零四芒星、M3 四屏改版与上游 `v0.1.60–v0.1.61` 全部新能力（统一服务商目录、首次上手「稍后再说」、一屏一件事手机操作引导、不限字数流式朗读）；
   - 通过 `./gradlew :core:test -PupdateSnapshots` 刷新核心提示词与金样快照，重新导出 [01-openask-gemini-ui.patch](../../../brand/patches/01-openask-gemini-ui.patch)（28 份 `app/` 文件）与 [02-core-test-goldens.patch](../../../brand/patches/02-core-test-goldens.patch)（43 份核心测试快照）。
4. **全量门禁、分端单测与真机包验证**：
   - 6 项门禁全绿：`build_icons --self-test`/`--verify`、`apply_brand --verify`（zero diff）、`manage_patches --verify --base v0.1.61`（0 unaccounted diffs）、`check_residue`（0 命中）、`translations.py check`（5,045 条 / 13 语种）；
   - 依次跑通 `./tools/check.sh core`、`./tools/check.sh cli`、`./tools/check.sh app`；输出 [OpenAsk-v0.1.61-oa.1-debug.apk](../../../app/build/outputs/apk/debug/OpenAsk-v0.1.61-oa.1-debug.apk)（`174,288,812` 字节），`aapt2` 验证 `ai.openask.app` / `v66` / `0.1.61-oa.1`；`core/src/main/kotlin/` 保持严格 51 份审计展示字面量（`92+/92-`）。

### ② 哪些没做好 / 踩坑经验总结
1. 首次实战验证 `sync_upstream.sh` 发现 `build_icons --self-test` 不能排在 `apply_brand.py` 之前（干净上游 tag 尚未生成 `mika_launcher_monochrome.xml`），现已在脚本中调顺，后续升级一步到位。
2. 上游 `v0.1.60` 在 `ChatDrawer` 中移除了 `aboutDot` 参数并将 `NewChatButton` 移到右上角；合并时需核对参数与 `DrawerBars.kt` 未使用函数，避免编译报错。

### ③ 新发现了哪些问题
1. 尚未在物理真机安装 `OpenAsk-v0.1.61-oa.1-debug.apk` 目视验收（包含双声共鸣波动画、极简顶栏与上游 `v0.1.61` 新统一服务商目录/手机引导）；按门禁规则暂未合并回 `main`、未 `git push`。
2. 物理真机 `connectedDebugAndroidTest` 尚未连接设备运行（本机已完成 `compileDebugAndroidTestKotlin` 与全部 JVM 单元测试）。

### ④ 下一步的具体解决路径
1. 主人真机安装 `app/build/outputs/apk/debug/OpenAsk-v0.1.61-oa.1-debug.apk` 完成验收并回复「真机确认通过」。
2. 真机确认通过后：将 `openask/sync-v0.1.61` 本地提交并合回 `main`（`git push` 须再获许可）。
3. 进入第二批深度二开（默认服务商/自有网关预置、场景化建议与原生 MCP 目录、Phase 3 安全合规薄补丁与正式发布签名）。

### ⑤ 真机验收结果与版本号
- **真机验收**：🟡 待主人真机冒烟确认（本机 6 项品牌/保险库门禁、`core`/`cli`/`app` 全量单测、Lint 与 `aapt2` 已全部通过；工作区无密钥文件；**未执行 `git push`**）。
- **当前版本号**：`0.1.61-oa.1`（`versionCode = 66`，基于上游 `v0.1.61`，当前位于分支 `openask/sync-v0.1.61` 未提交工作区）。

---

## 【2026-12-15】双声共鸣波交替对话动效 + 极简去标顶栏 + 全量去四芒星与代码审查 P0/P1/P2 全修复

- **版本号**：`versionName = "0.1.59-oa.5"`（`versionCode = 65`，`applicationId = "ai.openask.app"`，`namespace = "com.wangzan101.mika"`）
- **所属阶段**：第一批深度二开精修（主人 UI 拍板落实 + Gemini App 全量审查 3 P0 / 7 P1 / P2 全部闭环）

### ① 本轮做了哪些
1. **双声共鸣波交替对话动效（替换原外圈呼吸光晕）**：
   - 在 [OpenAskBrandMark.kt](../../../brand/overlays/app/src/main/java/com/wangzan101/mika/ui/components/OpenAskBrandMark.kt) 新增 `dialogueWavePulse` 与 `OpenAskDialogueWavesLogo`：采用 OpenAsk v2 规范 4 弧几何（左下两弧提问波 → 右上两弧回应波交替漾出，含平滑 `sin²(πu)` 透明度/微幅半径扩张/线宽起落；开启减弱动效时回退为标准静态双声波标志）；
   - [OpenAskEmptyState.kt](../../../brand/overlays/app/src/main/java/com/wangzan101/mika/chat/ui/OpenAskEmptyState.kt) 与 [OpenAskWelcomeScreen.kt](../../../brand/overlays/app/src/main/java/com/wangzan101/mika/setup/ui/OpenAskWelcomeScreen.kt) 统一切换为 `OpenAskDialogueWavesLogo`。
2. **极简首页顶栏 + 全量根除四芒星**：
   - [ChatScreen.kt](../../../app/src/main/java/com/wangzan101/mika/chat/ui/ChatScreen.kt) 移除顶栏 Logo 与 `OpenAsk` 字标，仅保留菜单、充足宽度的模型切换胶囊（下拉箭头向下旋转 `90°`，360dp 窄屏不再挤压长模型名）与右侧操作按钮，并保留安静的无视觉干扰 `chat-usage-title` 点击区兼容 `ChatScreenDeviceTest`；
   - [Icons.kt](../../../app/src/main/java/com/wangzan101/mika/ui/theme/Icons.kt) 在根源处将 `MikaIcons.Spark` 4 芒星矢量替换为 OpenAsk 双声共鸣波 4 弧路径（一次消除全 App 20 处四芒星），并在 [check_residue.py](../../../tools/brand/check_residue.py) 新增旧四芒星路径硬门禁。
3. **审查 P0/P1/P2 全量闭环**：
   - **防覆盖保险库加固**：[manage_patches.py](../../../tools/brand/manage_patches.py) 升级为 `app/src` + `core/src` 全非忽略文件集合比对（彻底消除提交后新增文件盲区）并在缺 tag 时 fail loud；[build_icons.py](../../../tools/brand/build_icons.py) 新增纯只读 `--verify` 模式供 [apply_brand.py](../../../tools/brand/apply_brand.py) 调用；[sync_upstream.sh](../../../tools/brand/sync_upstream.sh) 修复 detached HEAD、必选保险库目录强校验、显式 `git apply --check` 及 Step 4 `apply_brand --verify` + `manage_patches --verify` 门禁；
   - **UI 细节与可访问性修复**：[VoiceHold.kt](../../../app/src/main/java/com/wangzan101/mika/voice/ui/VoiceHold.kt) 按住说话遮罩改用 `MikaShapes.Composer` 消除四角外溢；[ChatTurn.kt](../../../app/src/main/java/com/wangzan101/mika/chat/ui/ChatTurn.kt) 去除 `WorkBlock` 重复裁剪并将 `StepDot` 遮罩底色对齐 `OpenAskBrand.tonalCardBg`；[ChatDrawer.kt](../../../app/src/main/java/com/wangzan101/mika/chat/ui/ChatDrawer.kt) / [DrawerGlass.kt](../../../app/src/main/java/com/wangzan101/mika/chat/ui/DrawerGlass.kt) / [DrawerBars.kt](../../../app/src/main/java/com/wangzan101/mika/chat/ui/DrawerBars.kt) / [ChatComposer.kt](../../../app/src/main/java/com/wangzan101/mika/chat/ui/ChatComposer.kt) 修复空抽屉底留白、搜索栏底色对齐、移除死动画与冗余占位变量；[OpenAskEmptyState.kt](../../../brand/overlays/app/src/main/java/com/wangzan101/mika/chat/ui/OpenAskEmptyState.kt) 补齐小屏/大字号 `verticalScroll`、首帧建议卡防异步跳变与页码 `TextDirection.Ltr`；[OpenAskReadinessCard.kt](../../../brand/overlays/app/src/main/java/com/wangzan101/mika/settings/ui/OpenAskReadinessCard.kt) 升级双行色阶小卡（配合 `clearAndSetSemantics` 避免碰撞 `SettingsScreenTest`）与版本号 `TextDirection.Ltr`；[OpenAskGeminiUiTest.kt](../../../brand/overlays/app/src/test/java/com/wangzan101/mika/chat/ui/OpenAskGeminiUiTest.kt) 补齐双声共鸣波交替相位与建议卡稳态合并单测。
4. **全量校验与真机包输出**：
   - `build_icons --self-test` / `--verify`、`apply_brand --verify`（zero diff）、`manage_patches --verify`（0 unaccounted diffs，`base=v0.1.59`，`patches=2`，覆盖 28 个 `app/` 文件 + 43 个测试黄金快照）、`check_residue`（0 hits）、`translations.py check`（5,616 / 13 语种）全部通过；
   - 依次跑通 `./tools/check.sh core`、`./tools/check.sh cli`、`./tools/check.sh app`；输出 `app/build/outputs/apk/debug/OpenAsk-v0.1.59-oa.5-debug.apk`（`176,891,187` 字节），`aapt2` 验证 `ai.openask.app` / `v65` / `0.1.59-oa.5`；`core/src/main/kotlin/` 维持 52 份审计字面量零新增。

### ② 哪些没做好 / 踩坑经验总结
1. 在 `Icons.kt` 根源处替换 `MikaIcons.Spark` 路径，比逐个修改 20 个业务界面侵入面小得多，后续同步上游也能自动继承无四芒星约束。
2. 顶栏移除 Logo 与字标后，必须核对 `app/src/androidTest/` 中的 `ChatScreenDeviceTest`（依赖 `chat-usage-title` 节点点击打开本对话 Token 用量面板），通过紧邻模型胶囊的静默点击区可同时满足极简视觉与测试兼容。

### ③ 新发现了哪些问题
1. 尚未在物理真机安装 `OpenAsk-v0.1.59-oa.5-debug.apk` 目视验收双声共鸣波交替对话动效与极简顶栏；按门禁规则暂未执行 `git commit` 与 `git push`。
2. 物理真机 `connectedDebugAndroidTest` 尚未连接设备运行（本机已完成 `compileDebugAndroidTestKotlin` 与全部 JVM 单元测试）。

### ④ 下一步的具体解决路径
1. 主人真机安装 `app/build/outputs/apk/debug/OpenAsk-v0.1.59-oa.5-debug.apk` 完成冒烟验收并回复「真机确认通过」。
2. 真机确认通过后：就地 `git commit` 存档第一批成果（`git push` 须再获许可）。
3. 推进第二批深度二开（默认服务商/自有网关预置、场景化建议与原生 MCP 目录、Phase 3 安全合规薄补丁与正式发布签名）。

### ⑤ 真机验收结果与版本号
- **真机验收**：🟡 待主人真机冒烟确认（本机全套门禁、防覆盖校验、`core`/`cli`/`app` 单测、Lint 与 `aapt2` 已全部通过；工作区无密钥文件；**未执行 `git commit` 与 `git push`**）。
- **当前版本号**：`0.1.59-oa.5`（`versionCode = 65`，基于 `v0.1.59` / `baseline` 未提交修改中）。

---

## 【2026-12-15】第一批深度二开落地：防覆盖三层保险箱 + Material 3 四屏 UI 改版（纯 OpenAsk Logo，零芒星）+ MiniApp 换肤

- **版本号**：`versionName = "0.1.59-oa.4"`（`versionCode = 64`，`applicationId = "ai.openask.app"`，`namespace = "com.wangzan101.mika"`）
- **所属阶段**：第一批深度二开（防覆盖工程底座 + 核心四屏/欢迎页 Compose 布局重构 + MiniApp 组件库换肤）

### ① 本轮做了哪些
1. **防覆盖三层保险箱落地（同步上游零丢失）**：
   - 建立 [brand/overlays/](../../brand/overlays/) 权威目录托管 7 份独立 OpenAsk 源码与测试文件（`OpenAskBrand.kt`、`OpenAskBrandMark.kt`、`OpenAskEmptyState.kt`、`OpenAskWelcomeScreen.kt`、`OpenAskReadinessCard.kt`、`OpenAskPaletteTest.kt`、`OpenAskGeminiUiTest.kt`），并扩展 [tools/brand/apply_brand.py](../../tools/brand/apply_brand.py) 自动同步与 `--verify` 逐字节强校验；
   - 新增 [tools/brand/manage_patches.py](../../tools/brand/manage_patches.py)（`export` / `--verify`），基于干净 `v0.1.59` 基线在隔离沙箱重放 Layer-1 后自动导出 [brand/patches/01-openask-gemini-ui.patch](../../brand/patches/01-openask-gemini-ui.patch)（26 份 `app/` 改动）与 [brand/patches/02-core-test-goldens.patch](../../brand/patches/02-core-test-goldens.patch)（43 份核心测试黄金快照），强门禁禁止 `core/src/main/` 任何 Layer-2 改动；
   - 新增干净 tag 重放脚本 [tools/brand/sync_upstream.sh](../../tools/brand/sync_upstream.sh)（全程 `set -euo pipefail`，禁用 `git merge upstream/*`）。
2. **核心四屏 + 欢迎页 Material 3 深度 UI 重构（全程仅用最新 OpenAsk Logo 与双声共鸣波图标，零芒星）**：
   - **主题令牌与 MiniApp 样式表**：更新 [Colors.kt](../../app/src/main/java/com/wangzan101/mika/ui/theme/Colors.kt)（新增 `OpenAskBrand` M3 色阶容器、选中胶囊与品牌渐变令牌）、[Tokens.kt](../../app/src/main/java/com/wangzan101/mika/ui/theme/Tokens.kt)（不对称 `20/6/20/20dp` 用户气泡与 `28dp` 输入底座圆角）及 [mika-ui.css](../../app/src/main/assets/miniapp-lib/1/mika-ui.css)（瓷白×深海钴浅/深色默认变量）；
   - **首页空态 + 扁平通栏顶栏**：新增 [OpenAskEmptyState.kt](../../app/src/main/java/com/wangzan101/mika/chat/ui/OpenAskEmptyState.kt)（经 [ChatEmptyState.kt](../../app/src/main/java/com/wangzan101/mika/chat/ui/ChatEmptyState.kt) 1 行入口接管），采用最新 OpenAsk Logo 呼吸徽章 + 钴蓝靛紫朱砂渐变问候语 + 2×2 `20dp` 色阶建议卡与翻页刷新；[ChatScreen.kt](../../app/src/main/java/com/wangzan101/mika/chat/ui/ChatScreen.kt) 去除三块悬浮玻璃胶囊，改为扁平通栏顶栏（`OpenAskBrandMark` + `openask.` + 内联当前模型切换胶囊 + 新对话/通话/更多）；
   - **对话流 + 常驻双行 28dp 输入底座**：[ChatTurn.kt](../../app/src/main/java/com/wangzan101/mika/chat/ui/ChatTurn.kt)、[DeskExchange.kt](../../app/src/main/java/com/wangzan101/mika/chat/ui/DeskExchange.kt)、[ChatCards.kt](../../app/src/main/java/com/wangzan101/mika/chat/ui/ChatCards.kt) 落地无框杂志式 AI 回复（顶部带 OpenAsk 双声共鸣波标志署名行 [OpenAskAnswerHeader](../../app/src/main/java/com/wangzan101/mika/ui/components/OpenAskBrand.kt)）、不对称用户气泡与色阶任务执行卡；[ChatComposer.kt](../../app/src/main/java/com/wangzan101/mika/chat/ui/ChatComposer.kt) 升级为常驻双行 `28dp` 色阶输入底座；
   - **侧滑导航抽屉**：[ChatDrawer.kt](../../app/src/main/java/com/wangzan101/mika/chat/ui/ChatDrawer.kt)、[DrawerStyles.kt](../../app/src/main/java/com/wangzan101/mika/chat/ui/DrawerStyles.kt)、[DrawerRows.kt](../../app/src/main/java/com/wangzan101/mika/chat/ui/DrawerRows.kt)、[DrawerBars.kt](../../app/src/main/java/com/wangzan101/mika/chat/ui/DrawerBars.kt)、[DrawerGlass.kt](../../app/src/main/java/com/wangzan101/mika/chat/ui/DrawerGlass.kt) 落地 M3 色阶抽屉底、顶部全宽胶囊「新对话」主按钮、全胶囊选中高亮（`#D3E3FD`/`#041E49` 浅色，`#1C3461`/`#D8E6FF` 深色）与底部贴边搜索胶囊；
   - **设置页总览卡 + 欢迎页**：新增 [OpenAskReadinessCard.kt](../../app/src/main/java/com/wangzan101/mika/settings/ui/OpenAskReadinessCard.kt)（挂在 [SettingsScreen.kt](../../app/src/main/java/com/wangzan101/mika/settings/ui/SettingsScreen.kt)，无问题时展示最新 Logo、版本号及模型/手机能力快捷胶囊，严格规避 `SettingsScreenTest` 文本碰撞）与 [OpenAskWelcomeScreen.kt](../../app/src/main/java/com/wangzan101/mika/setup/ui/OpenAskWelcomeScreen.kt)（经 [WelcomeScreen.kt](../../app/src/main/java/com/wangzan101/mika/setup/ui/WelcomeScreen.kt) 1 行接管）。
3. **全套门禁、分端单测与真机包验证**：
   - `build_icons --self-test`、`apply_brand --verify`（zero diff）、`manage_patches --verify`（0 unaccounted diffs，`base=v0.1.59`，`patches=2`）、`check_residue`（0 hits）、`translations.py check`（5,616 / 13 语种）全部通过；
   - 按校验铁律依次跑通 `./tools/check.sh core`、`./tools/check.sh cli`、`./tools/check.sh app`（含 `OpenAskPaletteTest`、`OpenAskGeminiUiTest`、`compileDebugAndroidTestKotlin`、`lintDebug`、`assembleDebug`）；
   - 输出 [OpenAsk-v0.1.59-oa.4-debug.apk](../../app/build/outputs/apk/debug/OpenAsk-v0.1.59-oa.4-debug.apk)（`176,881,747` 字节），`aapt2 dump badging` 验证 `ai.openask.app` / `v64` / `0.1.59-oa.4` / `OpenAsk`；`core/src/main/kotlin/` 维持 52 份审计字面量零新增改动，无任何密钥文件。

### ② 哪些没做好 / 踩坑经验总结
1. `SettingsScreenTest` 会用 `onNodeWithText("DeepSeek")` / `onNodeWithText("可用")` / `onNodeWithText("0.1.0")` 做单节点断言，顶部新卡片的标签应使用组合文案（如 `模型 · DeepSeek`、`v0.1.59-oa.4`）避免与下方列表行产生重复节点冲突。
2. `WindowInsets.imeAnimationTarget` 需要显式标注 `@OptIn(ExperimentalLayoutApi::class)`；`Prerequisites`/`SystemStatus` 位于 `com.wangzan101.mika.settings` 而非 `diagnostics`。
3. `manage_patches.py` 通过沙箱动态比对 Layer-1 产物（含 `build_icons.py` 生成的 `mika_launcher_monochrome.xml`）而非硬编码白名单，可避免新增图标产物时误报。

### ③ 新发现了哪些问题
1. 尚未在物理真机目视验收 `OpenAsk-v0.1.59-oa.4-debug.apk`（四屏 Material 3 改版与纯 OpenAsk Logo 效果）；按门禁规则暂未执行 `git commit` 与 `git push`。
2. 物理真机 `connectedDebugAndroidTest` 尚未连接设备运行（本机仅完成了 `compileDebugAndroidTestKotlin` 编译检查与全部 JVM 单元测试）。
3. 第二批深度二开（默认服务商预置/自有网关、原生 MCP 目录与场景化建议、Phase 3 安全合规薄补丁、正式发布签名与独立仓）待本批真机确认后按序推进。

### ④ 下一步的具体解决路径
1. 主人真机安装 `app/build/outputs/apk/debug/OpenAsk-v0.1.59-oa.4-debug.apk` 完成 6 项冒烟验收并回复「真机确认通过」。
2. 真机确认通过后：就地 `git commit` 存档第一批成果（`git push` 须再获许可）。
3. 进入第二批深度二开（自有模型网关预置 + 场景化建议库 + Phase 3 安全补丁）与正式发布签名。

### ⑤ 真机验收结果与版本号
- **真机验收**：🟡 待主人真机冒烟确认（本机全套门禁、防覆盖校验、`core`/`cli`/`app` 单测、Lint 与 `aapt2` 已全部通过；工作区无密钥文件；**未执行 `git commit` 与 `git push`**）。
- **当前版本号**：`0.1.59-oa.4`（`versionCode = 64`，基于 `v0.1.59` / `baseline` 未提交修改中）。

---

## 【2026-12-15】瓷白×深海钴 UI 升级、Stitch Gemini 视觉方案与 Logo Kit v2「双声共鸣波」全套接入

- **版本号**：`versionName = "0.1.59-oa.3"`（`versionCode = 63`，`applicationId = "ai.openask.app"`，`namespace = "com.wangzan101.mika"`）
- **所属阶段**：UI 视觉差异化升级（Tier 1/2 瓷白×深海钴色板 + Stitch Gemini M3 4 屏视觉稿）+ 终版品牌 Logo Kit v2 接入

### ① 本轮做了哪些
1. **瓷白×深海钴 UI 主题与 Tier 1/2 组件落地（`0.1.59-oa.2`）**：切至默认 `Blue` 高对比主题（浅 `#F3F6FB` / `#2454D8`、深 `#0B0E14` / `#4573F5`），更新 [Colors.kt](../../app/src/main/java/com/wangzan101/mika/ui/theme/Colors.kt)、`Theme.kt`、`Controls.kt`、`Rows.kt`、`Surfaces.kt`、`ChatComposer.kt`、`ChatScreen.kt`、`AppNebula.kt`、`ChatEmptyState.kt`、`ChatTurn.kt`、`ChatDrawer.kt`、`DrawerRows.kt`、`DrawerGlass.kt` 与 [OpenAskBrand.kt](../../app/src/main/java/com/wangzan101/mika/ui/components/OpenAskBrand.kt)，并补充 [OpenAskPaletteTest.kt](../../app/src/test/java/com/wangzan101/mika/ui/theme/OpenAskPaletteTest.kt)。
2. **Google Gemini Material 3 风格 4 屏高保真视觉方案（Stitch）**：在 [.gitignore](../../.gitignore) 新增 `.stitch/` 隔离设计产物，完成 4 屏移动稿（首页空态、对话中、侧边抽屉、设置主界面）并经视觉子代理复检汇总至 `.stitch/designs/preview.html`（未改动 Kotlin 布局，待主人审批后在 `0.1.59-oa.4` 落地）。
3. **终版 Logo Kit v2「双声共鸣波（Reciprocal Dialogue Waves）」接入（`0.1.59-oa.3`）**：更新 [brand/openask.yaml](../../brand/openask.yaml)（`cobalt: "#1B3FE4"`、`launcher_bg: "#FFFFFF"`、`0.1.59-oa.3` / `v63`），重写 [tools/brand/build_icons.py](../../tools/brand/build_icons.py)（4 弧圆头零渐变、108dp `0.78` 安全缩放 `< 33.0dp`、4 倍超采样 PNG），同步 [tools/brand/apply_brand.py](../../tools/brand/apply_brand.py) 与 [PROJECT_DEV_SPEC.md](../../PROJECT_DEV_SPEC.md)，清理旧 `mika_launcher_background.xml`，新增 `ic_openask_mark.xml` 与 Compose 组件 [OpenAskBrandMark.kt](../../app/src/main/java/com/wangzan101/mika/ui/components/OpenAskBrandMark.kt)（接入 `OpenAskBrandPill`、`ChatDrawer` `0.5dp` 描边与 `OpenAskPaletteTest`）；`core/src/main/kotlin/` 零新增改动。
4. **门禁校验、打包与协同回执**：跑通 `build_icons --self-test`、`apply_brand --verify`（zero diff）、`check_residue`（0 hits）、`translations.py check`（5,616 / 13 语种）、`:core:repoTest`（`RepoRulesTest` 12/12 + `DocsConsistencyTest` 5/5）、`./tools/check.sh cli`、`./tools/check.sh app`（`OpenAskPaletteTest` 4/4、`AccentPaletteTest` 4/4、`StringResourcesTest` 10/10、`assembleDebug`、`compileDebugAndroidTestKotlin`、`lintDebug`）与 `aapt2 dump badging`；导出 `app/build/outputs/apk/debug/OpenAsk-v0.1.59-oa.3-debug.apk`（`176,785,847` 字节）并回复 Orca 协同交接邮件（`msg_80fe0c96b37c`）。

### ② 哪些没做好 / 踩坑经验总结
1. `RepoRulesTest.adaptedFilesAreListedInNotices` 检查前 25 行注释的外部出处词（`adapted/ported/derived/copied from`、`Copyright`、`源自` 等），自研/重写脚本与 Compose 文件头部应保持中性说明。
2. `app/lint-baseline.xml` 与 `minSdk = 29` 约束下，仅保留 `mipmap-anydpi-v26/ic_launcher.xml` 并在代码内显式引用 `R.drawable.ic_openask_mark`（`OpenAskBrandMarkDrawableRes`），可避免 `:app:lintDebug` 报 `UnusedResources`。
3. Stitch MCP `download_assets` 存在不落盘问题，需改用逐屏 `download_file` 落盘，并通过只读视觉子代理核查字体连字（`spark`→`RK`）与选中态对比度。
4. 每次重新出包均递增 `brand/openask.yaml` 中的 `-oa.N` 与 `versionCode` 并同步复制 `OpenAsk-v<版本>-debug.apk`，便于真机多版本辨别。

### ③ 新发现了哪些问题
1. 尚未在物理真机安装目视验收 `OpenAsk-v0.1.59-oa.3-debug.apk`（白底钴蓝「双声共鸣波」图标、24dp 状态栏反白图标及瓷白×深海钴界面）；因此尚未执行 `git commit` / `git push`。
2. Stitch Gemini M3 4 屏预览稿（`.stitch/designs/preview.html`）已完成，待主人确认是否落地到 Compose。
3. Milestone 2（Phase 3 安全补丁 `brand/patches/`、`tools/brand/sync_upstream.sh`、正式发布签名密钥、独立非 fork 仓 `tongwei0715/openask`）尚未开始。

### ④ 下一步的具体解决路径
1. 主人真机安装 `app/build/outputs/apk/debug/OpenAsk-v0.1.59-oa.3-debug.apk` 完成 6 项冒烟检查并回复「真机确认通过」。
2. 真机通过后：执行 `git commit` 存档当前成果（`git push` 须另获许可）；若同时认可 `.stitch/designs/preview.html`，按 Gemini Material 3 视觉稿推进 `0.1.59-oa.4`。
3. 进入 Milestone 2（安全加固补丁、上游同步脚本、发布签名与 `openask.ai` 官网）。

### ⑤ 真机验收结果与版本号
- **真机验收**：🟡 待主人真机冒烟确认（本机全套自动门禁、单测、Lint 与 `aapt2` 已全部通过；工作区无 `*.jks`/`*.keystore`/`.env` 密钥文件；**未执行 `git commit` 与 `git push`**）。
- **当前版本号**：`0.1.59-oa.3`（`versionCode = 63`，基于 `v0.1.59` / `baseline` 未提交修改中）。

---

## 【2026-12-14】Milestone 1：零侵入换壳引擎、终版矢量图标（含镂空修复）、全量文案去 Mika 与三端检查验收

- **版本号**：`versionName = "0.1.59-oa.1"`（`versionCode = 61`，`applicationId = "ai.openask.app"`，`namespace = "com.wangzan101.mika"`）
- **所属阶段**：Phase 1（品牌配置与图形管线）+ Phase 2（应用层与全语言去 Mika、更新/语音通道切换、门禁与全量检查）

### ① 本轮做了哪些
1. **拍板配置与资产落盘**：在 [DECISIONS.md](../DECISIONS.md) 锁定 D12–D17；先使用初期 Muse 资产完成换壳基建后，再整体替换为终版图标套装 `/Users/stark-tw/Downloads/openask-logo-final.zip` 到 [brand/assets/](../../brand/assets/)；创建单一事实源 [brand/openask.yaml](../../brand/openask.yaml)（含 `launcher_bg: "#141414"`）与加载器 [tools/brand/brand_config.py](../../tools/brand/brand_config.py)。
2. **图标与主题自动化管线**：完成 [tools/brand/build_icons.py](../../tools/brand/build_icons.py)（含 `--self-test`），输出 `#141414` 桌面背景、气泡 `AI` + 暖宣纸内框 + 朱砂 `Ask` 前景、`themes.xml`、文档与桌面栅格资产及中和后的 `wechat_qr.jpg`；并针对原包 `ic_notification.xml` 内框与 `Ask` 同为纯白会糊成一片的问题，自动将 `Ask` 烘焙为根坐标并与内框合并为 `android:fillType="evenOdd"` 反白镂空，同时同步生成 Android 13+ `mika_launcher_monochrome.xml`。
3. **零侵入换壳脚本与残留扫描**：完成幂等脚本 [tools/brand/apply_brand.py](../../tools/brand/apply_brand.py) 与基于 Kotlin 词法器的 [tools/brand/check_residue.py](../../tools/brand/check_residue.py)：
   - 切换 Gradle `applicationId`/`versionName`/`versionCode`、移除 `app/signing/mika.lineage`、支持 `-oa.N` 发版校验；
   - 默认强调色改为 `Graphite`；改版 `AboutScreen`（新增 `Official website` `https://openask.ai`、关闭微信群二维码与 X 行、改页脚）与 `AutomaticUpdates` 默认 `enabled = false`；
   - 将更新探测、APK 下载、诊断链接、语音模型目录切换至 `tongwei0715/openask`；更新 `NOTICE`/`THIRD_PARTY_NOTICES.md`/`LicensesScreen`；
   - 替换全部 13 种 UI 语言 XML 展示文案（含波斯语/阿拉伯语音译及 `about_website`/`about_data_note`/`chat_example_follow*`）、公共导出目录（`*/OpenAsk`）、Prompts/Skills/Knowledge 文档、应用层及 52 个经审计的 `core/src/main/kotlin/` 纯展示常量与包名前缀（`NoticeFilter.SELF_PREFIX`、`PersonaPrompt.DEFAULT_NICKNAME`）；
   - 将所有配套改动（含 24 个 app 单测与 18+ 个 core 单测）同步注册进 `apply_brand.py`，确保 `--verify` 零差异可重放。
4. **快照更新与全量验证通过**：重生成并全量核对 `loop-snapshots/`（16 文件）、`prompt-surface/`（20 文件）与 `prompts/golden/`（7 文件）确认无非品牌行为漂移后，按序跑通全部验证套件（新 Logo 替换后已再次跑通 `build_icons --self-test`、`apply_brand --verify`、`check_residue` 与 `./tools/check.sh app`）：
   - `python3 tools/brand/build_icons.py --self-test` & `python3 tools/brand/apply_brand.py --verify`：通过（zero diff，exit 0）
   - `python3 tools/brand/check_residue.py`：0 unallowlisted hits（exit 0）
   - `./tools/check.sh core`：通过（`:core:repoTest` 66 tests / 0 fail；`:core:test` 5,366 tests / 0 fail / 4 skipped，新 Logo 仅改 `app/` 资源与文档媒体，未触及 `core/`）
   - `./tools/check.sh cli`：通过（含 `:core:cliContractTest`、`:core:cliTest`、`translations.py check` 5,616 条目/13 语言、`tools/*` 与 `plugins` Python 单测）
   - `./tools/check.sh app`：通过（`:app:testDebugUnitTest` 5,133 tests / 0 fail、`:app:assembleDebug`、`:app:compileDebugAndroidTestKotlin`、`:app:lintDebug`）
   - `aapt2 dump badging app/build/outputs/apk/debug/app-debug.apk`：确认 `package: name='ai.openask.app' versionCode='61' versionName='0.1.59-oa.1'`、`application-label:'OpenAsk'`（大小 `184,731,042` 字节）。
5. **协作文档收敛与 SOP 标准化**：淘汰 5 份过时/重复文档（`mika*.md`、`PLAN.md`、`openask-rebrand-audit-report.md`），合并消歧 `DECISIONS.md` D7/D15，并将每日开工、打包校验、完工门禁与上游升级沉淀进 [PROJECT_DEV_SPEC.md](../../PROJECT_DEV_SPEC.md) 四大 SOP（全仓文档由 10 份精简为 6 份，零重叠）。

### ② 哪些没做好 / 踩坑经验总结
1. **单色图标同色叠压问题**：新 Logo 源文件 `ic_notification.xml` 把 `Ask` 组和内侧圆角矩形都填成 `#FFFFFFFF`，在通知栏纯白模式下文字会完全融进底框；通过把 `<group>` 坐标变换直接烘焙进 `<path>` 并加上 `android:fillType="evenOdd"` 才在 24dp 通知栏与 Android 13+ `<monochrome>` 图层下形成清晰反白镂空。
2. **`replace_pairs` 前缀 URL 误跳过**：早期 `if new in updated: continue` 逻辑在文件同时包含 `https://github.com/...`（先替换）与无协议头 `github.com/...`（后替换）时会误判“已存在”而跳过第二条，导致 `VoicePackInstallerTest` 9 条失败；改为仅当 `old in new` 时用 `new in updated` 判重后根治。
3. **Kotlin 词法切分扫描**：`check_residue.py` 初版把注释和正则字面量扫成误报，改写字符级词法器（识别 `//`、嵌套 `/* */` 与多引号 raw string）后稳定清零。
4. **Gradle Daemon 同 JVM 内存踩坑**：同时运行 `:core:test` 与 `:app:testDebugUnitTest` 曾引发 `DaemonDisappearedException`，分开依次执行 `./tools/check.sh core`、`cli`、`app` 后稳定通过。

### ③ 新发现了哪些问题
1. 本地尚未连接物理手机真机，且 `./tools/check.sh relay`（如适用）与真机 `connectedDebugAndroidTest` / 真实界面冒烟尚未执行；当前仅限本地 Debug 签名包。
2. Phase 3 安全合规加固（P0/P1 patch 化）、`tools/brand/sync_upstream.sh` 升级脚本、外部 `~/.openask-signing/` 正式发布密钥、新建独立非 fork 仓 `tongwei0715/openask` 及 Phase 5 `openask.ai` 官网尚未实施。

### ④ 下一步的具体解决路径
1. 主人在真机安装测试 `app/build/outputs/apk/debug/app-debug.apk`，确认桌面图标、通知栏 24dp 图标、Graphite 主题、关于页与核心交互正常；认可后先就地 `git commit` 存档 Milestone 1（仍不 push，或按新仓策略切换）。
2. 新开会话进入 Milestone 2：按 [openask-safety-compliance-report.md](../research/openask-safety-compliance-report.md) 编写 `brand/patches/` 与 `tools/brand/sync_upstream.sh`，随后完成正式签名与 `openask.ai` 官网重构。

### ⑤ 真机验收结果与版本号
- **真机验收**：尚未连真机实测；Debug APK 构建（`app/build/outputs/apk/debug/app-debug.apk`）、`aapt2` 清单/标签检验、`check_residue`、`apply_brand --verify`、`core`/`cli`/`app` 全套校验与 Lint 均已在本机通过；**未执行 `git push`**，工作区无任何密钥文件。
- **当前版本号**：`0.1.59-oa.1`（`versionCode = 61`，基于 `v0.1.59` / `baseline` 未提交修改中）。

---

## 【2026-12-13】阶段 0 + 阶段 1：品牌四件套定稿与动态开发文档体系落盘

- **版本号**：基线未改（`versionName = "0.1.59"`，`versionCode = 60`）
- **所属阶段**：阶段 0（品牌与 UI 四件套定稿）& 阶段 1（建立三份动态迭代文档与入口打通）

### ① 本轮做了哪些
1. 完成仓库只读体检，摸清技术栈（Android Kotlin + Jetpack Compose，Gradle 8.7.3，核心逻辑在 `core/`、外壳在 `app/`）、双远程配置（`upstream` 只读、`origin` 待推）以及包名/版本号/图标/主题关键文件位置。
2. 通过 `/grill-me` 逐项敲定 OpenAsk 品牌四件套，并验收确认了主人用 Muse 制作的全套正式图标资产（`/Users/stark-tw/Downloads/Open Ask App 图标套装.zip`）：
   - 名称统一 **OpenAsk**（字标 `openask.`），包名 `applicationId = ai.openask.app`（保留 `namespace = com.wangzan101.mika`）。
   - 版本号规范确定为 `<上游版本>-oa.<迭代号>`（首版规划 `0.1.59-oa.1`，`versionCode` 从 `61` 起递增）。
   - 正式采用 Muse 套装：**开口 O 环（Open）+ 问号（Ask）+ 朱砂红点（提问瞬间）**；配色为 **墨黑 `#141414` · 暖宣纸 `#F7F3EA` · 朱砂红 `#FF4A1F`**；App 默认强调色同步切换为原版内置 **`Graphite`（墨黑石墨）**。
3. 落盘三份动态迭代文档（[PROJECT_DEV_SPEC.md](../../PROJECT_DEV_SPEC.md)、[DEVELOPMENT_LOG.md](../../DEVELOPMENT_LOG.md)、[AI_DEV_HANDOFF.md](../../AI_DEV_HANDOFF.md)），更新 [AGENTS.md](../../AGENTS.md) 打通自动加载入口，并在 [.gitignore](../../.gitignore) 补全 `.env` 与签名证书/密钥屏蔽规则。
4. 验证本机 JDK 17 与 Android SDK 环境，在**源码零改动**下跑通 `./gradlew :app:assembleDebug`（耗时 3m 51s，输出 `app/build/outputs/apk/debug/app-debug.apk`，169M），并完成 `git commit` 存档与 `baseline` 标签标记（未执行 `git push`）。

### ② 哪些没做好 / 踩坑经验总结
1. **Logo 审美对齐踩坑**：前期 AI/矢量稿一度陷入“泛化单色几何（圆环+小星）”和“过度写实叙事”，未像主人 `wenwenai`（一问一答双气泡）及 Muse 成品（开口 O + `?` + 朱砂点）那样高度凝练且零渐变；**经验**：后续视觉类需求，优先让主人给出标杆或参考意象再出方案，避免盲猜返工。
2. **Flow 连接中断**：后半程本地 Flow 桥接出现 `fetch failed`（0 credits 消耗未受损失），改用本地 SVG + 视觉 QA 子代理复检补位。
3. **Android 适配细节预设**：Muse 图标套装内 Android 前景是 PNG 且未带通知栏 24dp 矢量微调与 Android 13+ `<monochrome>` 单色层；后续阶段 3 写生成脚本时，直接解析其 `svg/` 源文件自动生成矢量 XML 并微调 24dp 外环粗细即可完美解决。

### ③ 新发现了哪些问题
1. 本地 `adb devices` 当前无连接手机，原版基线包 `app-debug.apk` 已编译成功但尚未在物理真机上安装冒烟；且尚未跑 `:core:test`、`:app:testDebugUnitTest` 与 `lintDebug`。
2. [docs/openask/DECISIONS.md](../DECISIONS.md) 中原有的 **Q1–Q5**（正式远端是否新建独立非 fork 仓 `tongwei0715/openask`、首版安全加固深度、高权限能力默认开关、官网源仓与首版分发对象）仍待新对话启动正式换壳前向主人逐项拍板。
3. 根目录仍留有启动初期的 3 份模板文档（`mika-开发文档.md`、`mika每日开工文档.md`、`mika每日完工文档.md`）以及调研临时目录 `/Users/stark-tw/orca/workspaces/openask-mika`，本轮遵守安全规则暂未删除或纳入暂存区。

### ④ 下一步的具体解决路径
1. **新对话开机第一件事**：按 `AGENTS.md` 顺序读完三份动态文档，向主人逐项确认 [DECISIONS.md](../DECISIONS.md) 的 **Q1–Q5**（并可视需要顺手把已编好的原版 `app-debug.apk` 装上真机过一遍）。
2. 将 `/Users/stark-tw/Downloads/Open Ask App 图标套装.zip` 中的 `svg/` 核心源文件提取归档到 `brand/assets/`。
3. 按 `docs/openask/PLAN.md`（后已并入 [PROJECT_DEV_SPEC.md](../../PROJECT_DEV_SPEC.md)）的 Phase 1 → Phase 4 小步快跑推进零侵入换壳（`brand/openask.yaml` + `tools/brand/apply_brand.py` + 残留门禁 `check_residue.py` + 更新链路/合规收敛），每步完成再编测试包做真机验收。

### ⑤ 真机验收结果与版本号
- **真机验收**：本轮已完成原版 `./gradlew :app:assembleDebug` 编译与 `baseline` 标签存档；因尚未开始换壳二开且未连真机，物理真机安装测试延后至新对话（或换壳首包一并实测），**未执行 `git push`**。
- **当前版本号**：`0.1.59`（`versionCode = 60`，源码零改动；`baseline` 标签已打）。
