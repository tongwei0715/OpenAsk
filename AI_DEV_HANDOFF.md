# AI_DEV_HANDOFF.md — OpenAsk 实时开发接力单（每次完工覆盖）

> 加载顺序与红线见 [AGENTS.md](AGENTS.md)；规范、四大 SOP 与剩余路线图见 [PROJECT_DEV_SPEC.md](PROJECT_DEV_SPEC.md)。

## 1. 当前状态快照（截至 2026-12-24）
- **当前门禁**：🟢 `0.1.71-oa.1`（`versionCode = 74`）已完成 12 项自动化门禁与 D23 独立纯只读审查（0 P0 / 0 P1），正式发布至 GitHub Latest Release 与 `openask.ai` 三通道直下（`HEAD 200` 校验通过）；🟡 **上游 `v0.1.72` 已发布（`needs_sync = true`），待新窗口同步升级为 `0.1.72-oa.1`（`versionCode = 75`），且主人真机验收尚未进行**。
- **分支与基线**：当前分支 `openask/sync-v0.1.71`（基于上游 `v0.1.71` `d69f2d5296995c3ee759df6b49245870dd3e1858` 干净重放）；正式发布标签 `v0.1.71-oa.1` 锁定在 `966c91305`，其后分支已合入 `sync_site.py` 瑞士极简官网锚点适配（`6d8a965ca`）、双主题 GitHub README/零残留 overlays 固化（`3d6b7e094`、`89ea7f47d`）及本次完工交接文档更新，两仓工作区保持 100% 干净。
- **当前版本与身份**：`versionName = "0.1.71-oa.1"`、`versionCode = 74`、`applicationId = "ai.openask.app"`（保留 `namespace = "com.wangzan101.mika"`）。
- **上一版留底与回滚**：当前稳定标签 `v0.1.71-oa.1`（`966c91305`）；上一稳定版 `v0.1.68-oa.1` 留存于 `origin/openask/sync-v0.1.68`，`v0.1.67-oa.1` 留存于 `origin/openask/sync-v0.1.67`，`v0.1.61-oa.6`（`e60816270`）留存于 `origin/openask/sync-v0.1.61`。回滚仅通过切换对应分支/标签，严禁 `git reset --hard` 或 force push。
- **正式发布签名与产物**：
  - 签名证书位置：`/Users/stark-tw/.openask-signing/openask-release.p12`（仓库外，口令存 `/Users/stark-tw/.gradle/gradle.properties`）
  - 公钥证书 SHA-256：`11179c2388da43651208d883d56d51e0aa6ea47cda4ea54da03e7ec5823ee1f3`
  - **arm64 精简包（官网默认直链）**：[OpenAsk-v0.1.71-oa.1-arm64.apk](app/build/outputs/apk/release/OpenAsk-v0.1.71-oa.1-arm64.apk)（`165,626,393` 字节，SHA-256 `9804367ce2f2cd5385054eae6fd20a68d603dff191b3603d4de9475ded5e5d05`）
  - **通用全量包**：[OpenAsk-v0.1.71-oa.1.apk](app/build/outputs/apk/release/OpenAsk-v0.1.71-oa.1.apk)（`178,222,116` 字节，SHA-256 `43924f74abcfe45c47cdf85d4ad04990336ef5e625734a0990469adf66ee8041`）
- **远程仓库与官网**：`upstream` = `wangzan101/mika`（push `DISABLE`）；`origin` = `https://github.com/tongwei0715/OpenAsk.git`（Latest Release `v0.1.71-oa.1`：`https://github.com/tongwei0715/OpenAsk/releases/tag/v0.1.71-oa.1`）；官网 `/Users/stark-tw/orca/openask-site` `main`（`7c42b4d`）已上线 `https://openask.ai` / `https://www.openask.ai`。

## 2. 当前基线核心能力与待决观察项
- **当前基线（`0.1.71-oa.1`）**：已同步 ChatGPT Skydive 实时虚拟屏操控（右上角 `⋯` 与空态瓷白×深海钴胶囊双入口）、多段引用与左滑引用、银行/支付 App 关闭无障碍不重开、双主题 GitHub README 与零残留 overlays、`sync_site.py` 瑞士极简新版官网锚点契约；**自主模式开关（`ApprovalStore`）在 OpenAsk 补丁层锁死默认 `false`（付款、打电话、卸载或清空 App 默认必先询问）**。
- **定时自动跟版卡点**：Orca Automation `57336abc-212a-423a-8a4d-efc52419b7fd`（`OpenAsk 上游自动同步与官网发版`，`0 */6 * * *`）近 5 轮（`runs 18–22`）已检测到 `v0.1.72`，但因挂载在 `bot:stark` 工作区触发 `Orca 拒绝派工（consumer_fenced）` 未能执行同步（两仓未改动，每轮空耗约 10w–21w Codex Token）。
- **历史非阻断 P2 备忘**：① `OpenAskEmptyState.kt` Skydive「新」角标同会话返回即时刷新（改 `mutableStateOf`）；② `MikaApp.kt`、`ApprovalControl.kt`、`DeviceAccessSettings.kt` 三处上游 KDoc 注释与实际默认 `false` 对齐；③ `PrefixStabilityTest.kt` 压缩步数断言对品牌词长度敏感；④ 官网 `openask-site/site/app.js` 极端断网兜底常量 `"v0.1.68-oa.1"` 与切回 pending 时的属性清理细节。

## 3. 下一棒唯一按序动作
1. **同步上游 `v0.1.72` → `0.1.72-oa.1`（`versionCode = 75`）**：在干净基线上按 [PROJECT_DEV_SPEC.md](PROJECT_DEV_SPEC.md) §3.4 执行 `python3 tools/release/auto_sync_upstream.py sync --tag v0.1.72`（按需顺手收口上述 P2），依次跑通 12 项门禁 + D23 独立纯只读代码审查清零后发布并同步 `openask.ai`。
2. **修复 6 小时自动同步派工熔断**：将 Orca 定时任务 `57336abc-212a-423a-8a4d-efc52419b7fd` 从 `bot:stark` 工作区迁移绑定至独立 `mika` 工作区直接运行，消除 `consumer_fenced` 空耗额度。
3. **主人真机冒烟与密钥冷备**：从 `https://openask.ai/` 覆盖安装最新 arm64 正式包完成核心链路真机验收（**真机验收尚未进行，不得记为「真机确认通过」**）；继续线下冷备份 `~/.openask-signing/openask-release.p12` 与 `~/.gradle/gradle.properties`。
