# AI_DEV_HANDOFF.md — OpenAsk 实时开发接力单（每次完工覆盖）

> 加载顺序与红线见 [AGENTS.md](AGENTS.md)；规范、四大 SOP 与剩余路线图见 [PROJECT_DEV_SPEC.md](PROJECT_DEV_SPEC.md)。

## 1. 当前状态快照（截至 2026-12-19）
- **当前门禁**：**🟢 `0.1.67-oa.1` 已完成正式签名、全套验证、Git 提交打标上云、GitHub Release 发布与 `openask.ai` 官网三通道直下上线**。
- **分支与基线**：当前分支 `openask/sync-v0.1.67`（基于上游正式 tag `v0.1.67` `364f4f021` 干净重放），已打标签 `v0.1.67-oa.1` 并推送 `origin`；上一基线 `v0.1.61-oa.6`（`e60816270`）留存于 `origin/openask/sync-v0.1.61`。
- **当前版本与身份**：`versionName = "0.1.67-oa.1"`、`versionCode = 72`、`applicationId = "ai.openask.app"`（保留 `namespace = "com.wangzan101.mika"`）。
- **正式发布签名与产物**：
  - 签名证书位置：`/Users/stark-tw/.openask-signing/openask-release.p12`（仓库外，口令存 `/Users/stark-tw/.gradle/gradle.properties`）
  - 公钥证书 SHA-256：`11179c2388da43651208d883d56d51e0aa6ea47cda4ea54da03e7ec5823ee1f3`
  - **arm64 精简包（官网默认直链）**：[OpenAsk-v0.1.67-oa.1-arm64.apk](app/build/outputs/apk/release/OpenAsk-v0.1.67-oa.1-arm64.apk)（`158,568,610` 字节 / `151.2 MB`，SHA-256 `b0dc8d902919e2341848087b1742ef203511ac7f7b93c4249fdb0115cfbe138f`）
  - **通用全量包**：[OpenAsk-v0.1.67-oa.1.apk](app/build/outputs/apk/release/OpenAsk-v0.1.67-oa.1.apk)（`171,168,429` 字节 / `163.2 MB`，SHA-256 `25b79498a6d6533246bc51dba8f7e12b3354d95be50607c28c5bb7e1fc9b0a00`）
- **远程仓库与官网**：`upstream` = `wangzan101/mika`（push `DISABLE`）；`origin` = `https://github.com/tongwei0715/OpenAsk.git`（GitHub Releases `v0.1.67-oa.1`）；官网 `/Users/stark-tw/orca/openask-site` 已同步并部署至 Cloudflare Pages（`https://openask.ai` / `https://www.openask.ai`）。

## 2. 当前基线核心能力（`0.1.67-oa.1`）
- **上游 `v0.1.67` 全量同步 + 三轮审查闭环**：保留后台虚拟屏与「问这一屏」悬浮胶囊、五路端侧执行路由、默认安全门禁（`D20`）、Sherpa-ONNX 离线音色、Pro「自进化中枢」、15 语 UI 与 EdgeOne 优先的更新镜像源。
- **全套发版验证通过**：`build_icons --verify`、`apply_brand --verify`（zero diff）、`manage_patches --verify --base v0.1.67`（0 unaccounted diffs）、`check_residue --self-test` & `check_residue`（0 命中）、`translations.py check`（5,114 条 × 15 语系）、`tools/release` 单测（9/9）、`./tools/check.sh core`/`cli`/`app` 与 `release.py verify 0.1.67-oa.1` 全部通过。
- **官网连通性与自动跟版发版**：`openask.ai` 与 `www.openask.ai` 已全部完成 HTTPS 直达与三通道直链下载；已确立 **D22** 并部署 [auto_sync_upstream.py](tools/release/auto_sync_upstream.py) + 本机 Orca 6 小时零 Token 预检自动任务（`OpenAsk 上游自动同步与官网发版`），上游发新正式版后在全套门禁 100% 绿灯下自动同步构建、发 Release 并推送至 `openask.ai`。

## 3. 下一棒唯一按序动作
1. （常规上游发版已全自动闭环）后续如需人工触发或查看跟版状态，可运行 `python3 tools/release/auto_sync_upstream.py status`。
2. 主人线下备份 `/Users/stark-tw/.openask-signing/openask-release.p12` 与 `/Users/stark-tw/.gradle/gradle.properties` 防止重装或换机丢失升级签名能力。
3. 下一迭代（`0.1.67-oa.2`）待办候选：按需将 OpenSkydive 远程控电脑 `streamable-http` MCP 预设纳入 `app/src/main/assets/mcp/catalog.json`，并评估后续上游 sync。
