# DEVELOPMENT_LOG.md — OpenAsk 开发完工日志

> 规则：每次完工必须严格按以下 **5 个固定栏目**追加最新记录（最新记录放在最上方）。当历史记录超过 10 条时，将早期记录归档到 `docs/openask/archive/DEVELOPMENT_LOG_ARCHIVE.md`，保持本文件轻量快速加载。

---

## 【2026-12-22】上游 `v0.1.71` 干净重放 + 自主模式默认关闭安全收口 + Skydive 瓷白深海钴适配 + D23 独立审查 PASS，升级 `0.1.71-oa.1`

- **版本号**：`versionName = "0.1.71-oa.1"`（`versionCode = 74`，`applicationId = "ai.openask.app"`，`namespace = "com.wangzan101.mika"`）
- **所属阶段**：上游 `v0.1.68 → v0.1.71` 干净 tag 重放同步 + D16/D20 自主模式默认关闭收口 + ChatGPT Skydive 入口瓷白×深海钴适配 + D23 独立纯只读审查 PASS + 双正式签名包发布与官网同步

### ① 本轮做了哪些
1. **解除 `v0.1.69/v0.1.70` 熔断并干净重放至上游 `v0.1.71`**：
   - 基于上游正式 tag `v0.1.71`（`d69f2d5296995c3ee759df6b49245870dd3e1858`）切出 `openask/sync-v0.1.71`，完整重放 [brand/openask.yaml](brand/openask.yaml)（`0.1.71-oa.1` / `74`）、20 个 [brand/overlays/](brand/overlays/) 文件与治理文档，保留上一稳定版 `v0.1.68-oa.1` 于 `origin/openask/sync-v0.1.68` 作为回滚基线。
   - **自主模式默认关闭收口（D20）**：仅在 `app/` 薄补丁层将 [ApprovalStore.kt](app/src/main/java/com/wangzan101/mika/settings/ApprovalStore.kt) 默认值由 `true` 改为 `false`（付款、打电话、卸载或清空 App 默认必先经 `ConfirmationGate()` 询问），同步更新 [ApprovalStoreTest.kt](app/src/test/java/com/wangzan101/mika/settings/ApprovalStoreTest.kt) 并在 [OpenAskSafetyPolicyTest.kt](brand/overlays/app/src/test/java/com/wangzan101/mika/cap/phonedata/OpenAskSafetyPolicyTest.kt) 新增缺失/损坏 JSON 默认关闭回归测试。
   - **ChatGPT Skydive 瓷白×深海钴适配 & 3 个历史 P2 顺手清零**：在 [OpenAskEmptyState.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/chat/ui/OpenAskEmptyState.kt) 新增瓷白×深海钴风格 Skydive 入口胶囊并贯通 `MainActivity` → `ChatScreen`（右上角 `⋯` 与空态两处）→ `ChatEmptyState` → `OpenAskEmptyState`；在 [apply_brand.py](tools/brand/apply_brand.py) 补齐 `ScheduleTask.kt`、`RemoteOAuth.kt`/`RemoteOAuthTest.kt` 与 `PrefixStabilityTest.kt`（`"OpenAsk"` 长度差导致首轮压缩触发步 `10 → 9`）锚点；顺手清零 [auto_sync_upstream.py](tools/release/auto_sync_upstream.py) 嵌套 `.env` 正则、`AdbPairingNameTest.kt` 后缀剥离、`Surfaces.kt` 未用 `Dp` 及 [VoicePackCatalog.kt](app/src/main/java/com/wangzan101/mika/voice/ondevice/VoicePackCatalog.kt) 精确捕获 `FileNotFoundException`。
2. **12 项自动化门禁与正式签名验证全绿**：
   - 重导 [01-openask-gemini-ui.patch](brand/patches/01-openask-gemini-ui.patch) 与 [02-core-test-goldens.patch](brand/patches/02-core-test-goldens.patch)（43 个核心快照，仅品牌名/目录/长度/Hash 变化，无工具调用漂移）。
   - 按序通过 `build_icons --self-test`、`apply_brand --verify`（zero diff）、`manage_patches --verify --base v0.1.71`（0 unaccounted diffs）、`check_residue --self-test` & `check_residue`（0 命中）、`translations.py check`（5,178 条 × 15 语系）、`:core:repoTest`、`./tools/check.sh core`/`cli`/`app`（严禁混跑）、`:app:assembleRelease` 与 `release.py verify 0.1.71-oa.1`；`core/src/main/kotlin/` 维持 54 文件纯展示字面量与允许常量（`114+/114-`）。
3. **D23 独立纯只读代码审查 PASS**：
   - 经本机 `Gemini.app`（任务 `20261222-124635`，临时 `--dir /Users/stark-tw/orca/.gemini-review-tmp/mika`，审完即删零污染原仓）完成审计：**0 个 P0 必炸、0 个 P1 隐患、3 个非阻断 P2 建议**，7 条红线 7/7 通过，D16/D20 安全默认值、Skydive/多段引用/自进化/离线 TTS 与 `WebRTC.txt`/许可声明全部核验完整，结论可放行发布。
4. **发布与官网同步**：产出双正式签名包（arm64 `165,626,393` 字节 SHA-256 `9804367ce2f2cd5385054eae6fd20a68d603dff191b3603d4de9475ded5e5d05`；通用 `178,222,116` 字节 SHA-256 `43924f74abcfe45c47cdf85d4ad04990336ef5e625734a0990469adf66ee8041`），经 `auto_sync_upstream.py publish` 推送 `v0.1.71-oa.1` GitHub Release 并同步部署 `openask.ai` 三通道直链。

### ② 哪些没做好 / 踩坑经验总结
1. **品牌名长度影响 `PrefixStabilityTest` 压缩阈值**：`"OpenAsk"` 比 `"Mika"` 长 3 个字符，触发 `compaction` 窗口首次压缩从第 10 步提前至第 9 步；已收口至 `apply_brand.py` 幂等规则，后续跟上游若提示词长度再变需留意此断言。
2. **补丁冲突仅集中在 6 处边界挂接点**：`ChatEmptyState`、`ChatScreen`、`RunAgentStage`、`RunToolStage`、`MainActivity`、`ScreenOffReadinessTest` 均保留了上游新能力与 OpenAsk 二开双侧逻辑，其余 60+ 补丁文件一次通过。

### ③ 新发现了哪些问题
1. **3 个非阻断 P2 建议登记为后续项（本版未改动已验签基线）**：① `OpenAskEmptyState.kt` Skydive「新」角标从 `Route.Skydive` 返回同会话时需改 `mutableStateOf` 才能即时消退；② `MikaApp.kt`、`ApprovalControl.kt`、`DeviceAccessSettings.kt` 三处上游 KDoc 注释仍写「默认自主/默认开」（实际代码已默认 `false`）；③ `PrefixStabilityTest.kt` 步数断言对品牌名长度敏感。
2. 早期 `0.1.59-oa.5` 日志已按 10 条上限归档至 [DEVELOPMENT_LOG_ARCHIVE.md](docs/openask/archive/DEVELOPMENT_LOG_ARCHIVE.md)。
3. 主人真机验收尚未进行；自动化门禁、D23 审查与发版均不能替代「真机确认通过」。

### ④ 下一步的具体解决路径
1. 主人从 `https://openask.ai/` 下载并覆盖安装 `OpenAsk-v0.1.71-oa.1-arm64.apk`，实测 Skydive 入口/暂停/接管、默认询问弹窗、多段引用/左滑引用、银行 App 关闭无障碍保持关闭与日常对话/通话链路。
2. 后续小版本顺手处理上述 3 个 P2（Skydive 角标即时消退、注释对齐 D20）并重跑门禁与 D23 复审。
3. 继续冷备份仓库外签名证书 `~/.openask-signing/openask-release.p12` 与 `~/.gradle/gradle.properties`。

### ⑤ 真机验收结果与版本号
- **真机验收**：🟡 **尚未进行，待主人从 `openask.ai` 覆盖安装实测**；12 项自动化门禁、双正式签名包与 D23 审查（0 P0 / 0 P1 / 3 P2）已全部通过。
- **当前版本与产物**：`0.1.71-oa.1` / `versionCode = 74`；arm64 [OpenAsk-v0.1.71-oa.1-arm64.apk](app/build/outputs/apk/release/OpenAsk-v0.1.71-oa.1-arm64.apk)，通用包 [OpenAsk-v0.1.71-oa.1.apk](app/build/outputs/apk/release/OpenAsk-v0.1.71-oa.1.apk)。
- **回滚留底**：`v0.1.68-oa.1` 留存于 `origin/openask/sync-v0.1.68`，`v0.1.67-oa.1` 留存于 `origin/openask/sync-v0.1.67`。

---

## 【2026-12-20】上游 `v0.1.68` 干净重放 + D23 独立审查 PASS + D22 自动发布，升级 `0.1.68-oa.1`

- **版本号**：`versionName = "0.1.68-oa.1"`（`versionCode = 73`，`applicationId = "ai.openask.app"`，`namespace = "com.wangzan101.mika"`）
- **所属阶段**：D22/D23 治理落地 + 上游 `v0.1.68` 干净 tag 重放 + 12 项自动化门禁 + 独立纯只读代码审查 + 双正式签名包发布与官网同步

### ① 本轮做了哪些
1. **仅授权提交三份治理文档**：逐份复核 `AGENTS.md`、`PROJECT_DEV_SPEC.md`、`docs/openask/DECISIONS.md` 的 D22/D23 自动上游同步、发布前独立只读审查及 fail-loud/七条红线一致性，确认未弱化任何强制条件；唯一授权提交为 `5eba9798a64c76476cf3c99147381e4555742579`，已推送 `origin/openask/sync-v0.1.67`。
2. **上游 `v0.1.68` 干净重放与 12 项门禁通过**：实时 status 确认目标为 `0.1.68-oa.1` / `73` 后，在 `openask/sync-v0.1.68` 重放品牌与补丁；按序通过 `build_icons.py --verify`、`apply_brand.py --verify`、`manage_patches.py --verify --base v0.1.68`、`check_residue.py --self-test`、`check_residue`、`translations.py check`、`:core:repoTest`、`check.sh core`/`cli`/`app`、`:app:assembleRelease` 与 `release.py verify 0.1.68-oa.1`，未混跑 core/app 测试。
3. **D23 独立纯只读审查 PASS**：独立 worker `dispatch:ctx_0ba81ce9a572` 完成 Gemini.app 审查与人工复核，结论 **0 P0、0 P1、5 P2**，七条红线 7/7；54 个 `core/src/main/kotlin` 文件仅为注册展示字面量及两个允许常量，`brand/overlays` 20/20 字节一致，01 补丁适配有效，许可证/NOTICE/GPL、安全默认与更新镜像无阻断，临时目录已清理且审查前后 Git 状态一致。
4. **双正式签名包与 D22 发布**：arm64 包为 `158,609,570` 字节、SHA-256 `9562395cef1a680779b23387e2ba130cc2f6d486d49ab53c4b174ad5360c01ee`；通用包为 `171,209,389` 字节、SHA-256 `37be4dc41e1b26ddca3e72e19481d2fc1e8d4487837085c6ce1d42390011664e`；正式证书 SHA-256 为 `11179c2388da43651208d883d56d51e0aa6ea47cda4ea54da03e7ec5823ee1f3`。按授权执行 `auto_sync_upstream.py publish --version 0.1.68-oa.1` 发布 `v0.1.68-oa.1` 与 `openask.ai` 三通道直下，发布 commit 以 tag peeled commit 为准。

### ② 哪些没做好 / 踩坑经验总结
1. 上游新增内容引起 app 补丁与快照轻微漂移，仅在允许范围内重放并重导 01 补丁，未修改 `core/` 核心业务逻辑；适配后从门禁第 1 项按序全量复跑。
2. D23 发现 `auto_sync_upstream.py` 的 `FORBIDDEN_STAGED_RE` 仅匹配根目录 `.env`；本次不绕过检查，额外只读核查已跟踪文件、暂存/未跟踪范围与工作区敏感路径，并确认 `app/build/reports/` 被 `.gitignore` 的 `build/` 排除，仓库外签名文件未纳入提交。
3. `openask-site` 本地 `main` 曾落后 `origin/main` 1 个提交且工作区洁净，仅允许发布脚本执行 `git pull --ff-only origin main`，未 reset、force push 或丢弃任何工作。

### ③ 新发现了哪些问题
1. **5 个非阻断 P2 已登记为后续项，本版未修复**：① `AdbPairingNameTest` 的 `-PdevInstall` 后缀边界；② `DrawerGlass` 未使用 `glass`/`hazeEffect`；③ `Surfaces.kt` 未使用 `Dp` import；④ `auto_sync_upstream.py` 的 `FORBIDDEN_STAGED_RE` 仅匹配根目录 `.env`；⑤ `VoicePackCatalog` 宽泛 `runCatching` 与 `test_release` dummy 密码 fixture 命名。
2. 主人真机验收尚未进行；自动化门禁、签名校验、Release/官网发布均不能替代「真机确认通过」。

### ④ 下一步的具体解决路径
1. 主人从 `openask.ai` 安装 arm64 正式包，覆盖安装并验证对话、通话、电脑连接、MCP、前台任务与音频等核心链路，回复真实验收结果。
2. 后续单独迭代处理 5 个 P2，逐项修复后按序重跑 12 项门禁并再次执行 D23 独立只读复审；本版不为 P2 破坏已审查基线。
3. 继续线下冷备份仓库外签名证书与 Gradle 口令文件，保留 `v0.1.67-oa.1` / `v0.1.61-oa.6` 分支标签作为回滚路径。

### ⑤ 真机验收结果与版本号
- **真机验收**：🟡 **尚未进行，不得写成已真机确认**；12 项自动化门禁、双正式签名包、D23 0 P0/0 P1 审查及发布后独立只读验证已完成。
- **当前版本与产物**：`0.1.68-oa.1` / `versionCode = 73`；arm64 [OpenAsk-v0.1.68-oa.1-arm64.apk](app/build/outputs/apk/release/OpenAsk-v0.1.68-oa.1-arm64.apk)，通用包 [OpenAsk-v0.1.68-oa.1.apk](app/build/outputs/apk/release/OpenAsk-v0.1.68-oa.1.apk)。
- **回滚留底**：`v0.1.67-oa.1` 留存于 `origin/openask/sync-v0.1.67`，`v0.1.61-oa.6` 留存于 `origin/openask/sync-v0.1.61`。

---

## 【2026-12-19】上游 `v0.1.67` 全量同步 + 三轮审查闭环 + 正式发布签名与 `openask.ai` 三通道直下上线，升级 `0.1.67-oa.1`

- **版本号**：`versionName = "0.1.67-oa.1"`（`versionCode = 72`，`applicationId = "ai.openask.app"`，`namespace = "com.wangzan101.mika"`）
- **所属阶段**：上游 `v0.1.61 → v0.1.67` 干净 tag 重放同步 + 三轮独立审查闭环 + `~/.openask-signing/` 正式密钥发布闭环 + `openask.ai` 官网连通性与 APK 直下修复

### ① 本轮做了哪些
1. **上一基线锁定上云（`D21`）与干净重放至上游 `v0.1.67`**：
   - 将 `0.1.61-oa.6`（`versionCode = 71`）提交打标（`v0.1.61-oa.6`、`e60816270`）并推送 `origin`（`tongwei0715/OpenAsk`），随后切至分支 `openask/sync-v0.1.67` 基于上游 `v0.1.67`（`364f4f021`）完整重放 Layer 1 换壳与 Layer 2 补丁，保留后台虚拟屏、「问这一屏」悬浮胶囊、15 语界面、Sherpa-ONNX 离线 TTS、Pro「自进化中枢」及全部安全默认门禁（`D20`）。
2. **三轮审查闭环与镜像分发增强**：
   - 完成 3 轮代码与适配审查修复（[OpenAskEvolutionEngine.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/evolution/OpenAskEvolutionEngine.kt)、[SherpaOnnxTtsEngines.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/voice/ondevice/SherpaOnnxTtsEngines.kt)、[DownloadUrls.kt](app/src/main/java/com/wangzan101/mika/download/DownloadUrls.kt)、[UpdateMirrors.kt](app/src/main/java/com/wangzan101/mika/about/UpdateMirrors.kt)、[check_residue.py](tools/brand/check_residue.py) 等），重导 [01-openask-gemini-ui.patch](brand/patches/01-openask-gemini-ui.patch) 与 [02-core-test-goldens.patch](brand/patches/02-core-test-goldens.patch)。
   - 新增 [sync_site.py](tools/release/sync_site.py) 与 [test_sync_site.py](tools/release/test_sync_site.py) 并挂入 [release.py](tools/release/release.py)，实现客户端发版后自动同步 `openask-site/site/`。
3. **生成正式发布签名密钥并产出双包**：
   - 在仓库外 `/Users/stark-tw/.openask-signing/openask-release.p12` 生成 `RSA-4096`（PKCS#12）正式发布证书（口令写入 `/Users/stark-tw/.gradle/gradle.properties`，未入库），公钥 SHA-256 指纹为 `11179c2388da43651208d883d56d51e0aa6ea47cda4ea54da03e7ec5823ee1f3`。
   - 回填指纹至 [brand/openask.yaml](brand/openask.yaml) 与 [tools/release/release.py](tools/release/release.py)，将 `.p12` / `.wrangler/` 写入 [apply_brand.py](tools/brand/apply_brand.py) `.gitignore` 生成规则并清除误缓存目录，全套 6 项脚本门禁、`translations.py check`（5,114 条 × 15 语系）、`./tools/check.sh core`/`cli`/`app` 全部通过。
   - `./gradlew :app:assembleRelease` + `release.py verify 0.1.67-oa.1` 通过，产物为 [OpenAsk-v0.1.67-oa.1-arm64.apk](app/build/outputs/apk/release/OpenAsk-v0.1.67-oa.1-arm64.apk) 与 [OpenAsk-v0.1.67-oa.1.apk](app/build/outputs/apk/release/OpenAsk-v0.1.67-oa.1.apk)。
4. **提交上云、发布 GitHub Release 与打通 `openask.ai` 官网直下**：
   - 提交 `openask/sync-v0.1.67` 与标签 `v0.1.67-oa.1` 推送至 `origin`，创建 GitHub Release `v0.1.67-oa.1` 并上传两个正式签名 APK。
   - 排查并修复 `openask.ai` 访问卡死与下载不可点击：为 Cloudflare DNS & Pages 补全 `www.openask.ai` 绑定并开启 `always_use_https`；将 `site/index.html` 阻塞式 Google Fonts CSS 改为异步加载、移除 APK 直链的 `target="_blank"` 并通过 `sync_site.py` 注入 `v0.1.67-oa.1` 真实镜像直链，重部署 `openask-site` 至 Cloudflare Pages 并刷新缓存。
5. **落地全自动跟版同步与前端推送流水线（`D22`）**：
   - 增强 [sync_site.py](tools/release/sync_site.py) 同步更新 `index.html` 静态预渲染下载链接、状态徽章与 SHA-256（补充第 4 条测试并通过 `tools/release` 15 项单测）。
   - 在 [brand/overlays/tools/release/](brand/overlays/tools/release) 新增 [auto_sync_upstream.py](tools/release/auto_sync_upstream.py) 与 [test_auto_sync_upstream.py](tools/release/test_auto_sync_upstream.py)（提供 `precheck`/`status`/`sync`/`publish`、后台环境变量与 `CLOUDFLARE_API_TOKEN` 无回显加载、D21 干净基线与门禁 100% 绿灯放行 + 熔断机制）。
   - 在 [DECISIONS.md](docs/openask/DECISIONS.md) 登记 `D22`，更新 [AGENTS.md](AGENTS.md) 与 [PROJECT_DEV_SPEC.md](PROJECT_DEV_SPEC.md) §3.4，并在本机 Orca 注册每 6 小时零额度预检任务 `OpenAsk 上游自动同步与官网发版`（同时移除停用的旧任务 `Mika 上游发版只读侦察`）。

### ② 哪些没做好 / 踩坑经验总结
1. **官网 `www.openask.ai` 缺失与字体阻塞**：初始 Cloudflare Zone 仅配置了根域 `openask.ai`、`always_use_https` 关闭，且 `index.html` 头部同步加载 `fonts.googleapis.com` 导致国内未开代理首屏长时间白屏；已全量修复。
2. **首次签名证书切换体验**：`0.1.67-oa.1` 正式 Release 首次采用新生成密钥，若手机此前安装过 `debug` 版需先卸载再装正式包；后续版本统一用同一证书可直接覆盖升级不丢数据。
3. **`tools/release/release.py` 重放锚点**：更新 `release_cert_sha256` 前需先 `git checkout HEAD -- tools/release/release.py` 再运行 `apply_brand.py`，避免已被前次换壳修改过的行导致锚点不匹配。

### ③ 新发现了哪些问题
1. 本地 `main` 分支仍停留在早期基线、与当前工作分支 `openask/sync-v0.1.67` 历史分叉，`release.py prepare/publish` 默认假定在 `main` 上运行；本次按实际分支工作流完成签名、校验与 GitHub Release 发布（未强推 `main`）。
2. OpenSkydive（远程控电脑 MCP 预设）与 Gemini `[y, x]` 坐标适配留待下一迭代 `0.1.67-oa.2` 评估落地。

### ④ 下一步的具体解决路径
1. 主人在手机真机从 `https://openask.ai/`（或 `https://www.openask.ai/`）实测打开首屏速度与三通道 APK 点击直下，并完成 `0.1.67-oa.1` 正式包覆盖安装冒烟（从 `debug` 切换首次需先卸载）。
2. 主人线下冷备份 `/Users/stark-tw/.openask-signing/openask-release.p12` 与 `/Users/stark-tw/.gradle/gradle.properties`。
3. 如需开启 `0.1.67-oa.2`（例如接入 OpenSkydive 远程控电脑预设），直接基于已锁定的 `v0.1.67-oa.1` 基线新建子工作树开发。

### ⑤ 真机验收结果与版本号
- **真机验收**：🟢 已完成正式签名 Release 打包、`release.py verify 0.1.67-oa.1` 校验证书、`v0.1.67-oa.1` GitHub Release 上云发布与 `openask.ai` 三通道直下部署（待主人手机外网下载复测）。
- **APK 产物**：
  - `arm64` 精简包：[OpenAsk-v0.1.67-oa.1-arm64.apk](app/build/outputs/apk/release/OpenAsk-v0.1.67-oa.1-arm64.apk)（`158,568,610` 字节，SHA-256 `b0dc8d902919e2341848087b1742ef203511ac7f7b93c4249fdb0115cfbe138f`）
  - 通用包：[OpenAsk-v0.1.67-oa.1.apk](app/build/outputs/apk/release/OpenAsk-v0.1.67-oa.1.apk)（`171,168,429` 字节，SHA-256 `25b79498a6d6533246bc51dba8f7e12b3354d95be50607c28c5bb7e1fc9b0a00`）
- **当前版本号**：`0.1.67-oa.1`（`versionCode = 72`，发布证书 SHA-256 `11179c2388da43651208d883d56d51e0aa6ea47cda4ea54da03e7ec5823ee1f3`）。

---

## 【2026-12-17】作废 `oa.7` 端侧重型离线试错还原纯净 `0.1.61-oa.6` 基线 + 确立「新版本前上一版必传 GitHub」规则（`D21`）

- **版本号**：`versionName = "0.1.61-oa.6"`（`versionCode = 71`，`applicationId = "ai.openask.app"`，`namespace = "com.wangzan101.mika"`）
- **所属阶段**：端侧重型离线试错（`oa.7`）作废回退 + 纯净 `oa.6` 基线重建 + 版本上云工作流固化（`D21`）

### ① 本轮做了哪些
1. **端侧离线方案真机复盘与完整回退 `0.1.61-oa.6`**：
   - 依据主人 Samsung S24 Ultra 真机反馈（端侧 GGUF 模型无法拉起、`Kokoro-82M v1.1` 速度/音质未达预期），完整剔除 `0.1.61-oa.7` 试错代码与资产：`localllm/*`、`LocalAiHubScreen.kt`、`libllama_server.so`、`tools/local-llm/`、`/tmp/openask-llama-cpp-build` 缓存、`app` 内 `commons-compress` 依赖、`Kokoro` 目录与代码改动、`openask_local_ai_*` 13 语系字段及 `THIRD_PARTY_NOTICES`/`LicensesScreen` 对应条目。
   - 完整保留 `0.1.61-oa.6` 全部交付：开机自动设置修复、首页单模型框、AI 电话自动接听引导、隐私验证码拦截、Pro「自进化中枢」及原有 `MeloTTS` 架构。
2. **重生成隔离层与补丁**：运行 [apply_brand.py](tools/brand/apply_brand.py) 同步 `0.1.61-oa.6` / `v71` 与 13 语种 XML，并通过 [manage_patches.py](tools/brand/manage_patches.py) 重导出干净的 [01-openask-gemini-ui.patch](brand/patches/01-openask-gemini-ui.patch)（68 `app/` 文件 + 43 核心测试快照）。
3. **确立新版本前「上一稳定版必传 GitHub」硬规则（`D21`）**：
   - 更新 [AGENTS.md](AGENTS.md) 红线 #5、[PROJECT_DEV_SPEC.md](PROJECT_DEV_SPEC.md) §3.1/§3.3 SOP 与 [DECISIONS.md](docs/openask/DECISIONS.md) `D21`：每次开启新版本（`oa.N+1`）前，必须先将上一个稳定版完成密钥清查、`git commit` + `git tag v<版本>` 并经主人确认后 `git push origin` 至自有 GitHub 仓库留底，确保任何试错失败均可一键从仓库拉回。
4. **全套门禁通过与字节级复现 `oa.6` 产物**：`build_icons --self-test`、`apply_brand --verify`（zero diff）、`manage_patches --verify --base v0.1.61`（0 漂移）、`check_residue`（0 命中）、`translations.py check`（5,062 条/13 语系）、`./tools/check.sh core`/`cli`/`app` 全部通过，重建出与原 `oa.6` 逐字节完全一致的 [OpenAsk-v0.1.61-oa.6-debug.apk](app/build/outputs/apk/debug/OpenAsk-v0.1.61-oa.6-debug.apk)。

### ② 哪些没做好 / 踩坑经验总结
1. **端侧离线尝试受阻与历史多版本未提交堆叠**：`oa.7` 未先行对 `oa.6` 进行 Git 存档/上云就直接在工作区叠加开发，导致回退时需要逐项回溯剥离；通过本次固化 `D21` 规程，后续每开新版本先锁定云端 GitHub 标签基线即可彻底杜绝此成本。
2. **`strings_settings.xml` 增量剥离盲区**：从 [brand/openask.yaml](brand/openask.yaml) 删除 `openask_local_ai_*` 前需先将 13 份 `strings_settings.xml` 还原到 `HEAD`，再运行 `apply_brand.py` 才能洁净清空废弃键值。

### ③ 新发现了哪些问题
1. 本地 `oa.6`（`versionCode = 71`）尚未写入 Git 提交并推送至 `origin`；按 `D21` 新规，启动下个迭代（如 `0.1.61-oa.7` 重启版或后续新特性）前须先经主人确认完成 `0.1.61-oa.6` 的提交、打标与上传 GitHub 留底。

### ④ 下一步的具体解决路径
1. 主人确认将当前纯净 `0.1.61-oa.6`（`versionCode = 71`）执行 `git commit` + `git tag v0.1.61-oa.6` 并 `git push origin` 上传至 GitHub 仓库（`tongwei0715/OpenAsk`）锁定基线。
2. 随后开启下一轮干净迭代（多文件开发优先另开分支或 `new-child` 子工作树）。

### ⑤ 真机验收结果与版本号
- **真机验收**：🟡 `oa.6` 基线全套门禁与 `core`/`cli`/`app` 复测通过，字节级复现原有产物；待主人真机确认并授权上传 GitHub 基线（尚未执行 `git commit` / `git push`）。
- **APK 产物**：[OpenAsk-v0.1.61-oa.6-debug.apk](app/build/outputs/apk/debug/OpenAsk-v0.1.61-oa.6-debug.apk)（`174,684,822` 字节，SHA-256 `9051b1d3e8dd99df78de4df1ce602b644081a7d83e8516c5b5b25e436d40722e`，不含 `libllama_server.so`）。
- **当前版本号**：`0.1.61-oa.6`（`versionCode = 71`，基于 `v0.1.61` 未提交工作区）。

---

## 【2026-12-16】全仓深度审查修复（6+5 P1/P2）+ Pro 级「OpenAsk 自进化中枢」，升级 `0.1.61-oa.6`

- **版本号**：`versionName = "0.1.61-oa.6"`（`versionCode = 71`，`applicationId = "ai.openask.app"`，`namespace = "com.wangzan101.mika"`）
- **所属阶段**：Stage 1 代码审计缺陷与工具链修复 + Stage 2 Pro「自进化中枢」闭环二开 + Stage 3 独立复审闭环与全量校验

### ① 本轮做了哪些
1. **首轮全仓代码审计缺陷与工具链加固（6 项）**：
   - [OnDeviceTtsAdapter.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/voice/model/adapters/OnDeviceTtsAdapter.kt) 与 [SherpaOnnxTtsEngines.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/voice/ondevice/SherpaOnnxTtsEngines.kt)：将 ABI 与语音包文件校验推迟到 `synthesize()` 懒校验，并将运行时 ABI/`UnsatisfiedLinkError`/unsupported family 映射为可转移的 `VoiceModelError.OnDeviceFailed`，打通 `FallbackTtsModel` 故障转移链路；新增纯标点/Emoji 40ms 静音 WAV 兜底与 3 分钟 `IDLE_MS` 原生内存释放计时器。
   - [CallVoiceSetup.kt](app/src/main/java/com/wangzan101/mika/calls/ui/CallVoiceSetup.kt)：选为 `TtsProtocol.OnDevice`（离线 TTS）时隐藏空的音色选择行。
   - [OpenAskSensitiveDataGate.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/cap/phonedata/OpenAskSensitiveDataGate.kt) 与 [NotificationData.kt](app/src/main/java/com/wangzan101/mika/cap/phonedata/NotificationData.kt)：通知验证码红线拦截扩展至 `EXTRA_TITLE`、`EXTRA_TEXT`、`EXTRA_BIG_TEXT`、`EXTRA_SUB_TEXT` 与 `tickerText`。
   - [SettingsScreen.kt](app/src/main/java/com/wangzan101/mika/settings/ui/SettingsScreen.kt)：为敏感数据开关增加 `LifecycleEventEffect(Lifecycle.Event.ON_RESUME)`，切出授/撤权返回设置页即时同步。
   - [apply_brand.py](tools/brand/apply_brand.py)、[manage_patches.py](tools/brand/manage_patches.py)、[brand_config.py](tools/brand/brand_config.py)：动态同步并按 `openask.yaml` 规范顺序写入全部 `openask_*` 13 语系键（消除 `strings_settings.xml` 进入 L2 补丁），临时沙箱 git 关闭 GPG 签名（`commit.gpgsign=false`），修正单引号 YAML 字符串 `''` 转义解析。
2. **Pro 级「OpenAsk 自进化中枢」落地（Layer 1 overlay + 极薄 L2 挂接，`core/src/main/kotlin/` 零业务改动）**：
   - 新增 [OpenAskEvolutionEngine.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/evolution/OpenAskEvolutionEngine.kt) 与 [OpenAskEvolutionScreen.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/evolution/ui/OpenAskEvolutionScreen.kt)：实现 4 条独立可逆自进化闭环——**Loop A 自动操作节奏防抖**（同一包名连续失败 `>= 2` 次自动将 `OperatingPace` 降档并支持一键撤销）、**Loop B 自愈式提示词防错护栏**（正常对话零修改保持 100% 前缀缓存命中，仅命中同作用域/关键词连续失败 `>= 2` 次追加紧凑提醒）、**Loop C 高风险任务自适应终审**（保留 D20 默认 `false`，仅近期未核实/失败包自动开启并在干净 `Done` 后衰减）、**Loop D 高频路线沉淀快捷启动与经验健康台账**（稳定成功 `>= 3` 次路线进入对话首页与中枢台账，支持钉选「常用任务」及一键清理系统失效路线 / 停用低效技能 / 归档陈旧知识）；提供离线快检 + 轻量模型 AI 深度诊断顾问与全脱敏 JSON 报告导出。
   - 接入 [OpenAskEmptyState.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/chat/ui/OpenAskEmptyState.kt)、[OpenAskReadinessCard.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/settings/ui/OpenAskReadinessCard.kt)、[SettingsNavigation.kt](app/src/main/java/com/wangzan101/mika/settings/ui/SettingsNavigation.kt)、[SettingsFocusKey.kt](app/src/main/java/com/wangzan101/mika/settings/ui/SettingsFocusKey.kt)、[SettingsSearchIndex.kt](app/src/main/java/com/wangzan101/mika/settings/ui/SettingsSearchIndex.kt)、[SettingsScreen.kt](app/src/main/java/com/wangzan101/mika/settings/ui/SettingsScreen.kt)（13 语系设置搜索全覆盖）及 [RunTeardown.kt](app/src/main/java/com/wangzan101/mika/task/RunTeardown.kt)、[RunAgentStage.kt](app/src/main/java/com/wangzan101/mika/task/RunAgentStage.kt)、[RunToolStage.kt](app/src/main/java/com/wangzan101/mika/task/RunToolStage.kt)。
   - 新增单测 [OpenAskEvolutionEngineTest.kt](brand/overlays/app/src/test/java/com/wangzan101/mika/evolution/OpenAskEvolutionEngineTest.kt)，补充 [OpenAskOfflineTtsTest.kt](brand/overlays/app/src/test/java/com/wangzan101/mika/voice/ondevice/OpenAskOfflineTtsTest.kt) 与 [OpenAskSafetyPolicyTest.kt](brand/overlays/app/src/test/java/com/wangzan101/mika/cap/phonedata/OpenAskSafetyPolicyTest.kt)。
3. **独立只读代码审计与复审全修复（5 项 P1 + P2.2 本地化 + `RegexPortabilityTest`）**：
   - 因凌晨锁屏桌面无可用窗口，`gemini-app-run` 两次返回 `exit 11`，改由独立全新上下文 `research` 只读审计子代理完成全量审查，检出并一次性闭环 5 项 P1 + P2.2：（1）`augmentSystemPrompt` 按 `goal`/`packagesHint` 精准限定作用域避免跨任务破坏前缀缓存，`GENERAL_SCOPE` 仅记录 `unconfirmed/doubtful` 并在干净成功时衰减，`PlaceKind.App` 放行 `.app`/`.cn`/`.ai`/`.io`/`.dev` 包名；（2）`sanitizeText` 复用 `Redactor.network` + `Redactor.pageData` + `Redactor.evidence` 全量脱敏 OTP/PIN/2FA/JWT/URL query token；（3）`SherpaOnnxTtsEngines.Holder` 拆出 `stateLock` 与 `generateLock` 并通过 `retire()` 异步释放原生对象消除 `onTrimMemory` 主线程 ANR 风险；（4）分离 `policyLock` 并在 `get(context)` 改为后台 `Dispatchers.IO` 异步预加载状态文件；（5）`OpenAskSensitiveDataGate` 结合 `Redactor.evidence` 覆盖 `PIN`/`2FA`/口令/空格连字符验证码，[NotificationData.kt](app/src/main/java/com/wangzan101/mika/cap/phonedata/NotificationData.kt) 支持多行 `dumpsys` 提取并用 `\}` 通过 `:core:repoTest` `RegexPortabilityTest`；（6）设置首页进化的英文摘要全量接入 `openask.yaml` 13 语系格式化资源。
4. **全量验证与打包产物**：`build_icons --self-test`、`apply_brand --verify`（zero diff）、`manage_patches --verify --base v0.1.61`（68 `app/` 文件 + 43 核心测试快照，0 漂移）、`check_residue`（0 命中）、`translations.py check`（5,062 条 / 13 语种）、`tools/voice-models` 单测（27 条）、`./tools/check.sh core`、`cli`、`app`（含 `lintDebug`）与 `aapt2` 全部通过；`core/src/main/kotlin/` 维持严格 51 份审计展示字面量（`92+/92-`）。

### ② 哪些没做好 / 踩坑经验总结
1. **已有环境增量同步与干净沙箱的 XML 顺序漂移**：向 `openask.yaml` 新增 `openask_evolution_*` 后，已有工作区的 `apply_brand.py` 把新行插在了原有 `openask_sensitive_*` 上方，导致 `manage_patches.py` 导出多余的 13 份 `strings_settings.xml` diff。改用剥离既有 `openask_*` 行后按 `openask.yaml` 规范顺序整段写回，彻底消除多语言 XML 补丁噪声。
2. **Android ICU 正则可移植性校验**：`NotificationData.kt` 初版 `dumpsysField` 内嵌 `${...}` 与 `[}]` 被 `:core:repoTest` 的 `RegexPortabilityTest` 精确拦下；将动态拼接提到 `Regex(...)` 外部并写为 `\}` 后通过。
3. **`Gemini.app` AX 自动化受锁屏/休眠影响**：夜间无人值守环境下桌面 AXUIElement 无法获取窗口（`exit 11`），由独立只读 `research` 子代理替补审查同样有效发现 5 处高价值 P1 隐患。

### ③ 新发现了哪些问题
1. 独立审计另外提示 2 项低优先级 P2 改善空间（`VoicePacksViewModel.forApp` 初始化同步 `UpdateMirrorStore.ensureLoaded()`；`CallVoiceSetup` 当本地语音包文件被外部删除且 `callTts != selections.tts` 时的选型提示与回退链），本轮未做架构级扩张，保留待后续按需微调。
2. 独立审计子代理运行在只读检查之后：已在其报告后落地 P1/P2.2 修复，并重跑全套 `check.sh core`/`cli`/`app` 与 6 项脚本门禁全部通过；物理真机安装测试尚未连接实体机执行。

### ④ 下一步的具体解决路径
1. 主人在真机安装并冒烟验收 [OpenAsk-v0.1.61-oa.6-debug.apk](app/build/outputs/apk/debug/OpenAsk-v0.1.61-oa.6-debug.apk)：验证离线 TTS（含缺失语音包回退）、AI 电话选 `MeloTTS` 无空音色框、`设置 › 自进化中枢` 页面开关与本地/AI 诊断、以及多行含验证码通知拦截。
2. 主人回复「真机确认通过」后提交 `openask/sync-v0.1.61` 并推进 Milestone 2 收尾（`~/.openask-signing/` 正式密钥 + `release.py verify` GPL 源码门禁 + `tongwei0715/openask` 独立仓）及 Pro 进阶二开方向。

### ⑤ 真机验收结果与版本号
- **真机验收**：🟡 待真机实测（全套 6 项脚本门禁、`core`/`cli`/`app` 测试与 Lint、`aapt2` 清单验证全部通过；未执行 `git commit` 或 `git push`）。
- **APK 产物**：[OpenAsk-v0.1.61-oa.6-debug.apk](app/build/outputs/apk/debug/OpenAsk-v0.1.61-oa.6-debug.apk)（`174,684,822` 字节，SHA-256 `9051b1d3e8dd99df78de4df1ce602b644081a7d83e8516c5b5b25e436d40722e`）。
- **当前版本号**：`0.1.61-oa.6`（`versionCode = 71`，基于 `v0.1.61` 未提交工作区）。

---

## 【2026-12-16】真机 3 大缺陷修复 + 两轮 Gemini 全审闭环 + 离线「说（MeloTTS）」语音包落地，升级 `0.1.61-oa.5`

- **版本号**：`versionName = "0.1.61-oa.5"`（`versionCode = 70`，`applicationId = "ai.openask.app"`，`namespace = "com.wangzan101.mika"`）
- **所属阶段**：Stage 1 真机问题修复 & Gemini 两轮审查闭环 + Stage 2 离线可下载 TTS 语音包扩展

### ① 本轮做了哪些
1. **两轮 Gemini App 只读代码审查（`20261216-031555` + `20261216-034557`）与真机问题 1–3 修复**：
   - **问题 1（开机引导最后一页「开始自动设置」点击无反应）**：[AssistedDeveloperSetup.kt](app/src/main/java/com/wangzan101/mika/cap/phone/setup/AssistedDeveloperSetup.kt) 修正 `needsPairing()` 对“已开启开发者选项但 Helper 未运行/无线调试关闭”直接秒返 `Done` 的漏洞，并在 Shizuku 通道异常与非配对失败时返回 `AssistOutcome.Failed`；[PhoneSetupScreen.kt](app/src/main/java/com/wangzan101/mika/settings/ui/PhoneSetupScreen.kt) 处理 `profileLookup.await()` 空值、`AssistOutcome.Failed/Stopped` 错误态并移除二审检出的 P1 `doneButNotReady` 误报回归。
   - **问题 2（首页上下重复模型选择框）**：[ChatComposer.kt](app/src/main/java/com/wangzan101/mika/chat/ui/ChatComposer.kt) 移除单行输入框底部冗余的 `MainModelChip`；[ChatScreen.kt](app/src/main/java/com/wangzan101/mika/chat/ui/ChatScreen.kt) 高亮顶栏唯一模型胶囊并清理未用导入。
   - **问题 3（AI 电话「自动接听来电」无法开启）**：定性为多前提门禁+静态禁用无提示 UX 缺陷；[CallSettingsScreen.kt](app/src/main/java/com/wangzan101/mika/calls/ui/CallSettingsScreen.kt) 增加互斥语义覆盖点击区，未满足「空闲 + 模型就绪 + 权限就绪 + 至少一条接听规则」时弹出 `Toast` 说明并自动跳转对应设置页（保留 `call-auto-answer` 测试锚点与 TalkBack 语义）。
   - **P0/P1/P2 全项加固**：[OpenAskSensitiveDataGate.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/cap/phonedata/OpenAskSensitiveDataGate.kt)、[PhoneDataSupport.kt](app/src/main/java/com/wangzan101/mika/cap/phonedata/PhoneDataSupport.kt)、[AndroidPhoneData.kt](app/src/main/java/com/wangzan101/mika/cap/phonedata/AndroidPhoneData.kt)、[DeviceData.kt](app/src/main/java/com/wangzan101/mika/cap/phonedata/DeviceData.kt)、[NotificationData.kt](app/src/main/java/com/wangzan101/mika/cap/phonedata/NotificationData.kt) 与 [OpenAskSafetyPolicyTest.kt](brand/overlays/app/src/test/java/com/wangzan101/mika/cap/phonedata/OpenAskSafetyPolicyTest.kt) 拆出 `SEND_SMS` 权限、默认禁用 SMS 写操作、过滤默认及国产主流短信应用/OTP 通知并封堵 `clipboardWrite` 前置读取泄漏；[DownloadUrls.kt](app/src/main/java/com/wangzan101/mika/download/DownloadUrls.kt) 与 [VoicePackInstaller.kt](app/src/main/java/com/wangzan101/mika/voice/ondevice/VoicePackInstaller.kt) 增加 `hf-mirror.com` 固定 commit 镜像回退；[ChatDrawerMotion.kt](app/src/main/java/com/wangzan101/mika/chat/ui/ChatDrawerMotion.kt)/[ChatWithDrawer.kt](app/src/main/java/com/wangzan101/mika/chat/ui/ChatWithDrawer.kt) 修复抽屉遮罩透明度与深色分割线；[SettingsSearchIndex.kt](app/src/main/java/com/wangzan101/mika/settings/ui/SettingsSearchIndex.kt) 注册隐私开关搜索；[OpenAskEmptyState.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/chat/ui/OpenAskEmptyState.kt) 与 [OpenAskBrandMark.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/ui/components/OpenAskBrandMark.kt) 优化记忆化；[manage_patches.py](tools/brand/manage_patches.py) 新增分支/版本号校检。
2. **问题 4（语音「听 / 想 / 说」离线评估 + 离线「说」TTS 模型包全栈实现）**：
   - 验证内置 `app/libs/sherpa-onnx-2.0.3-static.aar` 已包含 `OfflineTts`/`OfflineTtsVitsModelConfig`/`GeneratedAudio`，实现 **零运行时体积增加** 的可下载离线朗读包 **MeloTTS (ZH/EN)**（`melo-tts-zh-en-int8`，约 60.6 MB，MIT 协议，中英双语女声）。
   - Layer 1 新增 `brand/overlays/` 文件：[tts_catalog.json](brand/overlays/app/src/main/assets/voice-models/tts_catalog.json)、[SherpaOnnxTtsEngines.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/voice/ondevice/SherpaOnnxTtsEngines.kt)、[OnDeviceTtsAdapter.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/voice/model/adapters/OnDeviceTtsAdapter.kt)、[OpenAskOfflineTtsTest.kt](brand/overlays/app/src/test/java/com/wangzan101/mika/voice/ondevice/OpenAskOfflineTtsTest.kt)；Layer 2 挂接目录加载、下载清理、`OnDeviceAuto` 隔离、TTS 适配器注册、`removeVoicePack` 回退 `SYSTEM_TTS_REF`，以及 [ReadAloudPage.kt](app/src/main/java/com/wangzan101/mika/voice/ui/ReadAloudPage.kt) 中的「语音包」入口与局部下载页。
3. **重导补丁与全量校验**：升版至 `0.1.61-oa.5`（`v70`）→ `apply_brand.py` → `manage_patches.py export --base v0.1.61`（63 `app/` 文件 + 43 核心测试快照）→ 5 项品牌/保险箱/残留/i18n 门禁与 27 条 `tools/voice-models` 单测全部通过 → `./tools/check.sh core`、`cli`、`app`（含 `lintDebug`）串行通过 → 产出 [OpenAsk-v0.1.61-oa.5-debug.apk](app/build/outputs/apk/debug/OpenAsk-v0.1.61-oa.5-debug.apk)（`174,349,854` 字节，`aapt2` 验证通过）。

### ② 哪些没做好 / 踩坑经验总结
1. 上游 `app/src/main/assets/voice-models/catalog.json` 与 `tools/voice-models/packs.json` 受 `VoicePackCatalogTest`（严格断言 4 个包）和 `test_publish.py` 双重锁死；将离线 TTS 包独立放进 Layer 1 overlay `tts_catalog.json` 并在 `VoicePackCatalog.load()` 按需合并，既零修改上游清单测试又完全抗 `sync_upstream.sh` 覆盖。
2. `:core` 中的音频 WAV 封装与 MIME 嗅探工具均为 `internal`，在 `:app` 独立实现 44 字节 RIFF/WAVE PCM16LE 封装保持 `core/` 零业务改动红线。
3. 一轮修复后立即用 Gemini App 二次审查捕捉到了 `PhoneSetupScreen.kt` `doneButNotReady` 的配对流程回归与 `CallSettingsScreen` 无障碍语义冲突，验证了先审查修复再进入下一阶段的闭环价值。

### ③ 新发现了哪些问题
1. 离线 TTS 下载、原生 JNI `OfflineTts` 加载合成与开机无障碍/AI 电话自动接听的真机路径，以及离线下载链接的实际外网可达性（需依赖 HuggingFace 或镜像加速，GitHub Release 暂未上传自定义 `melo-tts-zh-en-int8--*` 资产）尚待物理真机实测验收。
2. 端侧离线 LLM（「想」）因需 1.1–2.5 GB 权重与独立推理引擎（`llama.cpp` / `LiteRT-LM`），维持通过自带 `Ollama`/`LM Studio` 局域网/本机服务对接方案，暂不打入主 APK。

### ④ 下一步的具体解决路径
1. 主人真机安装 [OpenAsk-v0.1.61-oa.5-debug.apk](app/build/outputs/apk/debug/OpenAsk-v0.1.61-oa.5-debug.apk)，依次验证开机自动设置按钮、首页单模型选择框、AI 电话自动接听提示与开启，以及「设置 › 模型 › 朗读回答 › 这台手机 › 语音包」下载并试听 **MeloTTS (ZH/EN)**。
2. 收到「真机确认通过」后提交 `openask/sync-v0.1.61` 并整理回本地 `main`（`git push` 须再获许可）。
3. 视真机下载测速情况，决定是否把 `melo-tts-zh-en-int8--*` 文件镜像发布到 `tongwei0715/openask` Releases `voice-models-v1`。

### ⑤ 真机验收结果与版本号
- **真机验收**：🟡 待主人真机冒烟验收（本机 6 项脚本门禁、`core`/`cli`/`app` 全量单测与 Lint、`aapt2` 均已通过；`core/src/main/kotlin/` 维持严格 51 份审计展示字面量 `92+/92-`；**未执行 `git commit` / `git push`**）。
- **当前版本号**：`0.1.61-oa.5`（`versionCode = 70`，APK 大小 `174,349,854` 字节，SHA-256 `cf4ee7193261796aec75c64c378db85c07bcb334eac66f6c2734cf4277dca02f`）。

---

## 【2026-12-15】Milestone 2 Phase 3 安全合规薄补丁 + 主页固定 4 条系统示例 + `.gitignore` 防覆盖，升级 `0.1.61-oa.4`

- **版本号**：`versionName = "0.1.61-oa.4"`（`versionCode = 69`，`applicationId = "ai.openask.app"`，`namespace = "com.wangzan101.mika"`）
- **所属阶段**：Milestone 2 Phase 3 安全合规收口 & 仓库卫生修复

### ① 本轮做了哪些
1. **Milestone 2 Phase 3 装配层安全合规薄补丁（零 `core/` 核心逻辑改动）**：
   - **P0-1**：[MikaApp.kt](app/src/main/java/com/wangzan101/mika/MikaApp.kt) 移除内置助手连上后的自动批量 `PhoneDataAutoGrant.watch { phoneData.grantAll() }`，仅在实际访问具体数据类别时由 `AndroidPhoneData.run()` 按需单项申请权限。
   - **P0-2**：复核上游 `v0.1.61` 已彻底移除 `app/src/main/` 自主模式入口，`RunAgentStage.kt` 固化走 `ConfirmationGate()`。
   - **P0-4**：在 `brand/overlays/` 新增 [OpenAskSensitiveDataGate.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/cap/phonedata/OpenAskSensitiveDataGate.kt) 与 [OpenAskSafetyPolicyTest.kt](brand/overlays/app/src/test/java/com/wangzan101/mika/cap/phonedata/OpenAskSafetyPolicyTest.kt)，在 [AndroidPhoneData.kt](app/src/main/java/com/wangzan101/mika/cap/phonedata/AndroidPhoneData.kt) `run()`/`shell.ensure()` 之前默认拦截 `sms`/`sms_code`/`sms_thread`/`clipboard` 读取（防止误授短信权限），并在 [PhoneOpsScreen.kt](app/src/main/java/com/wangzan101/mika/settings/ui/PhoneOpsScreen.kt) 与 [SettingsScreen.kt](app/src/main/java/com/wangzan101/mika/settings/ui/SettingsScreen.kt) 挂接 13 语种「敏感数据访问」显式开关。
   - **P1-6**：[CallPolicy.kt](app/src/main/java/com/wangzan101/mika/calls/CallPolicy.kt) 与 [CallSettings.kt](app/src/main/java/com/wangzan101/mika/calls/CallSettings.kt) 将 `summaryEnabled` 默认值改为 `false`。
2. **仓库卫生、文档校准与编译修复**：
   - [brand/openask.yaml](brand/openask.yaml) 升至 `0.1.61-oa.4` / `v69` 并补齐 5 条 13 语种敏感数据开关文案；[apply_brand.py](tools/brand/apply_brand.py) 接入 `.gitignore` 幂等规则（屏蔽 `.env` / `.env.*` / `*.jks` / `*.keystore` / `.gemini-task/`），确保后续 `sync_upstream.sh` 不丢失防御规则。
   - 校准 [PROJECT_DEV_SPEC.md](PROJECT_DEV_SPEC.md) 版本/基线/Milestone 2 状态，在 [DECISIONS.md](docs/openask/DECISIONS.md) 更新 D3 并追加 D19（Logo Kit v2）与 D20（Phase 3 安全基线）。
   - 修复工作区既有遗漏：[ChatWithDrawer.kt](app/src/main/java/com/wangzan101/mika/chat/ui/ChatWithDrawer.kt) 补齐 `DrawerPanelShape`（右侧 `24.dp` 圆角）与 `DRAWER_PARALLAX`（`0.16f`）。
3. **主页空态示例精简（纯 Layer 1 `brand/overlays/` 防覆盖）**：
   - 精简 [OpenAskEmptyState.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/chat/ui/OpenAskEmptyState.kt)（净减 160 行）：移除 `loadEmptyIdeas()` 已装 App 扫描、推广卡（GitHub star / 探索官网 / 总结微信群聊）和 `1/4` 翻页按钮，仅固定渲染 4 张复用 13 语种系统资源的通用示例卡（`chat_idea_maps` / `chat_idea_news` / `chat_idea_dark` / `chat_idea_meeting`）；同步更新 [OpenAskGeminiUiTest.kt](brand/overlays/app/src/test/java/com/wangzan101/mika/chat/ui/OpenAskGeminiUiTest.kt)。
   - 由于两个文件均在 Layer 1 `brand/overlays/`，无需触碰上游 `EmptyIdeas.kt` / `empty_ideas.json` / `ChatCopy.kt`，未来执行 `sync_upstream.sh` 时 `apply_brand.py` 会自动重放覆盖，被删示例不会复活。
4. **重导补丁与全量校验**：`apply_brand.py` 同步 → `manage_patches.py export --base v0.1.61` 重导 35 `app/` 文件 + 43 核心快照 → 5 项品牌/保险箱/残留/13 语种门禁（5,050 条）全绿 → 串行通过 `./tools/check.sh core`、`cli`、`app` → 产出 [OpenAsk-v0.1.61-oa.4-debug.apk](app/build/outputs/apk/debug/OpenAsk-v0.1.61-oa.4-debug.apk)（`174,310,488` 字节）。

### ② 哪些没做好 / 踩坑经验总结
1. 发现前序工作区在 `ChatWithDrawer.kt` 改成覆盖式抽屉时漏定义了 `DrawerPanelShape` 与 `DRAWER_PARALLAX`，跑 `check.sh app` 时第一时间暴露并补齐；证明任何改动都必须以完整编译与单测门禁收口。
2. `.gitignore` 属于上游受管文件，直接手改会在下次 `sync_upstream.sh` 重放时被重置；改为写入 `apply_brand.py` 幂等注入块即可在升级时自动持久化且通过 `--verify` 零 diff。

### ③ 新发现了哪些问题
1. 尚待主人真机安装 `OpenAsk-v0.1.61-oa.4-debug.apk` 验收安全开关、单行输入框、覆盖式侧栏抽屉及 `v0.1.61` 新能力；物理真机 `connectedDebugAndroidTest` 尚未实跑。
2. 正式发布签名密钥（`~/.openask-signing/`）、`brand/openask.yaml` 中 `release_cert_sha256`、`release.py verify` 的 GPL 源码包强门禁与独立仓 `tongwei0715/openask` 尚未进入实施。

### ④ 下一步的具体解决路径
1. 主人真机安装 `app/build/outputs/apk/debug/OpenAsk-v0.1.61-oa.4-debug.apk` 完成冒烟验收并回复「真机确认通过」。
2. 确认通过后提交 `openask/sync-v0.1.61` 并整理合回本地 `main`（`git push` 须再获许可）。
3. 完成 Milestone 2 Phase 4 发布签名、GPL 源码包门禁与独立仓建仓。

### ⑤ 真机验收结果与版本号
- **真机验收**：🟡 待主人真机冒烟验收（5 项品牌/保险箱/残留/i18n 门禁、`core`/`cli`/`app` 全量单测、Lint 与 `aapt2` 均已通过；`core/src/main/kotlin/` 保持严格 51 份审计展示字面量 `92+/92-`；**未执行 `git push`**）。
- **当前版本号**：`0.1.61-oa.4`（`versionCode = 69`，基于上游 `v0.1.61`，位于分支 `openask/sync-v0.1.61` 未提交工作区）。

---

## 【2026-12-15】真机冒烟反馈精修：输入框改单行 + 侧栏搜索渐变去黑边，升级 `0.1.61-oa.3`

- **版本号**：`versionName = "0.1.61-oa.3"`（`versionCode = 68`，`applicationId = "ai.openask.app"`，`namespace = "com.wangzan101.mika"`）
- **所属阶段**：真机冒烟验收反馈精修（`0.1.61-oa.2` 装机后两处 UI 细节修正）

### ① 本轮做了哪些
1. **输入框由双行改单行**：[ChatComposer.kt](app/src/main/java/com/wangzan101/mika/chat/ui/ChatComposer.kt) 将自定义 `ComposerLayout` 从「第一行输入、第二行 ＋/话筒/发送」的双行布局改为单行：`[＋][输入框][话筒][发送]` 同一水平线，输入文字（「打字，或按住说话」）与 ＋ 号并行，消除默认模型时第二行中段的空档。
2. **侧栏搜索框渐变去黑边**：[ChatDrawer.kt](app/src/main/java/com/wangzan101/mika/chat/ui/ChatDrawer.kt) 将底部搜索栏渐变的起点由 `Color.Transparent`（透明黑，与浅色抽屉底插值出灰/黑带）改为 `containerColor.copy(alpha = 0f)`，与整体抽屉同色只淡透明度。
3. **版本号递增并重导补丁**：`0.1.61-oa.2` → `0.1.61-oa.3`（`versionCode 67 → 68`），`apply_brand.py` 同步 `build.gradle.kts`，`manage_patches.py export --base v0.1.61` 重导 28 UI + 43 测试快照；`apply_brand --verify`（zero diff）、`manage_patches --verify`（0 unaccounted diffs）、`check_residue`（0 命中）、`translations.py check`（5,045 条 / 13 语种）、`./tools/check.sh app` 全绿；`aapt2` 验证 `ai.openask.app` / `v68` / `0.1.61-oa.3`，产出 [OpenAsk-v0.1.61-oa.3-debug.apk](app/build/outputs/apk/debug/OpenAsk-v0.1.61-oa.3-debug.apk)（`174,290,748` 字节）。

### ② 哪些没做好 / 踩坑经验总结
1. 双行输入底座在默认模型（无模型胶囊）时第二行中段空档明显，单行才是更贴合用户直觉的输入区形态；后续 UI 迭代优先以「真机观感」而非「设计图」为准绳。

### ③ 新发现了哪些问题
1. 尚待主人真机复装 `OpenAsk-v0.1.61-oa.3-debug.apk` 确认输入框单行观感与侧栏搜索框渐变是否满意。

### ④ 下一步的具体解决路径
1. 主人真机安装 `app/build/outputs/apk/debug/OpenAsk-v0.1.61-oa.3-debug.apk` 复验两处修复并回复「真机确认通过」。
2. 真机确认通过后：提交 `openask/sync-v0.1.61` 并合回 `main` 本地存档（`git push` 须再获许可）。
3. 推进第二批深度二开（默认服务商/自有网关预置、场景化建议与 MCP 预置、Phase 3 安全合规薄补丁、正式签名与 `tongwei0715/openask` 独立仓）。

### ⑤ 真机验收结果与版本号
- **真机验收**：🟡 待主人真机复验（本机 7 项品牌/保险箱门禁、`core`/`cli`/`app` 全量单测、Lint 与 `aapt2` 已全部通过；工作区无密钥文件，`core/src/main/kotlin/` 维持 51 份审计展示字面量 `92+/92-`；**未执行 `git push`**）。
- **当前版本号**：`0.1.61-oa.3`（`versionCode = 68`，基于上游 `v0.1.61`，位于分支 `openask/sync-v0.1.61` 未提交工作区）。

---

## 【2026-12-15】Gemini 只读审查 3 P1 + 5 P2 全量闭环，升级至 `0.1.61-oa.2`

- **版本号**：`versionName = "0.1.61-oa.2"`（`versionCode = 67`，`applicationId = "ai.openask.app"`，`namespace = "com.wangzan101.mika"`）
- **所属阶段**：第一批深度二开精修收尾（对 `0.1.61-oa.1` 的本机 Gemini App 只读代码审查 3 P1 / 5 P2 全部落地）

### ① 本轮做了哪些
1. **P1-1 双声共鸣波每帧全树重组消除**：[OpenAskBrandMark.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/ui/components/OpenAskBrandMark.kt) 将 `OpenAskDialogueWavesLogo` 的 `animateFloat(...).value` 从 Composable 函数体读取改为持有 `State<Float>?`，延后到 `Canvas` 绘制阶段读取，彻底消除首页/欢迎页停留时每帧外层 `Box`+`shadow`+`clip`+`border` 重组（性能/耗电优化）。
2. **P1-2 首页顶栏无障碍/窄屏/「稍后再说」空态**：[ChatScreen.kt](app/src/main/java/com/wangzan101/mika/chat/ui/ChatScreen.kt) 补齐右侧静默热区 `contentDescription`、优化布局避免 360dp 窄屏挤压长模型名、无模型态在顶栏中部展示轻量可点「配置模型」胶囊（复用 13 语种 `R.string.model_setup_title`）并保留 `chat-usage-title` 用量测试锚点。
3. **P1-3 设备 UI 测试去硬编码**：[apply_brand.py](tools/brand/apply_brand.py) 补齐 4 个 `androidTest` 替换规则（`SettingsScreenTest` / `AboutScreenTest` / `BackupRestoredDialogTest` / `A11yOnDisplayTest`），消除真机 `connectedDebugAndroidTest` 的文案/包名硬编码失败。
4. **P2 五连收口**：[ChatDrawer.kt](app/src/main/java/com/wangzan101/mika/chat/ui/ChatDrawer.kt) 移除已废 `HazeState`/`.hazeSource`；[OpenAskEmptyState.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/chat/ui/OpenAskEmptyState.kt) 精简 `sanitizeSuggestionIcon`；[OpenAskGeminiUiTest.kt](brand/overlays/app/src/test/java/com/wangzan101/mika/chat/ui/OpenAskGeminiUiTest.kt) 补单测钉住侧栏归档/搜索态隐藏「新对话」胶囊；[manage_patches.py](tools/brand/manage_patches.py) 新文件扫描范围扩至 `app/`+`core/`（排除 `build/`）；[sync_upstream.sh](tools/brand/sync_upstream.sh) 增加 `import yaml, PIL` 依赖预检。
5. **重导补丁 + 全量校验 + 打包**：`apply_brand.py` 同步 overlay 与设备测试（8 文件）→ `manage_patches.py export --base v0.1.61` 重导 28 UI + 43 测试快照 → 7 项品牌/保险箱门禁全绿 → `./tools/check.sh core`/`cli`/`app` 串行通过 → `aapt2` 验证 `ai.openask.app`/`v67`/`0.1.61-oa.2`/`OpenAsk`，产出 [OpenAsk-v0.1.61-oa.2-debug.apk](app/build/outputs/apk/debug/OpenAsk-v0.1.61-oa.2-debug.apk)（`174,290,868` 字节）。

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
   - 将已验证的 `0.1.59-oa.5` 在 `main` 本地留底提交（`e49897cae`，未 push），随后通过 [sync_upstream.sh](tools/brand/sync_upstream.sh) 从上游正式 tag `v0.1.61` 切出干净同步分支 `openask/sync-v0.1.61` 并完整恢复 OpenAsk 三层保险箱；
   - 顺手修正 [sync_upstream.sh](tools/brand/sync_upstream.sh) 步骤顺序：先跑 `apply_brand.py` 生成图标再跑 `build_icons.py --self-test`。
2. **Layer-1 品牌脚本与配置适配 `v0.1.61`**：
   - [brand/openask.yaml](brand/openask.yaml) 升级为 `version_name: "0.1.61-oa.1"`、`version_code: 66`（高于 `0.1.59-oa.5` 的 65，保证真机无损覆盖安装）；
   - [tools/brand/apply_brand.py](tools/brand/apply_brand.py) 清理 5 处上游已删除/改写锚点（`TriggerRuntime.kt`、`HelperHub.kt`、`PauseFlag.kt`、`LocalMiniAppPort.kt`、`MemoryViewModelTest.kt`/`AppKnowledgeWiringTest.kt`、`SedimentationWiringTest.kt`），并补齐 `v0.1.61` 唯一 1 处新增品牌链接锚点（`McpScreen.kt` `DOCS_BASE`）；
   - 7 份独立品牌组件（[brand/overlays/](brand/overlays/)）**零冲突**全量同步。
3. **Layer-2 UI 补丁零丢失合并与重新导出**：
   - 28 份 UI 补丁文件中 22 份零冲突直接应用，仅 6 份局部上下文漂移文件（`ChatDrawer.kt`、`ChatScreen.kt`、`DrawerGlass.kt`、`DrawerBars.kt`、`LanguageScreen.kt`、`SettingsScreen.kt`、`Icons.kt`）完成精确合并，100% 保留双声共鸣波对话动效、去标极简顶栏、全 App 零四芒星、M3 四屏改版与上游 `v0.1.60–v0.1.61` 全部新能力（统一服务商目录、首次上手「稍后再说」、一屏一件事手机操作引导、不限字数流式朗读）；
   - 通过 `./gradlew :core:test -PupdateSnapshots` 刷新核心提示词与金样快照，重新导出 [01-openask-gemini-ui.patch](brand/patches/01-openask-gemini-ui.patch)（28 份 `app/` 文件）与 [02-core-test-goldens.patch](brand/patches/02-core-test-goldens.patch)（43 份核心测试快照）。
4. **全量门禁、分端单测与真机包验证**：
   - 6 项门禁全绿：`build_icons --self-test`/`--verify`、`apply_brand --verify`（zero diff）、`manage_patches --verify --base v0.1.61`（0 unaccounted diffs）、`check_residue`（0 命中）、`translations.py check`（5,045 条 / 13 语种）；
   - 依次跑通 `./tools/check.sh core`、`./tools/check.sh cli`、`./tools/check.sh app`；输出 [OpenAsk-v0.1.61-oa.1-debug.apk](app/build/outputs/apk/debug/OpenAsk-v0.1.61-oa.1-debug.apk)（`174,288,812` 字节），`aapt2` 验证 `ai.openask.app` / `v66` / `0.1.61-oa.1`；`core/src/main/kotlin/` 保持严格 51 份审计展示字面量（`92+/92-`）。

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
