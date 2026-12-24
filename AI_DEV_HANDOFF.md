# AI_DEV_HANDOFF.md — OpenAsk 实时开发接力单（每次完工覆盖）

> 加载顺序与红线见 [AGENTS.md](AGENTS.md)；规范、四大 SOP 与剩余路线图见 [PROJECT_DEV_SPEC.md](PROJECT_DEV_SPEC.md)。

## 1. 当前状态快照（截至 2026-12-24）
- **当前门禁**：🟢 `0.1.72-oa.1`（`versionCode = 75`）已完成 12 项自动化门禁与 D23 两轮独立纯只读审查清零（0 P0 / 0 P1），正式发布至 GitHub Latest Release 与 `openask.ai` 三通道直下（`HEAD 200` 校验通过），6 小时自动同步任务已迁至独立工作区恢复启用；🟡 **主人手机真机验收尚未进行（严禁记为「真机确认通过」）**。
- **分支与基线**：当前分支 `openask/sync-v0.1.72`（基于上游 `v0.1.72` 干净 tag 重放）；正式发布标签 `v0.1.72-oa.1` 已推送 `origin`（以 `git rev-parse v0.1.72-oa.1^{commit}` 为准），两仓工作区保持 100% 干净。
- **当前版本与身份**：`versionName = "0.1.72-oa.1"`、`versionCode = 75`、`applicationId = "ai.openask.app"`（保留 `namespace = "com.wangzan101.mika"`）。
- **上一版留底与回滚**：当前稳定标签 `v0.1.72-oa.1`（`origin/openask/sync-v0.1.72`）；上一稳定版 `v0.1.71-oa.1`（`966c91305`）留存于 `origin/openask/sync-v0.1.71`，`v0.1.68-oa.1` 留存于 `origin/openask/sync-v0.1.68`，`v0.1.67-oa.1` 留存于 `origin/openask/sync-v0.1.67`，`v0.1.61-oa.6`（`e60816270`）留存于 `origin/openask/sync-v0.1.61`。回滚仅通过切换对应分支/标签，严禁 `git reset --hard` 或 force push。
- **正式发布签名与产物**：
  - 签名证书位置：`/Users/stark-tw/.openask-signing/openask-release.p12`（仓库外，口令存 `/Users/stark-tw/.gradle/gradle.properties`）
  - 公钥证书 SHA-256：`11179c2388da43651208d883d56d51e0aa6ea47cda4ea54da03e7ec5823ee1f3`
  - **arm64 精简包（官网默认直链）**：[OpenAsk-v0.1.72-oa.1-arm64.apk](app/build/outputs/apk/release/OpenAsk-v0.1.72-oa.1-arm64.apk)（`166,240,905` 字节，SHA-256 `977f06dc429726e11c2698ff330ac931d7176e61e4cd865f9b17a3c44655a64b`）
  - **通用全量包**：[OpenAsk-v0.1.72-oa.1.apk](app/build/outputs/apk/release/OpenAsk-v0.1.72-oa.1.apk)（`178,836,628` 字节，SHA-256 `7154da20ce3299dfa2d9c9737388c818a84315c1d450d8474f6c1b43d988d7f6`）
- **远程仓库、官网与自动跟版定时任务**：
  - `upstream` = `wangzan101/mika`（push `DISABLE`）；`origin` = `https://github.com/tongwei0715/OpenAsk.git`（Latest Release `v0.1.72-oa.1`：`https://github.com/tongwei0715/OpenAsk/releases/tag/v0.1.72-oa.1`）；官网 `/Users/stark-tw/orca/openask-site` `main` 已上线 `https://openask.ai` / `https://www.openask.ai`。
  - Orca 定时任务：`9633f038-fb83-4c80-896b-994bd1179cf6`（`OpenAsk 上游自动同步与官网发版`，`0 */6 * * *` `Asia/Shanghai`，无 `bot` 挂载，直绑独立工作区 `a436feef-88c0-4c4d-ada9-a09cc70f470f::/Users/stark-tw/orca/mika`，`enabled = true`，旧 `bot:stark` 任务 `57336abc` 已移除）。

## 2. 当前基线核心能力与待决观察项
- **当前基线（`0.1.72-oa.1`）**：在 `0.1.71-oa.1` 基础上同步上游 `v0.1.72` 按需朗读（含聊天顶栏 tonal「停止朗读」胶囊与单对话自动朗读开关）、Google Gemini Live 实时通话、自定义加密 HTTP 请求头（支持 `{{apiKey}}`）、生图/视频模型列表直选及 Skydive 无麦 OOM 修复；清零 `readme_buttons.py` / `apply_brand.py` 红线 4 单一事实源硬编码与深色按钮 `#5B82FF` 色值；**自主模式开关（`ApprovalStore`）在 OpenAsk 补丁层锁死默认 `false`（付款、打电话、卸载或清空 App 默认必先询问），敏感数据读取（`OpenAskSensitiveDataGate`）默认关闭**。
- **非阻断 P2 备忘**：① `ChatScreen.kt:513` `label` 为空串时回退 `globalLabel`；② `check_residue.py` 扩展扫描 `AndroidManifest.xml`；③ 语音通话与 `ReadAloudService` 并发联动停播；④ `docs/media/openask/{architecture,hero}-*-dark.svg` 静态资产 `#5B8CFF` 与 `#5B82FF` 统一；⑤ 历史项（`OpenAskEmptyState.kt` Skydive 角标 `mutableStateOf`、3 处上游 KDoc 注释、`PrefixStabilityTest` 步数断言、官网 `app.js` 断网兜底常量 `"v0.1.68-oa.1"`）。

## 3. 下一棒唯一按序动作
1. **主人真机冒烟与密钥冷备**：从 `https://openask.ai/` 下载覆盖安装 `OpenAsk-v0.1.72-oa.1-arm64.apk`，实测按需朗读/停止朗读胶囊、Gemini Live 通话、Skydive 操控、默认询问确认弹窗与离线 TTS；继续线下冷备份 `~/.openask-signing/openask-release.p12` 与 `~/.gradle/gradle.properties`。
2. **可选打通本机 `Gemini.app` 直连父目录**：运行一次 `/Users/stark-tw/.local/share/geminidock/gemini-app-run connect-folder --dir /Users/stark-tw/orca`，消除 `/互审` 临时目录未预连（`exit 13`）降级。
3. **后续日常跟版或自研迭代**：每 6 小时由独立定时任务 `9633f038-fb83-4c80-896b-994bd1179cf6` 零额度巡检上游新正式版；如需收口上述 P2 或开发新功能，基于 `v0.1.72-oa.1` 干净基线另开分支或 `new-child` 子工作树施工。
