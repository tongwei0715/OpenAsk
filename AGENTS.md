# AGENTS.md — OpenAsk AI Agent 入口与协作红线

> **定位**：全仓唯一自动入口，**只放强制加载顺序、触发指令路由、不可违反的红线与文档地图**。进度与版本号看 [AI_DEV_HANDOFF.md](AI_DEV_HANDOFF.md)，工程规范与 SOP 看 [PROJECT_DEV_SPEC.md](PROJECT_DEV_SPEC.md)。

---

## 1. 强制自动加载顺序（每次新开对话 / 换号 / 换 Agent 必读）

1. [AGENTS.md](AGENTS.md)（本文件：红线与文档路由）
2. [AI_DEV_HANDOFF.md](AI_DEV_HANDOFF.md)（当前分支、版本号、产物与唯一待办动作）
3. [PROJECT_DEV_SPEC.md](PROJECT_DEV_SPEC.md)（品牌与 UI 规范、二开隔离架构、标准化 SOP、剩余路线图）
4. [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md) **最新一条记录**（踩坑沉淀与验收记录）
5. 按需深读：[docs/openask/DECISIONS.md](docs/openask/DECISIONS.md)（已拍板决策 D1–D23）与 [docs/openask/research/openask-safety-compliance-report.md](docs/openask/research/openask-safety-compliance-report.md)（Phase 3 安全补丁与 Phase 5 隐私声明依据）

---

## 2. 日常触发指令路由（已沉淀为标准 SOP）

- 用户说 **「开工 / 换号 / 接力 / 按开工流程走」**：直接执行 [PROJECT_DEV_SPEC.md](PROJECT_DEV_SPEC.md) **§三.1 每日开工与接力 SOP**。
- 用户说 **「完工 / 收尾 / 切号 / 按完工流程走」**：直接执行 [PROJECT_DEV_SPEC.md](PROJECT_DEV_SPEC.md) **§三.3 每日完工与真机验收门禁 SOP**。
- 每次改动代码前先用通俗中文对齐目标与修改清单；每完成一个阶段，结尾必须给出 **「✅ 已完成」** 与 **「🚦 状态判断」**。

---

## 3. 7 条不可违反的红线

1. **上游只读、禁止 merge**：`upstream`（`wangzan101/mika`）push URL 已设为 `DISABLE`。禁止 `git merge upstream/*`，升级只能走 `tools/brand/sync_upstream.sh <tag>` 干净 tag 重放。
2. **绝不修改上游核心业务逻辑**：禁止重改 `core/` 等核心逻辑源码；`core/src/main/kotlin/` 仅允许保留由 [apply_brand.py](tools/brand/apply_brand.py) 注册的经审计纯展示字面量及 `NoticeFilter.SELF_PREFIX` / `PersonaPrompt.DEFAULT_NICKNAME`。
3. **保留内部协议与兼容标识**：严禁改动 `namespace = "com.wangzan101.mika"`、组件类名、`mika_*` 工具名与 `tool_mika_*` 资源键、沙箱 `mika` CLI 与 `/opt/mika/skills`、`*.mika.local`、miniapp `mika.*`、`com.mika.*` 插件 ID、`companions/mika*`、通知渠道 ID、`ACTION_*` 常量与 Log Tag。（手机公共导出目录已按 D15 统一换为 `*/OpenAsk`。）
4. **单一事实源 + Fail Loud**：品牌参数只来自 [brand/openask.yaml](brand/openask.yaml) 与 `brand/assets/`，脚本内禁止硬编码品牌词；任何检查或脚本严禁使用 `|| true` 吞错，锚点漂移必须显式报错停机。
5. **版本基线上云锁、新版必审清零与自动跟版例外（D21–D23）**：**每次开启新版本（如 `oa.N+1`）改动代码前，必须先将上一个稳定版本（如 `oa.N`）通过密钥与安全门禁清查、完成 `git commit` + `git tag v<版本>` 并推送至自有 GitHub 仓库（严禁推 `upstream`）**，确保试错异常可拉回干净基线；**每次制作新版本完成并通过自动化校验后、执行 `git commit` / `git tag` / `git push` 上传推送前，必须先执行独立 100% 纯只读代码审查（D23，`/互审` 优先调 `Gemini.app`，锁屏降级独立只读子代理），将检出问题全部修复并复验清零**；新增自研二开版本未经主人明确回复「真机确认通过」前严禁提前推送；**例外（D22）**：由 `tools/release/auto_sync_upstream.py` 与本机定时任务触发的**常规上游正式 Tag 同步**，在全套自动化门禁 **+ D23 独立纯只读代码审查清零 100% 绿灯**且未触碰许可证/核心红线时允许自动推包与部署 `openask.ai`（任一门禁报错或代码审查检出未消解 `P0/P1` 隐患即熔断停机并告警）；严禁擅自 `git reset --hard`、`git push -f` 或未经允许大范围删文件。
6. **密钥严禁入库**：签名密钥库放仓库外 `~/.openask-signing/`，口令写 `~/.gradle/gradle.properties`，`.env`、`*.jks`、`*.keystore` 等绝不进 Git；上游 `app/signing/mika.lineage` 保持移除。
7. **校验铁律**：不要在同一条 `./gradlew` 命令中混跑 `:core:test` 与 `:app:testDebugUnitTest`（会触发 Gradle Daemon 堆溢出），必须依次执行 `./tools/check.sh core`、`cli`、`app`。

---

## 4. 标准化文档地图（全仓精简为 6 份，各司其职零重叠）

| 文档 | 唯一职责 | 更新时机 |
|---|---|---|
| [AGENTS.md](AGENTS.md) | 入口路由、触发指令映射、7 条红线（**不写动态进度与版本号**） | 仅规则迭代时修订 |
| [AI_DEV_HANDOFF.md](AI_DEV_HANDOFF.md) | 动态接力单：当前分支、版本号、产物路径、待决门禁、下一步 1-2-3 动作 | 每次完工**覆盖更新** |
| [PROJECT_DEV_SPEC.md](PROJECT_DEV_SPEC.md) | 工程主手册：品牌四件套、二开分级边界、打包/校验/收尾/升级 4 大 SOP、Milestone 2–3 路线图 | 规范/SOP/路线变化时更新 |
| [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md) | 每次开发完工 5 栏流水与踩坑沉淀（超 10 条归档到 `docs/openask/archive/`） | 每次完工**顶部追加** |
| [docs/openask/DECISIONS.md](docs/openask/DECISIONS.md) | 已拍板产品/架构决策台账（D1–D23） | 新决策拍板时追加 |
| [docs/openask/research/openask-safety-compliance-report.md](docs/openask/research/openask-safety-compliance-report.md) | 安全开关与高权限实证基线（供 Milestone 2 Patch 与隐私声明对照） | 仅只读参考 |
