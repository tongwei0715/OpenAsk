# AI_DEV_HANDOFF.md — OpenAsk 实时开发接力单（每次完工覆盖）

> 加载顺序与红线见 [AGENTS.md](AGENTS.md)；规范、四大 SOP 与剩余路线图见 [PROJECT_DEV_SPEC.md](PROJECT_DEV_SPEC.md)。

## 1. 当前状态快照（截至 2026-12-17）
- **当前门禁**：**🟡 待主人确认上传 `0.1.61-oa.6` 至 GitHub 锁定基线**（已作废 `0.1.61-oa.7` 端侧重型离线试错代码并完整还原至 **`0.1.61-oa.6`** 纯净基线；并已落地 **D21 硬规则**：每次开启新版本前，上一个稳定版本必先提交并上传 GitHub 留底；**尚未 `git commit` 或 `git push`**）。
- **分支与基线**：当前分支 `openask/sync-v0.1.61`（基于上游正式 tag `v0.1.61` 未提交工作区）；`main` 本地保留 `e49897cae`（`0.1.59-oa.5` 留底提交）。
- **当前版本与身份**：`versionName = "0.1.61-oa.6"`、`versionCode = 71`、`applicationId = "ai.openask.app"`（保留 `namespace = "com.wangzan101.mika"`）。
- **已出测试包**：[OpenAsk-v0.1.61-oa.6-debug.apk](app/build/outputs/apk/debug/OpenAsk-v0.1.61-oa.6-debug.apk)（`174,684,822` 字节；SHA-256 `9051b1d3e8dd99df78de4df1ce602b644081a7d83e8516c5b5b25e436d40722e`；同 `app/build/outputs/apk/debug/app-debug.apk`；`aapt2` 已验 `ai.openask.app` / `versionCode='71'` / `versionName='0.1.61-oa.6'` / `application-label:'OpenAsk'`，已移除 `libllama_server.so`）。
- **远程仓库**：`upstream` = `wangzan101/mika`（push `DISABLE`）；`origin` = `https://github.com/tongwei0715/Mika.git`（GitHub 主页已更名为 `tongwei0715/OpenAsk`；Milestone 2 迁至独立非 fork 仓库 `tongwei0715/openask`）。

## 2. 当前基线核心能力（`0.1.61-oa.6`）
- **Stage 1 全仓审核修复 & 真机 3 大问题闭环**：开机引导「开始自动设置」修复、首页单模型胶囊、AI 电话自动接听前提引导、隐私开关与多行通知验证码红线拦截、离线 TTS 懒校验与异步安全释放。
- **Stage 2 Pro「OpenAsk 自进化中枢」**：[OpenAskEvolutionEngine.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/evolution/OpenAskEvolutionEngine.kt) 与 [OpenAskEvolutionScreen.kt](brand/overlays/app/src/main/java/com/wangzan101/mika/evolution/ui/OpenAskEvolutionScreen.kt)（Loop A 节奏防抖 / Loop B 自愈提示护栏 / Loop C 风险终审 / Loop D 高频快捷任务 + AI 深度诊断），维持 `oa.5` 轻量 [tts_catalog.json](brand/overlays/app/src/main/assets/voice-models/tts_catalog.json)（`MeloTTS (ZH/EN)`）与自带 `SenseVoice Small`。
- **版本上云防线（`D21`）**：[AGENTS.md](AGENTS.md)、[PROJECT_DEV_SPEC.md](PROJECT_DEV_SPEC.md) 与 [DECISIONS.md](docs/openask/DECISIONS.md) 已锁定「每开新版本前上一稳定版必传 GitHub」规则。
- **全量校验通过与零越界**：`build_icons --self-test`、`apply_brand --verify`（zero diff）、`manage_patches --verify --base v0.1.61`（0 unaccounted diffs：`68` app 文件 + `43` 核心快照）、`check_residue`（0 命中）、`translations.py check`（5,062 资源/13 语系）、`./tools/check.sh core`/`cli`/`app` 全部通过；`core/src/main/kotlin/` 维持 51 文件 `92+/92-`。

## 3. 下一棒唯一按序动作
1. **请主人确认上云存档 `0.1.61-oa.6`**：主人回复 **「确认上传 GitHub」** 后，立即做密钥清查、将当前纯净 `0.1.61-oa.6` 执行 `git commit` + `git tag v0.1.61-oa.6` 并 `git push origin openask/sync-v0.1.61 --tags` 上传至 GitHub 仓库锁定回退点。
2. 基于已上云的 `v0.1.61-oa.6` 基线，按主人新指令开启下一迭代（建议按 `D21` 在新分支或 `new-child` 子工作树施工，多端互不影响）。
3. 推进 Milestone 2 收尾（`~/.openask-signing/` 正式发布密钥 + `release.py verify` GPL 源码包强门禁 + `tongwei0715/openask` 独立仓）。
