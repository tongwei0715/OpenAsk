# OpenAsk 二开决策记录

> 状态说明：**已定** = 主人已确认或由硬性要求推导；**待定** = 必须主人拍板，Agent 不得自行决定。
> 每条决策一行结论 + 理由。新增决策请追加到「已定」并注明日期。

## 已定（2026-12-13）

| # | 决策 | 理由 |
|---|---|---|
| D1 | 选 **Mika**（`wangzan101/mika`）作为二开基座，不选 OpenMinis | Apache-2.0 可换品牌再分发；上游活跃（每 2–3 天发版）且接受 PR；OpenMinis 为 GPLv3 且镜像仓库不收 PR |
| D2 | 首版**纯换壳**：不加自研功能，只换品牌/标识/外链/更新/签名 | 先跑通链路，降低与上游冲突面 |
| D3 | 基线锁定上游**正式 tag**（原 `v0.1.59`，现已按 SOP 重放同步至 `v0.1.61`），`main` 不设 tracking | 防止误 `git pull` 混入未审计提交 |
| D4 | `upstream` 只读、push 设为 `DISABLE`；**禁止 merge upstream** | 上游更新不得覆盖二开 |
| D5 | 换壳用「品牌配置 + 幂等脚本」生成，不手改源码树；必须改核心的地方集中成极薄 patch | 预期文本合并冲突为 0；冲突只来自脚本锚点漂移与上游新增文案，且要显式失败 |
| D6 | 保留 `namespace = "com.wangzan101.mika"`，只改 `applicationId` 为 `ai.openask.app` | 避开 3,000+ 文件包名重构；Manifest 中 `${applicationId}` authorities/affinity 自动重算 |
| D7 | 内部标识全部保留不改（`mika_*` 工具名、沙箱 `mika` 命令、`app.mika.local`、`mika.*` bridge、插件 ID `com.mika.*`、通知渠道 ID 等；注：手机公共导出目录已由 D15 统一改版为 `*/OpenAsk`） | 改名会破坏 CLI/MCP 协议、已装插件、用户技能与系统通知渠道设置 |
| D8 | 换 `applicationId` + 自有新签名 ⇒ OpenAsk 是**全新独立应用** | 不能覆盖升级官方 Mika，也不继承其数据与系统授权；需在官网/首启说明 |
| D9 | 保留 Apache-2.0 `LICENSE` / `NOTICE` / 第三方许可页，注明「基于 Mika 修改」；GPL 运行时源码包改名 `openask-<版本>-gpl-sources.tar.gz` 并纳入发版校验 | Apache-2.0 不授予商标权；GPL 源码义务必须随版履行 |
| D10 | 跟上游节奏建议「锁 tag，每 1–2 周升级」；每次升级走固定 SOP + 独立核对 | 上游每 2–3 天发版，逐次跟进成本高 |
| D11 | 官网 `openask.ai` 重做为 OpenAsk 产品站 + 文档 + 签名 APK 下载（含国内可用镜像）+ 与实际外连一致的隐私/高权限说明 | 域名已有，分发与合规说明必须自有 |

## 已定（2026-12-14，`/grill-me` 逐项拍板）

| # | 决策 | 理由 |
|---|---|---|
| D12 | **首版目标定位为公开分发**（挂到 `openask.ai` 给公众下载）；拆两里程碑交付：Milestone 1 完成彻底换壳引擎 + 更新/语音源切换 + 残留门禁 + 全套单测与 `0.1.59-oa.1` 测试包；Milestone 2 补齐 Phase 3 装配层薄安全补丁、一键同步脚本、发布签名与 `tongwei0715/openask` 正式发布 | 先把零侵入换壳与资产底座跑绿，再叠加合规安全补丁与正式签名，不留上游尾巴 |
| D13 | **正式 GitHub 仓库新建独立非 fork 仓库 `tongwei0715/openask`**（更新链接、Releases API、Issue 与语音模型目录全部指向它）；真机实测前**严禁 `git push`** | 主页干净无 `forked from` 标识，独立 Releases 与 Actions 配额 |
| D14 | **关于页品牌露出**：隐藏原版个人微信二维码和 X 行（保留配置开关，后续在 `brand/openask.yaml` 填入即可开启），新增「官网 `openask.ai`」，保留反馈/源代码/使用指南，底部署名 `OpenAsk · openask.ai · © 2026`；清除原作者个人 `wechat_qr.jpg` | 彻底移除原作者个人联系渠道，同时保持 `brand/openask.yaml` 可配置扩展 |
| D15 | **极致去 Mika 边界（零核心逻辑改动）**：保留 `namespace`、组件类名、`mika_*` 工具名与 `tool_mika_*` 资源键、沙箱 `mika` CLI、`.mika.local`、miniapp `mika.*`、`com.mika.*` 插件 ID、通知渠道 ID、`ACTION_*` 与 Log tag；由 `apply_brand.py` 脚本自动将 13 语种界面文案、提示词/技能自称、手机公共目录（`Music/OpenAsk` 等）、`app/` 与 `core/` 中的纯用户可见展示文案常量及 `NoticeFilter.SELF_PREFIX` / `PersonaPrompt.DEFAULT_NICKNAME` 全部替换为 OpenAsk | 在不修改任何 `core/` 业务逻辑、不破坏同步上游能力的前提下做到用户可见层面彻底去 Mika |
| D16 | **安全收口与高权限策略**：所有能力保留功能完整性，通过 `app/` 装配层极薄补丁收口高危默认项（Milestone 1 先切断上游自更新、`AutomaticUpdates` 默认关、13 语种诚实改写 `about_data_note`；Milestone 2 补齐取消 helper 自动全量授权、UI 隐藏无确认闸「自主模式」、通话摘要默认关与敏感数据开关） | 既能满足公开分发合规底线，又保留完整能力且不触碰 `core/` 核心逻辑 |
| D17 | **施工顺序**：Phase 1–4 优先完成 OpenAsk Android App 换壳与真机验收；`openask.ai` 官网整体替换为 App 官网（搜索留子路径）延后到 App 验收后的 Phase 5；Milestone 1 暂不动上游 `README.md` 与 `docs/readme/` 以保持 `ReadmeTranslationsTest` 通过 | 聚焦单条主线，先跑通 App 换壳与真机验收 |
| D18 | **终版 Logo 与 6 份标准化协作文档体系**（2026-12-14）：视觉资产原定稿为 `openask-logo-final.zip`（已被 D19 升级替代）；同时淘汰零散旧文档（`mika*.md`、`PLAN.md`、`openask-rebrand-audit-report.md`），统一收敛为 `AGENTS.md` / `AI_DEV_HANDOFF.md` / `PROJECT_DEV_SPEC.md` / `DEVELOPMENT_LOG.md` / `DECISIONS.md` / 安全合规调研 6 份文档与 4 套标准 SOP | 消除多文档状态冲突、冗余和过期锚点，确保换号与多 Agent 零摩擦接力 |

## 已定（2026-12-15，视觉升级与 Milestone 2 安全收口）

| # | 决策 | 理由 |
|---|---|---|
| D19 | **视觉资产升级为 OpenAsk Logo Kit v2（双声共鸣波 / Reciprocal Dialogue Waves）**：白底 `#FFFFFF` + 国际钴蓝 `#1B3FE4`（4 条等粗圆头对向圆弧、180° 旋转对称、零渐变），应用内采用瓷白 × 深海钴色板并全 App 根除四芒星 | 替代 D18 早期黑底图标方案，大幅提升桌面识别度、状态栏 24dp 反白清晰度与全 App 视觉一致性 |
| D20 | **Milestone 2 Phase 3 装配层安全合规基线**：① 取消助手连上即批量 `grantAll()`，仅按需单项申请；② 短信/验证码与剪贴板工具读取默认关闭（在 `shell.ensure` 前拦截），在「设置 › 手机操作」提供用户显式开关与撤权入口；③ AI 通话摘要 `summaryEnabled` 默认改为 `false`；④ 核实自主模式已在上游 `v0.1.61` 移除；⑤ `reviewFinalAnswer` 评估后暂维持 `false`（避免无 UI 开关下翻倍模型延迟与费用） | 在零修改 `core/` 核心业务逻辑的前提下闭环公开分发前高权限合规风险，且不破坏上游同步与既有核心测试契约 |

## 已定（2026-12-17，版本基线上云防线与端侧重型离线试错回退）

| # | 决策 | 理由 |
|---|---|---|
| D21 | **建立「每开新版本前上一稳定版必传 GitHub」硬规则，并将 `0.1.61-oa.7` 端侧重型离线试错作废、完整还原至 `0.1.61-oa.6` 纯净基线** | `0.1.61-oa.7` 端侧 GGUF 与 Kokoro 实测体验不达标；此前多版未提交叠在同一工作区增加了回退成本。规定每次开启新版本前先把上一稳定版完成 `commit` + `tag` 并上传至自有 GitHub（`origin`），后续任何试错不理想均可直接从仓库拉回干净基线 |

## 已定（2026-12-19，上游新版本全自动同步、新版必审清零与官网发版流水线）

| # | 决策 | 理由 |
|---|---|---|
| D22 | **常规上游正式 Release（`vX.Y.Z`，不含 draft/prerelease）走全自动跟版同步与前端推送流水线（6 小时零 Token 预检 + 100% 门禁绿灯放行 + 失败熔断）** | 上游迭代频繁且本机已具备外置正式签名密钥（`~/.openask-signing/`）、`sync_upstream.sh`、`release.py`、`sync_site.py` 与 Cloudflare Pages 部署凭据。通过 `tools/release/auto_sync_upstream.py` 配合 Orca Automation（`0 */6 * * *`，`--precheck` 无新版不耗额度），**仅当品牌防覆盖、残留扫描、15 语校验、`:core:repoTest`、`core`/`cli`/`app` 全端检查、正式签名、`release.py verify` 与 D23 独立纯只读代码审查清零全部 100% 绿灯时**自动发版至 GitHub Releases 与 `openask.ai`；遇任何冲突、测试失败、代码审查检出未消解 `P0/P1` 隐患或协议/许可证/高危权限变动立即熔断停留在隔离分支并告警。新增自研二开功能仍严格执行 D21 人工真机确认 |
| D23 | **强制「每次新版本制作完成后、上传推送前必做独立代码审查（`/互审`）且问题修复复验清零」硬门禁** | 仅靠编译、单测与品牌门禁可能漏掉状态机边界、权限死角或补丁合并回归。规定无论是自研二开新版本（`oa.N+1`）还是常规上游跟版新版本（`<X.Y.Z>-oa.1`），在跑通自动化校验后、执行 `git commit` / `git tag` / `git push` / 发 Release 上传推送前，**必须先执行 100% 纯只读独立代码审查（优先调 `Gemini.app` `gemini-app-run` + `/Users/stark-tw/orca/.gemini-review-tmp/mika`，锁屏自动降级独立只读子代理）**；所有真实问题必须修复并重跑全套校验与复审清零后才允许上传推送 |

## 明确**不做**（除非主人另行指示）

- 不向 `upstream` 推送、不提 PR 到上游仓库。
- 不改上游 `docs/`、`README*` 的历史内容（换品牌由脚本统一处理，不手改）。
- 不在二开里引入自家业务后端（当前「无服务器」定位保持）。
