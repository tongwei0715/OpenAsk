# AI_DEV_HANDOFF.md — OpenAsk 实时开发接力单（每次完工覆盖）

> 加载顺序与红线见 [AGENTS.md](AGENTS.md)；规范、四大 SOP 与剩余路线图见 [PROJECT_DEV_SPEC.md](PROJECT_DEV_SPEC.md)。

## 1. 当前状态快照（截至 2026-12-20）
- **当前门禁**：**🟢 `0.1.68-oa.1` 已完成 12 项自动化门禁与 D23 独立纯只读代码审查（0 P0、0 P1、5 P2），并按 D22 授权发布 GitHub Release 与 `openask.ai` 官网三通道直下**。
- **分支与基线**：当前分支 `openask/sync-v0.1.68`（基于上游正式 tag `v0.1.68` `48467477a2566993919a8fc3ed3ae71bc4ef658c` 干净重放）；正式标签为 `v0.1.68-oa.1`，本地发布提交以 `v0.1.68-oa.1^{}` 的 peeled commit 为唯一事实源，并与远端分支/标签核验一致。
- **当前版本与身份**：`versionName = "0.1.68-oa.1"`、`versionCode = 73`、`applicationId = "ai.openask.app"`（保留 `namespace = "com.wangzan101.mika"`）。
- **上一版留底与回滚**：上一稳定版 `v0.1.67-oa.1` 及 D22/D23 治理文档提交 `5eba9798a64c76476cf3c99147381e4555742579` 留存于 `origin/openask/sync-v0.1.67`；更早基线 `v0.1.61-oa.6`（`e60816270`）留存于 `origin/openask/sync-v0.1.61`。回滚仅通过切换对应已留底分支/标签处理，严禁 `git reset --hard` 或 force push。
- **正式发布签名与产物**：
  - 签名证书位置：`/Users/stark-tw/.openask-signing/openask-release.p12`（仓库外，口令存 `/Users/stark-tw/.gradle/gradle.properties`）
  - 公钥证书 SHA-256：`11179c2388da43651208d883d56d51e0aa6ea47cda4ea54da03e7ec5823ee1f3`
  - **arm64 精简包（官网默认直链）**：[OpenAsk-v0.1.68-oa.1-arm64.apk](app/build/outputs/apk/release/OpenAsk-v0.1.68-oa.1-arm64.apk)（`158,609,570` 字节，SHA-256 `9562395cef1a680779b23387e2ba130cc2f6d486d49ab53c4b174ad5360c01ee`）
  - **通用全量包**：[OpenAsk-v0.1.68-oa.1.apk](app/build/outputs/apk/release/OpenAsk-v0.1.68-oa.1.apk)（`171,209,389` 字节，SHA-256 `37be4dc41e1b26ddca3e72e19481d2fc1e8d4487837085c6ce1d42390011664e`）
- **远程仓库与官网**：`upstream` = `wangzan101/mika`（push `DISABLE`）；`origin` = `https://github.com/tongwei0715/OpenAsk.git`（GitHub Release `v0.1.68-oa.1`：`https://github.com/tongwei0715/OpenAsk/releases/tag/v0.1.68-oa.1`）；官网 `/Users/stark-tw/orca/openask-site` 经 `git pull --ff-only origin main` 后由 `sync_site.py` 同步并部署至 Cloudflare Pages（`https://openask.ai` / `https://www.openask.ai`）。

## 2. 当前基线核心能力（`0.1.68-oa.1`）
- **上游 `v0.1.68` 全量同步**：统一液态玻璃 UI、电脑连接通知精简、通话语言/凭据/失效模型/音频能力修复、手填模型与看图能力覆盖、兼容网关思考参数、前台任务进展与音频、并排安装配对隔离、「随时」计划与华为无线调试、MCP 独立令牌隔离及 15 语文案均已纳入。
- **全套发版验证通过**：`build_icons.py --verify`、`apply_brand.py --verify`、`manage_patches.py --verify --base v0.1.68`、`check_residue.py --self-test` & `check_residue`、`translations.py check`、`:core:repoTest`、`./tools/check.sh core`/`cli`/`app`、`./gradlew :app:assembleRelease` 与 `release.py verify 0.1.68-oa.1` 按序全部通过，双正式签名包校验一致。
- **D23 独立审查 PASS**：Gemini.app 纯只读审查与人工复核结论为 **0 P0、0 P1、5 P2**，七条红线 7/7；54 个 `core/src/main/kotlin` 文件仅含注册展示字面量及两个允许常量，`brand/overlays` 20/20 字节一致，01 补丁适配有效，临时目录已清理且审查前后 Git 状态一致。5 个 P2 已登记为后续项，本版未顺手修改源码：① `AdbPairingNameTest` 的 `-PdevInstall` 后缀边界；② `DrawerGlass` 未使用 `glass`/`hazeEffect`；③ `Surfaces.kt` 未使用 `Dp` import；④ `auto_sync_upstream.py` 的 `FORBIDDEN_STAGED_RE` 仅匹配根目录 `.env`（本次已额外人工核查嵌套路径与全部待提交范围）；⑤ `VoicePackCatalog` 宽泛 `runCatching` 与 `test_release` dummy 密码 fixture 命名。

## 3. 下一棒唯一按序动作
1. 主人使用 `openask.ai` arm64 正式包完成真机覆盖安装与核心冒烟验收；**真机验收尚未进行，不得记为「真机确认通过」**。
2. 将上述 5 个非阻断 P2 分版修复并重跑全套门禁与 D23 复审；不得在本已审查基线内顺手修代码。
3. 主人线下备份 `/Users/stark-tw/.openask-signing/openask-release.p12` 与 `/Users/stark-tw/.gradle/gradle.properties`；如需查看自动跟版状态，运行 `python3 tools/release/auto_sync_upstream.py status`。
