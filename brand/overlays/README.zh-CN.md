<!-- translated-from: README.md @ {{README_FINGERPRINT}} -->
<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/openask/hero-zh-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="docs/media/openask/hero-zh-light.svg" />
  <img src="docs/media/openask/hero-zh-light.svg" width="100%" alt="OpenAsk — 说一句，把事办完。住在 Android 手机里的端侧 AI 助手，具备五路端侧分流与敏感操作确认闸。" />
</picture>

<p align="center">
  <a href="README.md">English</a> · <strong>简体中文</strong> · <a href="https://openask.ai">官方网站：openask.ai</a> · <a href="docs/README.md">文档索引</a>
</p>

<p align="center">
  <a href="https://openask.ai"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/media/openask/btn-website-zh-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="docs/media/openask/btn-website-zh-light.svg" /><img src="docs/media/openask/btn-website-zh-light.svg" height="58" alt="访问 openask.ai 官网" /></picture></a>
  <a href="https://github.com/tongwei0715/OpenAsk/releases/latest"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/media/openask/btn-download-zh-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="docs/media/openask/btn-download-zh-light.svg" /><img src="docs/media/openask/btn-download-zh-light.svg" height="58" alt="下载 OpenAsk APK v{{OPENASK_VERSION}}" /></picture></a>
</p>

<p align="center">
  <a href="https://github.com/tongwei0715/OpenAsk/releases/latest"><img src="https://img.shields.io/github/v/release/tongwei0715/OpenAsk?include_prereleases&style=flat-square&label=%E7%89%88%E6%9C%AC&color=1B3FE4" alt="最新版本" /></a>
  <a href="https://github.com/tongwei0715/OpenAsk/releases"><img src="https://img.shields.io/github/downloads/tongwei0715/OpenAsk/total?style=flat-square&label=%E4%B8%8B%E8%BD%BD%E9%87%8F&color=187550" alt="累计下载量" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/tongwei0715/OpenAsk?style=flat-square&label=%E5%8D%8F%E8%AE%AE&color=516178" alt="Apache-2.0 开源协议" /></a>
</p>

</div>

OpenAsk 是住在 Android 手机里的端侧 AI 助手（独立包名 <nobr><code>ai.openask.app</code></nobr>）。你用日常语言交代一件事，它会在独立后台虚拟屏替你操作 App、用保留登录态的内置浏览器查资料、进本机 Linux 沙箱处理文件、按规则代接或拨打电话，你的主屏幕照常使用。

OpenAsk 没有自有中转服务器。对话与屏幕内容只发给你自己填写的模型服务商，API Key 加密保存在设备本机；遇到付款、密码输入或外呼拨号等敏感步骤，默认暂停等待你确认。

## 实机画面

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/media/openask/showcase-official-site-zh-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="docs/media/openask/showcase-official-site-zh-light.webp" />
    <img src="docs/media/openask/showcase-official-site-zh-light.webp" width="100%" alt="OpenAsk 官方网站 openask.ai 与 Android 主对话工作台实机对照" />
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/media/openask/showcase-real-screens-zh-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="docs/media/openask/showcase-real-screens-zh-light.webp" />
    <img src="docs/media/openask/showcase-real-screens-zh-light.webp" width="100%" alt="六张 OpenAsk Android 1080x2400 真机实拍截图：主对话工作台、独立后台虚拟屏、保留登录态浏览器、端侧 Linux 沙箱、AI 电话代接代打、侧边任务与记忆抽屉" />
  </picture>
</p>

以上六张画面均截取自 OpenAsk 真机运行状态（`1080×2400`），不含合成假界面。

## 下载与校验

当前版本：**`v{{OPENASK_VERSION}}`**（独立包名 <nobr><code>ai.openask.app</code></nobr>，永久统一正式签名证书，后续覆盖安装升级保留本地记忆与配置）。

| 下载通道 | 适用网络 | arm64 精简包直链 |
|---|---|---|
| **通道 01 · 大陆极速（EdgeOne）** | 中国大陆推荐 | [EdgeOne 加速直链下载](https://edgeone.gh-proxy.org/https://github.com/tongwei0715/OpenAsk/releases/download/v{{OPENASK_VERSION}}/OpenAsk-v{{OPENASK_VERSION}}-arm64.apk) |
| **通道 02 · 大陆备用镜像** | 主通道波动时切换 | [大陆备用镜像下载](https://gh-proxy.com/https://github.com/tongwei0715/OpenAsk/releases/download/v{{OPENASK_VERSION}}/OpenAsk-v{{OPENASK_VERSION}}-arm64.apk) |
| **通道 03 · 海外 GitHub 官方源** | 海外网络与原始核验 | [GitHub Releases 直连下载](https://github.com/tongwei0715/OpenAsk/releases/download/v{{OPENASK_VERSION}}/OpenAsk-v{{OPENASK_VERSION}}-arm64.apk) |

- **SHA-256 校验值、通用全量包与完整更新记录**：可在 [v{{OPENASK_VERSION}} 发布页](https://github.com/tongwei0715/OpenAsk/releases/tag/v{{OPENASK_VERSION}}) 与 [openask.ai/#download](https://openask.ai/#download) 实时核对。

## 运行机制

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/media/openask/architecture-zh-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/media/openask/architecture-zh-light.svg" />
    <img src="docs/media/openask/architecture-zh-light.svg" width="100%" alt="OpenAsk 运行机制蓝图：双屏并行隔离、五路端侧分流、敏感急停与零云端中转" />
  </picture>
</p>

| 执行路径与通道 | 典型任务 | 安全闸门与默认边界 |
|---|---|---|
| **01 后台虚拟屏**<br/><nobr><code>virtual_display</code></nobr> | 在隐藏虚拟屏中跨应用点击与读屏，主屏聊天或看视频不受干扰 | 识别到付款页、密码框或系统敏感授权时默认暂停 |
| **02 内置浏览器**<br/><nobr><code>session_browser</code></nobr> | 保留本机登录态跨页查资料、比参数、收发网页附件 | 仅将你指定的当前页面内容发给所选模型 |
| **03 Linux 沙箱**<br/><nobr><code>linux_sandbox</code></nobr> | 在手机本地跑 Python、Node 与 shell 脚本解析 PDF、账单与图表 | 本机 arm64 沙箱运行，脚本联网权限可单独开关 |
| **04 AI 电话**<br/><nobr><code>voice_call</code></nobr> | 按规则代接快递或常规来电，按需拨号并整理通话要点 | 默认不保存通话录音，外呼前二次确认，摘要按需开启 |
| **05 本地文件与数据**<br/><nobr><code>local_files</code></nobr> | 读写已授权文件夹、日历、应用统计与导出（<nobr><code>Download/OpenAsk</code></nobr>） | 短信验证码读取与剪贴板读取默认关闭，需手动开启 |

更多功能细节、电脑端 MCP 接入与消息渠道配置，请查看[完整文档索引](docs/README.md)。

## 三步上手

1. **安装客户端**：通过上方任一通道或 [openask.ai](https://openask.ai) 下载并安装 <nobr><code>OpenAsk-v{{OPENASK_VERSION}}-arm64.apk</code></nobr>。Android 10+ 装好后即可直接使用主对话、内置浏览器与本地 Linux 沙箱。
2. **接入自有模型密钥（BYOK）**：进入 **设置 › 模型**，填入你自己的模型 API Key，或登录支持的账号（详见[模型与登录](docs/models.md)）。客户端本身免费，模型费用直接结算给对应服务商。
3. **按需开启后台虚拟屏**：需要让 OpenAsk 操作第三方 App 时，在 **设置 › 手机操作** 按向导配对一次无线调试（需 Android 12+，推荐 Android 14+）；只用来聊天、查网页与处理文件可跳过这一步（详见[设置指南](docs/setup-guide.md)）。

## 支持的模型、内置知识与系统要求

| 能力范围 | 最低要求 | 说明 |
|---|---|---|
| 主对话、内置浏览器、本地文件 | Android 10+ | 免 Root，装好即用 |
| 后台虚拟屏操作第三方 App | Android 12+（**推荐 Android 14+**） | Android 14+ 为后台屏提供独立焦点，不打断主屏打字 |
| 本机 Linux 沙箱 | 64 位 <nobr><code>arm64-v8a</code></nobr> | 本地运行 Python、Node 与 shell |
| AI 语音电话 | 机型通话音频通路支持 | 不同厂商音频路由存在差异，可在设置中运行**兼容性自检** |

<details>
<summary>已经写了使用知识的 App 和网站（没写到的照样能用）</summary>

<!-- generated:knowledge:start -->
<!-- 这一段由 ./gradlew updateReadme 生成，不要手改 -->
| 类别 | 内置 |
|---|---|
| **App** | 阿里巴巴、支付宝、Amazon、Android 设置、百度、百家号、哔哩哔哩、BOSS直聘、ChatGPT、Chrome、得到、大众点评、Discord、抖音、飞书、GitHub、Gmail、Google Calendar、Google Maps、Instagram、京东、即刻、快手、领英、美团、美团外卖、Netflix、拼多多、QQ、QQ邮箱、QQ音乐、Reddit、Slack、Spotify、淘宝、Telegram、TikTok、今日头条、Uber、Uber Eats、微信、微博、WhatsApp、X、闲鱼、小黑盒、小红书、YouTube、知乎 |
| **网站** | 铁路12306、1688、Amazon、百度搜索、哔哩哔哩、Google Calendar、携程旅行、大众点评、豆瓣、抖音、GitHub、Instagram、京东、Gmail、Google Maps、美团、淘宝网、Telegram、百度贴吧、百度热搜、微博、搜狗微信、WhatsApp、小红书、小宇宙、QQ音乐、YouTube、知乎、BOSS直聘 |
| **通用做法**（技能） | App 自带函数、改 OpenAsk 自己的设置、把内容整理成文字、处理 PDF 文档、查清一件事、消息与邮件、做小应用、写技能 |
<!-- generated:knowledge:end -->

</details>

<details>
<summary>支持的模型服务商</summary>

<!-- generated:providers:start -->
<!-- 这一段由 ./gradlew updateReadme 生成，不要手改 -->
内置 DeepSeek、通义千问、阿里云百炼 Token Plan、Kimi、智谱、智谱 Coding Plan、硅基流动、火山方舟、火山方舟 Coding Plan、火山方舟 Agent Plan、MiniMax、阶跃星辰、腾讯混元、百度千帆、OpenRouter、OpenCode Go、Anthropic、Gemini、OpenAI、xAI、Mistral、Groq、Cloudflare Workers AI、Ollama、LM Studio 等服务商预设；其他服务商选「自定义」，OpenAI 兼容、Anthropic、Gemini、OpenAI Responses 接口都能接。
<!-- generated:providers:end -->

</details>

## 端侧隐私与架构账本

- **无自有中转服务器**：OpenAsk 不设中心业务后端与遥测统计。你发出的指令、屏幕内容与附加网页只直连你自行配置的模型服务商。
- **密钥与记录留在本机**：API Key 在手机本地加密保存；对话、偏好记忆与每一步点击轨迹都存在设备内部，随时可回看或清空。
- **敏感开关默认关闭**：自动检查更新、读取短信验证码、读取剪贴板、通话录音与通话摘要均默认关闭，仅在你手动打开时启用。
- **高风险步骤先问你**：付款下单、密码页及不可逆操作默认暂停确认（详见[哪些事先问你](docs/modes.md) · [免责声明与数据隐私](docs/disclaimer.md)）。
- **开放架构与反馈**：查阅工程实现请看[架构说明](docs/dev/architecture.md)，遇到问题可在 [GitHub Issues](https://github.com/tongwei0715/OpenAsk/issues/new/choose) 反馈。

## 开源许可

[Apache-2.0](LICENSE) · [NOTICE](NOTICE) · [第三方组件声明](licenses/THIRD_PARTY_NOTICES.md)
