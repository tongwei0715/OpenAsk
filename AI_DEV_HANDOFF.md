# AI_DEV_HANDOFF.md — OpenAsk 实时开发接力单（每次完工覆盖）

> 加载顺序与红线见 [AGENTS.md](AGENTS.md)；规范、四大 SOP 与剩余路线图见 [PROJECT_DEV_SPEC.md](PROJECT_DEV_SPEC.md)。

## 1. 当前状态快照（截至 2026-12-22）
- **当前门禁**：**🟢 `0.1.71-oa.1` 已完成 12 项自动化门禁与 D23 独立纯只读代码审查（0 P0、0 P1、3 P2），按主人方案 A 收口发布 GitHub Release 与 `openask.ai` 官网三通道直下**。
- **分支与基线**：当前分支 `openask/sync-v0.1.71`（基于上游正式 tag `v0.1.71` `d69f2d5296995c3ee759df6b49245870dd3e1858` 干净重放）；正式标签为 `v0.1.71-oa.1`，本地发布提交以 `v0.1.71-oa.1^{}` 的 peeled commit 为唯一事实源。
- **当前版本与身份**：`versionName = "0.1.71-oa.1"`、`versionCode = 74`、`applicationId = "ai.openask.app"`（保留 `namespace = "com.wangzan101.mika"`）。
- **上一版留底与回滚**：上一稳定版 `v0.1.68-oa.1` 留存于 `origin/openask/sync-v0.1.68`；更早基线 `v0.1.67-oa.1` 留存于 `origin/openask/sync-v0.1.67`，`v0.1.61-oa.6`（`e60816270`）留存于 `origin/openask/sync-v0.1.61`。回滚仅通过切换对应已留底分支/标签处理，严禁 `git reset --hard` 或 force push。
- **正式发布签名与产物**：
  - 签名证书位置：`/Users/stark-tw/.openask-signing/openask-release.p12`（仓库外，口令存 `/Users/stark-tw/.gradle/gradle.properties`）
  - 公钥证书 SHA-256：`11179c2388da43651208d883d56d51e0aa6ea47cda4ea54da03e7ec5823ee1f3`
  - **arm64 精简包（官网默认直链）**：[OpenAsk-v0.1.71-oa.1-arm64.apk](app/build/outputs/apk/release/OpenAsk-v0.1.71-oa.1-arm64.apk)（`165,626,393` 字节，SHA-256 `9804367ce2f2cd5385054eae6fd20a68d603dff191b3603d4de9475ded5e5d05`）
  - **通用全量包**：[OpenAsk-v0.1.71-oa.1.apk](app/build/outputs/apk/release/OpenAsk-v0.1.71-oa.1.apk)（`178,222,116` 字节，SHA-256 `43924f74abcfe45c47cdf85d4ad04990336ef5e625734a0990469adf66ee8041`）
- **远程仓库与官网**：`upstream` = `wangzan101/mika`（push `DISABLE`）；`origin` = `https://github.com/tongwei0715/OpenAsk.git`（GitHub Release `v0.1.71-oa.1`：`https://github.com/tongwei0715/OpenAsk/releases/tag/v0.1.71-oa.1`）；官网 `/Users/stark-tw/orca/openask-site` 经 `sync_site.py` 同步并部署至 Cloudflare Pages（`https://openask.ai` / `https://www.openask.ai`）。

## 2. 当前基线核心能力（`0.1.71-oa.1`）
- **上游 `v0.1.69–v0.1.71` 全量同步 + D20 安全收口**：接入 ChatGPT Skydive 实时虚拟屏操控（右上角 `⋯` 与空对话瓷白×深海钴胶囊双入口）、多段引用批注与左滑引用、银行/支付 App 关闭无障碍不重开、ChatGPT/OpenAI/xAI 提示词缓存修复、Android 16 息屏读屏与划掉后台不断开 MCP；**自主模式开关（`ApprovalStore`）在 OpenAsk 补丁层锁死默认 `false`（付款、打电话、卸载或清空 App 默认必先询问）**。
- **二开与门禁 100% 完好**：20 个 `brand/overlays/` 逐字节一致；`build_icons --self-test`、`apply_brand --verify`（zero diff）、`manage_patches --verify --base v0.1.71`（0 unaccounted diffs）、`check_residue --self-test` & `check_residue`（0 命中）、`translations.py check`（5,178 条 × 15 语系）、`:core:repoTest`、`./tools/check.sh core`/`cli`/`app`、`assembleRelease` 与 `release.py verify 0.1.71-oa.1` 全部通过；54 个 `core/src/main/kotlin/` 仅含注册展示字面量与允许常量（`114+/114-`）。
- **D23 独立审查 PASS**：`Gemini.app` 纯只读审查（`20261222-124635`）结论 **0 P0、0 P1、3 P2**，七条红线 7/7。3 个非阻断 P2 已登记待后续小版处理：① `OpenAskEmptyState.kt` Skydive「新」角标同会话返回即时消退（改 `mutableStateOf`）；② `MikaApp.kt`、`ApprovalControl.kt`、`DeviceAccessSettings.kt` 三处上游 KDoc 注释与实际默认 `false` 对齐；③ `PrefixStabilityTest.kt` 压缩步数断言对品牌名长度敏感。

## 3. 下一棒唯一按序动作
1. 主人使用 `openask.ai` 的 arm64 正式包覆盖安装并完成核心冒烟验收；**真机验收尚未进行，不得记为「真机确认通过」**。
2. 后续小版本（`0.1.71-oa.2`）按需处理上述 3 个 P2，并重跑全套门禁与 D23 复审。
3. 继续线下冷备份 `/Users/stark-tw/.openask-signing/openask-release.p12` 与 `/Users/stark-tw/.gradle/gradle.properties`；如需查上游状态运行 `python3 tools/release/auto_sync_upstream.py status`。
