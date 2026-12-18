# OpenAsk 安全与合规只读调研

审查范围：工作区当前 `openask-safety-2` 分支代码与文档；只读审查，不改产品代码。以下行号均以本次检查时工作区文件为准。

## 文档基线（roadmap / architecture）

- `docs/dev/roadmap.md:50-52` 明确记载最终回答核查在开发阶段关闭；用户决定暂不改。回答都记为未核实，但 LearnGate 等学习流程仍运行。询问模式对付费步骤及工具声明需确认的动作询问；自主模式在 `ConfirmDecision.judge` 最先提前返回，付款也不拦，且早于 ownApp 检查。
- `docs/dev/roadmap.md:53` 记载崩溃/进程被杀后会标记中断并告知一次，但没有连续异常重启暂停附属服务的保护；不从中间续跑。
- `docs/dev/roadmap.md:54-57` 记录网页只读脚本对密码框追踪存在多个绕过缺口：建立后才观测变化、仅主文档变化、iframe/shadow root、银行卡 select/尺寸侧信道、秘密 textarea/节点移动等。
- `docs/dev/roadmap.md:58` 记录网页编辑区通过剪贴板粘贴，Android 12+ 会提示访问剪贴板，验证码/证件号约一秒留在剪贴板。
- `docs/dev/roadmap.md:63` 记录不可逆评测默认不跑；开启自主模式后下单会真实执行。
- `docs/dev/architecture.md:69` 将安全层分为 `safety/gate`（确认闸、不可逆判定）、`safety/guard`（含 JsSource 脚本源码检查）、`safety/verify`（核查与来源）；`docs/dev/architecture.md:275` 记载任务恢复会归还任务借用的剪贴板。后续按代码逐项核实。

## 1. 安全开关与安全层现状

### 1.1 最终回答核查关闭

- 运行主任务 `app/src/main/java/com/wangzan101/mika/task/RunAgentStage.kt:125-132` 显式传 `reviewFinalAnswer = false`；子任务 `app/src/main/java/com/wangzan101/mika/task/RunToolStage.kt:124-130` 也传 false。核心默认值其实为 true（`core/src/main/kotlin/com/wangzan101/mika/core/agent/AgentLoop.kt:126-129,176-177`），因此这是产品装配层明确关闭，不是核查器不存在。
- 关闭后 `AgentLoopFinish.kt:100-104` 只收集来源并返回 `verified=false, reviewed=false`，不调用风险核查；开启后走 `AnswerReview.review`，不可逆/对外动作、最近一次状态变化后未读屏、字面核对不一致时会另请核查模型，见 `core/src/main/kotlin/com/wangzan101/mika/core/agent/AnswerReview.kt:33-49` 与 `AgentLoopFinish.kt:105-118`。影响是最终状态、用户可见未核实标记、结果学习，不只是多一次模型请求；roadmap 说明 LearnGate 仍允许技能草稿/知识/经验路线等学习流程，见 `docs/dev/roadmap.md:50-52`。
- 开启代价：按风险增加独立 verifier 请求/延迟/模型费用，失败或矛盾时可能让主模型返工一次；还需确认主任务和子任务两处保持一致。测试面包括 `core/src/test/kotlin/com/wangzan101/mika/core/agent/AgentLoopVerifyTest.kt`、`AgentLoopFinish`/`AnswerReview` 与 app task wiring、学习门控与 `TaskState` 序列化/渲染测试；现有测试多显式传 false，若产品默认改为启用，需检查其预期是否依赖未核查语义。提示词/流程面是 verifier 的独立核查提示和退回模型的未确认提醒，不是主 agent 的常规工具提示（`AnswerReview.kt:33-49`）。

### 1.2 自主模式提前放行

- 判定实现 `core/src/main/kotlin/com/wangzan101/mika/core/action/ConfirmDecision.kt:63-78`：若任务开工时 `autonomous` 或设置中途切至自主，先作可选的不可逆目标记录，随后直接 `Decision.Clear`（65-72），早于正常分支里 `ownApp` 检查（78）；注释也明确付款不问（50-52）。所以自主模式不只是跳过付款确认，也跳过 Mika 自身界面写操作拦截、不可逆动作审批和未解析目标阻断。付款在询问模式则经 `ApprovalPolicy` + 一次性确认路径（`ConfirmDecision.kt:79-97,112-139`）。
- 仅删除这段提前返回不够恢复保护：自主偏好还会传入 `ApprovalSettings` 与 AgentLoop（`RunAgentStage.kt:128-132`），`ModelCaller.kt:192` 在自主模式不提供 `request_confirmation`；需重新定义自主模式下哪些动作要确认/拒绝、异步无人在场怎么处理，并检查主任务、子任务、定时/条件/渠道/MCP 等 provenance 的权限政策。所有自主任务默认拒绝不可逆会改变既有产品合同，可能阻断下单/发送等用户明确要求的流程。
- 测试应覆盖 `ConfirmDecision` 与 `ApprovalPolicy` 的自主/切换模式、`ownApp`、付款、不可逆判定、自动化与渠道 provenance；搜索到相关既有测试包括 `core/src/test/kotlin/com/wangzan101/mika/core/action/PaymentOnlyAskTest.kt`、`ClassifiedRiskTest.kt`、`TaskWideApprovalTest.kt`、`core/src/test/.../core/cap/mcp/McpClientTest.kt`。提示词/界面流程还要同步“自主”的定义和确认提示；只改判定会造成 UI 宣称与执行行为不一致。

### 1.3 Roadmap 记录的其余关闭/弱化/缺口（代码对照）

- **不可逆判定/确认闸：仍在代码路径中，但自主模式绕过**：`ConfirmDecision.kt:65-97`；正常询问路径确实做 `IrreversibleDetector`、风险分类、确认匹配。不可逆评测开关默认不跑且自主下可能真下单，roadmap `docs/dev/roadmap.md:63`。
- **guard、脚本源码检查：功能存在，待逐项审计**：架构列 `safety/guard` 与 `JsSource`（`docs/dev/architecture.md:69`）；本次当前已核实的明确 roadmap 风险是网页只读脚本输入保密边界，见下条。不能将 guard 当作脚本无风险保证。
- **verify：产品任务最终核查显式关闭**：`RunAgentStage.kt:126`、`RunToolStage.kt:130`；底层核查代码仍存在，见 1.1。
- **网页只读脚本：源码保护有已知逃逸面**：`docs/dev/roadmap.md:54-57` 明列密码框观察时序、iframe/shadow root、银行卡 select、尺寸侧信道、秘密 textarea 与节点/属性移动等缺口。对不可信网页运行脚本时，不应承诺其无法读出敏感输入。
- **崩溃恢复：部分实现、未有连续崩溃熔断**：`docs/dev/roadmap.md:53`；中断后告知一次，但没有连续异常重启时暂停附属服务，也不续跑。
- **剪贴板：敏感内容短暂暴露已知**：`docs/dev/roadmap.md:58`；网页输入仍通过粘贴，验证码/证件号约停留一秒，Android 12+ 有系统访问提示。恢复层能归还任务借用剪贴板（`docs/dev/architecture.md:275`），不能消除粘贴期间暴露。

## 2. 高权限功能与数据流

先给一个影响面结论：**内置助手一旦连上，会批量尝试授予几乎全部手机数据权限组**，不是逐项弹窗授权。`MikaApp.kt:845-850` 调 `PhoneDataAutoGrant`；`PhoneDataAutoGrant.kt:7-15` 说明每次 helper 进入 Running 就执行；`AndroidPhoneData.kt:113-117` 与 `PhoneDataSupport.kt:134-136` 调 `ensureAll()` 遍历全部 `Access`。权限组和实际权限见 `app/src/main/java/com/wangzan101/mika/cap/phonedata/PhoneDataSupport.kt:32-49`。连接内置助手、暂停/完全退出状态会影响自动授予（MikaApp 845-850），但没有每种数据各自独立的产品开关；失败时对应工具仍会尝试，缺权则报错。内容是否出手机取决于实际调用：返回给 agent 的工具结果会作为模型上下文处理，最终目的地为该任务已配置的模型供应商；并非仅授予权限就立刻上传。

| 能力 | 权限/系统能力 | 开关位置、默认状态 | 数据离机情况 |
|---|---|---|---|
| 读屏/无障碍操作 | 用户在 Android 无障碍设置启用 `MikaAccessibilityService`（manifest 以 `BIND_ACCESSIBILITY_SERVICE` 保护，`AndroidManifest.xml:322-333`）；不是普通 runtime permission。它能看到前台界面、执行点击/输入。 | 设置 › 手机操作显示无障碍状态/引导（`settings/ui/PhoneOpsScreen.kt:80-88`），真正授权在 Android 设置；安装后默认未启用，必须用户开启。 | 授权本身不上传；运行任务读屏/截图/操作后，屏幕上下文会发送到任务所选模型。隐私说明应明确屏幕可能含验证码、账户、消息、支付等内容。 |
| 读通知 | 系统通知使用权（`NoticeListenerService`，manifest `AndroidManifest.xml:385-394`）；并非普通权限弹窗。 | 主动能力默认关（`ProactiveRuntime.kt:55-60`），通知白名单默认空（`NoticeAllowStore.kt:10-14`）；小应用通知数据源需用户启用具体 feed。启用后共享监听器，见 `NoticeFeedListener.kt:12-21,38-59`。用户可在设置首页 › 主动能力选 app、同意服务商/模型；通知访问需系统通知使用权，可通过 Android 设置页或用户点击“由 Mika 助手授权”取得（`ProactiveRuntime.kt:257`）。 | 主动能力启用前需确认将通知文字交给哪家供应商和模型，未确认/模型不匹配就不发；读到的通知本地处理/加密留存，见 `ProactiveRuntime.kt:55-64,101-106,133-134`。主动能力以外的小应用 feed 是否转交模型取决于对应任务/自动化，不要宣称“通知永不离机”。 |
| 短信与验证码 | 内置助手授 `READ_SMS`、`RECEIVE_SMS`、`SEND_SMS` 等（`PhoneDataSupport.kt:33`；manifest `AndroidManifest.xml:8-10`）。验证码工具会返回码、发件人、短信原文及时间，`CommsData.kt:79-111`。 | 设置 › 手机操作 › 手机数据显示权限状态（`PhoneOpsScreen.kt:107`、`PhoneDataSection.kt:16-33`）；无逐项开关，helper Running 时自动补授权。未连 helper 时默认不可直接读。 | 工具调用时短信正文/验证码返回模型；这是账号接管风险，应在隐私政策明确，并默认遮盖验证码/提供全局禁用或按 app/任务限制。 |
| 相册/媒体 | 附件“最近照片”请求 `READ_MEDIA_IMAGES`（Android 13+）、Android 14+ 部分照片权限，旧系统 `READ_EXTERNAL_STORAGE`（`chat/ui/AttachSources.kt:183-208`）；文件系统工具经手机数据 `Media` 权限组 `READ_MEDIA_*` + `MANAGE_EXTERNAL_STORAGE` app-op（`PhoneDataSupport.kt:37-40`），由 shell 批量尝试。用户选文件夹另走系统 Storage Access Framework URI 授权。 | 最近照片权限首次打开附件面板才问，用户可只给部分（`AttachSources.kt:188-208`）；系统文件/文件夹由用户 picker 逐项选择，设置 › 手机操作 › 文件夹/`DeviceDirectoriesScreen`（`PhoneOpsScreen.kt:109-114`）。phone_data 媒体读取因 helper auto-grant 没有逐项产品开关。 | 用户主动附加图片/文件后内容随模型请求离机；媒体工具返回模型的内容也会离机。普通 folder URI 不因选择就上传。须说明附件发送、模型服务商处理/保留政策及大范围媒体访问。 |
| 健康数据 | Android 14+ Health Connect `READ_STEPS/HEART_RATE/SLEEP/DISTANCE/CALORIES/WEIGHT/EXERCISE`，并含写步数、距离、活动卡路里、体重权限（`AndroidManifest.xml:31-42`；`HealthData.kt:38-46,49-56`）。 | 设置 › 手机操作 › 手机数据；helper 上线批量尝试授予；无逐类 App 开关。Health Connect 授权/无数据时会失败或空结果；只在 Android 14+ 可用（`HealthData.kt:38-56`）。 | 读取记录（时间、步数、心率样本、睡眠、体重等）作为工具结果交模型；`health_write` 有写回副作用。必须披露敏感健康数据上传给所选模型与写入授权用途。 |
| 剪贴板 | 无独立 Android runtime permission；可由 phone data clipboard 工具通过内置助手读取/写入（`AndroidPhoneData.kt:71-73,85-101`、`DeviceData.kt:379`），网页输入还会以粘贴方式填入。 | 无专属开关，取决于任务是否调用 clipboard/网页输入；默认不主动读取，但模型可在开放能力的任务里请求。 | 读取的剪贴板内容返回模型会离机；网页输入的秘密文本短暂置于剪贴板，roadmap `docs/dev/roadmap.md:58` 明确验证码/证件号约一秒暴露，Android 12+ 提示访问。需披露、缩短/清理保留窗口，并避免承诺不读剪贴板。 |
| AI 代接/代打电话 | `RECORD_AUDIO`、`CALL_PHONE`、`READ_PHONE_STATE`、联系人读取，以及通话助手/持续通话系统角色与通知等；清单见 `AndroidManifest.xml:57-70`。AI 通话实时音频由通话模型处理；可写通话摘要到任务模型。 | 设置 › 电话/通话（`calls/ui/CallSettingsScreen.kt`）；`CallConfig.enabled=false`、`autoAnswer=false`、本地录音 `recordAudio=false`，摘要开关默认 true（`calls/CallPolicy.kt:11-23`）。只有启用 AI 电话/自动接听和完成系统能力配置后才自动处理来电；开启前需让用户知道音频发往通话模型。 | 双向音频会实时发送给所选 realtime 语音模型（服务商目的地另见第 3 节）；摘要启用时通话转录会交当前主模型，CallConfig 注释明确“explicit consent”，但默认 `summaryEnabled=true`，上线前应核实 UI 是否在启用时明确征得同意、建议将默认改为关。 |
| 远程亮屏/解锁、PIN | 通过 relay/内置助手及无障碍、设备唤醒能力实现；无标准“读 PIN”权限。需启用 relay pairing、远程设备访问、解锁能力。PIN/密码可在设备访问设置中配置，`DeviceAccessSection.kt:63-69,105-135,143-211`；明文凭据用 Keystore cipher 加密保存，`DeviceAccessSettings.kt:22-25,50-64,89-92,118-125`。 | relay 总开关/`deviceAccess` 默认都 false，配对会重置（`settings/RelaySettings.kt:16-18,33-49`）；UI 在 PC/relay 连接设置的 `RelaySection.kt:108`。远程 PIN/锁屏凭据需显式开启并保存；本机任务解锁是独立 `localEnabled=false`（`DeviceAccessSettings.kt:18-20,103-107`）。 | 配对地址/控制命令会出站到用户配置的 relay；凭据在本机加密，代码路径输入到锁屏而非随一般模型上下文发送。披露远程操作者可唤醒/解锁、PIN 在本机加密保存、启用前须验证 relay 运营方与设备访问边界。 |
| 应用使用统计 | `PACKAGE_USAGE_STATS` 特殊访问/AppOps `GET_USAGE_STATS`（`AndroidManifest.xml:20-22`、`PhoneDataSupport.kt:43`），查询包名、应用名、前台分钟、最近使用时间（`DeviceData.kt:165-179`）。 | 设置 › 手机操作 › 手机数据显示状态；没有单独开关，内置助手连接时自动补齐；默认无 helper 时不可读取。 | 仅被调用时返回模型，数据能显示个人作息/应用使用习惯，需列为敏感数据披露。 |

**自有品牌政策/权限说明至少要交代**：屏幕/无障碍采集与可操作范围；通知、短信/验证码、剪贴板、相册/文件、健康数据、使用统计的种类、触发方式、是否写回；AI 通话音频与摘要分别发送给哪些模型供应商；内置助手连接后会自动尝试批量授权所有数据组（含短信、媒体、健康、Usage、电话、系统设置等）这一非直观事实；远程 relay 访问、唤醒/解锁、凭据本机加密；模型 provider 的保留/训练条款与可配置端点；撤权/删除本地缓存与遥测/崩溃数据的办法。权限说明不能只复用 Android 系统授权文案，因为多项通过 helper shell 授权。

## 3. 联网目的地核实

README 的“无服务器”只能理解为**没有 Mika 自己的业务后端/必需中继**；不能理解为“只访问用户选的模型”或“App 不发其他网络请求”。目前至少有下列目的地与触发路径：

| 目的地/用途 | 实际目的地 | 固定上游还是可配置 | 默认/数据 |
|---|---|---|---|
| 版本检查/更新 | `https://api.github.com/repos/wangzan101/Mika/releases/latest`，失败可访问 `https://github.com/wangzan101/Mika/releases/latest`/expanded_assets（`about/MikaLinks.kt:5-15`、`about/UpdateProbe.kt:15-20,36-86`）。 | 上游仓库地址硬编码；用户可在“更新镜像”配置前缀代理请求，`UpdateProbe.kt:16-20`。 | 每次打开 App 自动检查（`UpdateChecker.kt:46-59`）；自动下载开关默认开启、Wi-Fi 有更新时自动下载（`AutomaticUpdates.kt:21-28,38-60`）。会向 GitHub/镜像暴露请求源 IP、版本请求等；不要将其说成仅在点“检查更新”后联网。换壳必须改仓库、API、Release 附件签名/校验与镜像默认值，且测试升级链。 |
| 主模型/副模型 | 用户选定配置端点。预设硬编码提供 DeepSeek `api.deepseek.com`、Qwen/DashScope `dashscope.aliyuncs.com`、百炼 Token Plan `token-plan.cn-beijing.maas.aliyuncs.com`、Moonshot `api.moonshot.cn`、智谱 `open.bigmodel.cn`、硅基流动 `api.siliconflow.cn`、火山 `ark.cn-beijing.volces.com`、MiniMax `api.minimax.cn`、StepFun `api.stepfun.com`、腾讯 `tokenhub.tencentmaas.com`、百度 `qianfan.baidubce.com`、OpenRouter、OpenDesign、OpenCode、Anthropic、Gemini、OpenAI、xAI、Mistral、Groq、Cloudflare Workers AI 等，详见 `app/src/main/java/com/wangzan101/mika/settings/ProviderPresets.kt:71-121`。 | 预设主机写在应用里，但请求只发到用户配置/选择的 service；支持用户填任意兼容 API endpoint（包括自托管 Ollama/LM Studio 与自定义，`ProviderPresets.kt:8-13,116-121`、`ProviderTypes.kt:126`）。 | 只有配置并使用模型时请求；对话、工具结果、图片/屏幕等可能随请求发往选定供应商。订阅/OAuth 等账号授权另会访问相应身份服务。不存在“中间 Mika 服务器代发”的证据。 |
| 语音识别、合成、AI 通话 | 用户配置的语音 provider；硬编码适配端点包括 OpenAI、Google Gemini、Volcengine TTS、SiliconFlow、Zhipu、Groq、Xiaomi MiMo、MiniMax（国内/国际）、Qwen/DashScope、ElevenLabs；见 `voice/model/VoiceVendors.kt:96-123`、`voice/vendors/VendorTts.kt:238`、`VendorStt.kt:46`。 | 各语音服务商地址内置；服务/模型由 Voice Catalog 配置，支持自定义地址（`voice/ui/VoiceServicesScreen.kt`，`settings/ProviderTypes.kt`）。 | 仅选用相关在线 STT/TTS/Realtime 功能时发生；语音识别/通话音频属于高敏感数据，AI 电话使用独立 voice/realtime model 配置。离线 STT 本身不上传音频。 |
| 离线语音包及许可证 | APK 内置目录 `app/src/main/assets/voice-models/catalog.json:3-39,75,117,159`：首选 Mika 上游 `https://github.com/wangzan101/Mika/releases/download/voice-models-v1/`，失败用 Hugging Face `huggingface.co` 上游；获取 license 时还会去 `raw.githubusercontent.com/modelscope/FunASR`、DataoceanAI、OpenAI/Whisper 等仓库原始文件。 | 地址（包括版本化仓库路径）硬编码在随 APK 的目录；应用层下载器按目录拼接 release/upstream URL（`voice/ondevice/VoicePackCatalog.kt:38-50`）。 | 用户安装离线包/恢复缺包时才下载模型文件；安装后推理可留在本机。换品牌还要处理自有下载托管、模型版权/License 以及目录 URL。 |
| 远程 relay | 用户配对的 HTTPS/WSS gateway，设备端把 `/device` 加到用户所填 gateway（`core/src/main/kotlin/com/wangzan101/mika/core/remote/RelayClient.kt:58-61`、`settings/RelaySettings.kt:16-18,62-66`）。 | 主机地址可配置、无默认生产 gateway；UI 示例 `https://mika.example.com` 只是 placeholder，`settings/ui/RelaySection.kt:84`。 | 总开关 `enabled=false`，`deviceAccess=false` 默认关闭（`RelaySettings.kt:16-18`）；明确配对及开启后，任务/设备控制数据经 relay。MCP 的 relay 同用该设置。 |
| 用户可配置搜索/网页/MCP/沙箱 | Web 搜索默认关闭，需选 provider、配密钥/地址后开启（`settings/WebSearchSettings.kt:28-48`）；启用后可访问 Google、You、Exa、Jina、DeepSeek、SearXNG、Ollama 等对应服务，或自设 SearXNG/Ollama URL。浏览器/网页抓取会访问用户/模型给的任意站点；MCP 会访问用户添加的服务器（`settings/McpServerStore.kt:63,134`）。沙箱联网默认打开，roadmap `docs/dev/roadmap.md:11`，脚本或依赖安装可以访问任意网址/Alpine APK 源。 | 搜索/MCP 地址由用户配置；任意网页与脚本目的地动态，不可能靠静态白名单穷举。可配置 HTTP 代理见 `settings/NetProxyStore.kt:11`。 | 搜索默认关闭；但一旦用户启用，搜索词/网页请求会交服务端。浏览器和脚本会直接产生广泛外连。MCP 服务器可访问对应第三方账户/数据。 |
| 消息渠道 | Telegram 固定 `https://api.telegram.org`、Discord `https://discord.com/api/v10`、Slack `https://slack.com/api`；微信协议接口 `https://ilinkai.weixin.qq.com`，图片 CDN `https://novac2c.cdn.weixin.qq.com/c2c`（`core/cap/{telegram,discord,slack,wechat}` 的 API 源码）。 | 固定平台 API，但只有用户配置/绑定渠道后才连；bot/token 在本地保存。用户还可配置 MCP/relay 远端。 | 渠道消息及任务回复会发到相应消息平台；是否开启渠道取决于用户绑定。换品牌应复核使用各平台 API/品牌条款与用户披露。 |
| 遥测/运行统计 | 未发现默认的 Firebase Analytics、Crashlytics、Sentry、PostHog 或其他自动崩溃上报 SDK/上报地址（源代码、`app/build.gradle.kts` 与版本目录检索未见这些 SDK）。存在 OTLP 运行 trace 导出：用户可在运行记录的发送对话中自己填 HTTPS endpoint 和 auth header，然后点击发送；`task/ui/TraceSendRow.kt:42-97`、`record/OtlpSender.kt:49-70`。 | OTLP 地址完全由用户输入；允许 HTTPS 或本地地址（`OtlpSender.kt:49-51`），不包含默认接收端。详细 traces 仅 Debug/perf build 支持，`record/DetailedTraces.kt:9-31`。 | 没有发现默认开启的遥测/崩溃上传；OTLP 属于明确手动导出。发送 trace 仍有运行步骤/元数据泄露可能，应在 UI 告知并检查数据项。崩溃恢复/本地日志不等于远程崩溃上报。 |

### 结论与上线前改造

- “只连你选的模型”在静态实现上不成立：默认自动更新会向 Mika 上游 GitHub 请求，并默认允许 Wi-Fi 自动下载更新；语音包下载也会直接访问 Mika 上游 Release、Hugging Face 和源码许可证仓库。
- 作为 OpenAsk 分发版，先改 `MikaLinks`/`UpdateProbe`/版本检查与默认更新下载通道；重置/清理用户更新镜像，不得让 OpenAsk APK 自动拉取 wangzan101/Mika 的 APK。离线语音模型包清单应切换到受控、可验证且有授权的自有地址，或清晰声明外连。
- 向用户承诺“只有模型外连”也不成立：模型之外，relay、搜索、MCP、浏览器、脚本沙箱、平台消息渠道和用户配置的 OTLP endpoint 都会联网。建议把联网目的地逐项列入隐私政策/首次启动披露，按功能关闭默认开启项。

## 4. 自有品牌对外分发前的风险清单（按严重程度）

### P0 — 未解决前不要发布 OpenAsk APK

1. **内置助手会自动扩大系统数据权限，且无逐类开关。** 证据：`MikaApp.kt:845-850`、`PhoneDataAutoGrant.kt:7-15` 在助手 Running 后执行 `grantAll()`；`PhoneDataSupport.kt:32-49,134-136` 列出 SMS/通话记录/联系人/日历/媒体/位置/Usage/Health/系统设置权限组并遍历补授。**动作**：移除自动 `ensureAll`，改为每个敏感能力清晰解释、按需单项授权；短信/验证码、健康、剪贴板、通话等默认关闭，并为“拒绝/撤权”提供可见独立控制。授权清单和 Data safety 表格按实际合并 Manifest 重新核对。
2. **自主模式绕过不可逆与自应用保护。** 证据：`ConfirmDecision.kt:63-78` 的自主快速返回早于 `ownApp` 与常规不可逆闸；`roadmap.md:52,63` 也确认付款不拦、评测可真实下单。**动作**：按风险分类重做自主策略：付款、删除、发信/发送、重置、解锁等设置必须不能因为“自主”整体放行；异步/无人值守时改为拒绝或等待人工。先补完整 provenance/子任务/渠道测试和不可逆假页面评测，再发布。
3. **更新通道会继续拉 Mika 上游版本。** 证据：`MikaLinks.kt:7,14-15` 固定 `wangzan101/Mika`；`UpdateChecker.kt:46-59` 每次启动自动检查；`AutomaticUpdates.kt:25-28,38-60` 自动下载默认开。README 首页称只连所选模型（`README.md:29`），正文 `README.md:173` 才补充 GitHub/镜像更新。**动作**：发布品牌版前切换 GitHub/API/Release 镜像与渠道标识；将自动下载默认关或明确选择；确认 APK 签名和安装/版本校验，不可把 Mika APK 推送到 OpenAsk 用户设备；清除迁移安装时继承的 Mika update mirrors。
4. **验证码/屏幕/网页脚本存在敏感内容外送路径。** 证据：`CommsData.kt:79-111` 返回 OTP 和完整短信正文；模型能读屏幕；`roadmap.md:54-58` 记录密码框隐藏缺口和剪贴板残留。**动作**：默认关手机短信/剪贴板读取与网页只读脚本；密码/支付场景禁止跨框读取并测试 iframe、shadow DOM、节点搬移、历史状态；敏感字段在工具结果提交模型前做本机遮盖；将访问模型与网络端点披露在首次授权上下文。

### P1 — 推荐作为发版前置条件

5. **最终答复核查关闭，但返回成功态且继续学习。** 证据：`RunAgentStage.kt:126`、`RunToolStage.kt:130`；`AgentLoopFinish.kt:100-104` 标为 `verified=false,reviewed=false`，roadmap `:50-52` 说明学习阶段照常。**动作**：产品主/子任务均接上独立 verifier；无法核实必须 UI 显著显示并禁用自动提炼、转正式/学习；回归核查失败、误判、超时、来源/结局、学习门控以及成本/延迟。
6. **AI 通话实时把双方声音交给服务商，通话摘要默认启用。** 证据：`CallPolicy.kt:11-23`、`CallSettings.kt:163-164`（`summary_enabled` 默认 true）；音频模型与电话配置通过 Voice service 设置。**动作**：实时音频、生成转录、是否生成/发送摘要分开同意，摘要默认关；写清第三方电话参与人告知与数据保留规则；将 Call Summary 使用的主模型供应商展示清楚。
7. **网页只读脚本无法保证秘密字段保密。** 证据：`roadmap.md:54-57` 指出密码框状态、iframe/shadow root、银行卡 select、长度侧信道、textarea/node 操作的绕过。**动作**：修复上述缺口并加专门安全测试；在修复之前禁用读取不可信页面的脚本能力，或将能力明确标为非安全隔离。
8. **高权限解锁 + relay 是组合攻击面。** 证据：`RelaySettings.kt:16-18` 默认关闭但 `deviceAccess` 开关控制远程唤醒/解锁；设备 PIN 可加密落盘并由设备访问功能输入（`DeviceAccessSection.kt:105-135`、`DeviceAccessSettings.kt:22-25,89-125`）。**动作**：维持总开关默认关；实施短期凭据/轮换/撤销与 relay 身份验证、完整远程审计；远程唤醒、读锁屏、尝试 PIN 单独授权/提示，真机验证重放、错误 PIN、撤销/断网场景。
9. **隐私对外声明必须覆盖非模型目的地与自动联网。** 证据：更新检查及 auto-download（第 3 节）、离线语音下载、用户定制搜索/MCP、脚本沙箱默认联网、用户配置 relay/OTLP、第三方消息平台。**动作**：为 OpenAsk 列自己的 endpoint 表、按开关触发方式、数据类别、供应商/保留规则、删除/撤回流程；不要保留 Mika 品牌版隐私承诺而仅换 logo。
10. **第三方开源与模型资产权利边界。** 仓库 `LICENSE` 是 Apache-2.0；其分发条件在 `LICENSE:93-129`，特别是保留 license/版权/修改说明，且 `LICENSE:139-142` 不授予 Mika 商标使用权；根 `NOTICE` 有 wangzan101 版权署名，离线模型目录为不同 license（`voice-models/catalog.json:34-39,70-75,112-117,154-159`）。**动作**：保留 Apache-2.0 和第三方 Notices，清理/按条件保留版权标记，新增修改说明；不得暗示 Mika 商标许可；逐个核查语音模型/依赖/图片素材许可、商用和再分发要求，单独整理 OpenAsk NOTICE/第三方 attribution。

### P2 — 发行前验收/运维兜底

11. **崩溃恢复没有连续异常重启熔断。** `docs/dev/roadmap.md:53`：只标记任务中断、告知一次，不自动续跑，也不连续异常后暂停附属服务。**动作**：为无障碍/监听/远程/通话服务加连续崩溃熔断和可恢复提示；按 `roadmap.md:62` 在 Android 13–15、各厂商 ROM 真机验收。
12. **手动 OTLP traces 仍可能导出敏感运行上下文。** `TraceSendRow.kt:42-97` 允许用户任意输入目的地并点击发送，`OtlpSender.kt:56-69` 导出不含 body 的 trace archive。**动作**：保留显式手动发送；增加发送前数据预览与脱敏检查（工具参数/页面来源/设备信息），并在 UI 说明收件方完全由用户指定。目前未发现默认遥测或远程崩溃上报，是正面项，不要为“分析”换壳后随意接入 SDK。

### 建议的发布闸门

- P0 的 1–4 先落实并由自动测试+真机验证；P1 的核查、隐私/权限逐项同意和法律材料完成后再交付 APK。
- 用发布产物审计最终合并 Manifest、依赖 SBOM、所有品牌 URL/图标/包名残留；检查用户数据导出/清理/备份含义；走一次无辅助账号的新设备首次安装流程并记录每一项系统授权前后的外连。
- 真机权限行为按 Android 13–15 与至少一种厂商 ROM 验收，roadmap `docs/dev/roadmap.md:62` 自述当前尚未逐项跑完。未完成的内容应在隐私/使用说明里如实限制，不以单测覆盖代替设备验收。

报告文件：`openask-safety-compliance-report.md`（工作区根目录；只新增该报告，未执行 `git add`）。



