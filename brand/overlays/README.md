<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/openask/hero-en-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="docs/media/openask/hero-en-light.svg" />
  <img src="docs/media/openask/hero-en-light.svg" width="100%" alt="OpenAsk — One sentence. Done. On-device AI assistant for Android with five local execution lanes and a payment confirmation gate." />
</picture>

<p align="center">
  <strong>English</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="https://openask.ai">Official Site: openask.ai</a> · <a href="docs/README.en.md">Docs</a>
</p>

<p align="center">
  <a href="https://openask.ai"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/media/openask/btn-website-en-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="docs/media/openask/btn-website-en-light.svg" /><img src="docs/media/openask/btn-website-en-light.svg" height="58" alt="Visit openask.ai" /></picture></a>
  <a href="https://github.com/tongwei0715/OpenAsk/releases/latest"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/media/openask/btn-download-en-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="docs/media/openask/btn-download-en-light.svg" /><img src="docs/media/openask/btn-download-en-light.svg" height="58" alt="Download OpenAsk APK v{{OPENASK_VERSION}}" /></picture></a>
</p>

<p align="center">
  <a href="https://github.com/tongwei0715/OpenAsk/releases/latest"><img src="https://img.shields.io/github/v/release/tongwei0715/OpenAsk?include_prereleases&style=flat-square&label=release&color=1B3FE4" alt="Latest release" /></a>
  <a href="https://github.com/tongwei0715/OpenAsk/releases"><img src="https://img.shields.io/github/downloads/tongwei0715/OpenAsk/total?style=flat-square&label=downloads&color=187550" alt="Total downloads" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/tongwei0715/OpenAsk?style=flat-square&label=license&color=516178" alt="Apache-2.0 license" /></a>
</p>

</div>

OpenAsk is an on-device AI assistant for Android (<nobr><code>ai.openask.app</code></nobr>). You state a task in plain language, and it operates apps on an isolated background display, browses pages with your existing sessions, runs scripts in a local Linux sandbox, handles voice calls, or works with phone files while your main screen stays free.

OpenAsk has no backend server of its own. Prompts and screen context go straight to the model provider you configure, API keys stay encrypted on your device, and payments, passwords, or outgoing calls pause for your confirmation by default.

## Product Showcase

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/media/openask/showcase-official-site-en-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="docs/media/openask/showcase-official-site-en-light.webp" />
    <img src="docs/media/openask/showcase-official-site-en-light.webp" width="100%" alt="OpenAsk official website openask.ai paired with the OpenAsk Android chat workbench" />
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/media/openask/showcase-real-screens-en-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="docs/media/openask/showcase-real-screens-en-light.webp" />
    <img src="docs/media/openask/showcase-real-screens-en-light.webp" width="100%" alt="Six authentic 1080x2400 OpenAsk Android screenshots: Chat Workbench, Virtual Display, Auth Browser, Linux Sandbox, AI Phone Call, and Drawer & Memory" />
  </picture>
</p>

All six captures above come directly from OpenAsk running on Android (`1080×2400`).

## Download & Checksums

Current release: **`v{{OPENASK_VERSION}}`** (standalone package <nobr><code>ai.openask.app</code></nobr>, unified release signing for in-place upgrades without losing local data).

| Channel | Best for | Direct arm64 APK |
|---|---|---|
| **Channel 01 · EdgeOne Mirror** | Mainland China (recommended) | [Download via EdgeOne](https://edgeone.gh-proxy.org/https://github.com/tongwei0715/OpenAsk/releases/download/v{{OPENASK_VERSION}}/OpenAsk-v{{OPENASK_VERSION}}-arm64.apk) |
| **Channel 02 · CN Backup Mirror** | Mainland China backup | [Download via Backup Mirror](https://gh-proxy.com/https://github.com/tongwei0715/OpenAsk/releases/download/v{{OPENASK_VERSION}}/OpenAsk-v{{OPENASK_VERSION}}-arm64.apk) |
| **Channel 03 · GitHub Official** | Global & source verification | [Download from GitHub Releases](https://github.com/tongwei0715/OpenAsk/releases/download/v{{OPENASK_VERSION}}/OpenAsk-v{{OPENASK_VERSION}}-arm64.apk) |

- **SHA-256 checksums, universal APK & full notes**: Verified on the [v{{OPENASK_VERSION}} Release Page](https://github.com/tongwei0715/OpenAsk/releases/tag/v{{OPENASK_VERSION}}) and mirrored at [openask.ai/#download](https://openask.ai/#download).

## How OpenAsk Works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/media/openask/architecture-en-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/media/openask/architecture-en-light.svg" />
    <img src="docs/media/openask/architecture-en-light.svg" width="100%" alt="OpenAsk architecture blueprint: Dual-Display Isolation, Five-Route Dispatch, and Sensitive-Step Gate with zero cloud relay." />
  </picture>
</p>

| Execution lane & runtime | Typical tasks | Safety gate & default boundary |
|---|---|---|
| **01 Virtual Display**<br/><nobr><code>virtual_display</code></nobr> | Operate third-party Android apps in the background while your main screen stays untouched | Pauses on payment screens, password fields, and sensitive system prompts |
| **02 Auth Browser**<br/><nobr><code>session_browser</code></nobr> | Compare products across tabs, read logged-in pages, upload or download web files | Sends only the active page context you assign to your chosen model |
| **03 Linux Sandbox**<br/><nobr><code>linux_sandbox</code></nobr> | Run Python, Node, and shell scripts on PDFs, bills, spreadsheets, and charts locally | On-device arm64 sandbox; per-script network access stays controllable |
| **04 AI Phone Call**<br/><nobr><code>voice_call</code></nobr> | Answer delivery or routine calls by rule, dial out on request, and post text notes | Call recording off by default; outbound calls require confirmation; summaries opt-in |
| **05 Local Files & Data**<br/><nobr><code>local_files</code></nobr> | Work with granted folders, calendars, usage stats, and exports (<nobr><code>Download/OpenAsk</code></nobr>) | SMS/OTP reading and clipboard reading stay off by default until explicitly enabled |

For deep feature notes, MCP/computer access, and messaging channels, see the [Documentation Index](docs/README.en.md).

## Get Started in Three Steps

1. **Install the APK**: Download <nobr><code>OpenAsk-v{{OPENASK_VERSION}}-arm64.apk</code></nobr> from any channel above (or visit [openask.ai](https://openask.ai)). Chat, built-in browser, and the local Linux sandbox work immediately on Android 10+.
2. **Connect Your Own Model Key (BYOK)**: Open **Settings › Model** and enter your API key, or sign in with a supported account (see [Models and sign-in](docs/models.en.md)). OpenAsk is free; model usage bills directly to your provider.
3. **Pair Background Display Control On Demand**: If you want OpenAsk to operate Android apps, follow **Settings › Phone control** to pair wireless debugging once on Android 12+ (Android 14+ recommended). Skip this step if you only need chat, web, and files ([Setup guide](docs/setup-guide.en.md)).

## Supported Models, Knowledge & Requirements

| Capability | Minimum Requirement | Notes |
|---|---|---|
| Chat, built-in browser, local files | Android 10+ | No root required |
| Background virtual display (app control) | Android 12+ (**14+ recommended**) | Android 14+ gives the virtual display independent focus so typing on the main screen is unaffected |
| On-device Linux sandbox | 64-bit <nobr><code>arm64-v8a</code></nobr> | Runs Python, Node, and shell scripts locally |
| AI voice calls | Carrier call-audio support | Device audio routing varies across OEMs; run **Compatibility self-check** in Settings |

<details>
<summary>Apps and websites with built-in usage knowledge (unlisted apps still work)</summary>

<!-- generated:knowledge:start -->
<!-- Generated by ./gradlew updateReadme; do not edit by hand -->
| Category | Built in |
|---|---|
| **Apps** | 阿里巴巴, 支付宝, Amazon, Android 设置, 百度, 百家号, 哔哩哔哩, BOSS直聘, ChatGPT, Chrome, 得到, 大众点评, Discord, 抖音, 飞书, GitHub, Gmail, Google Calendar, Google Maps, Instagram, 京东, 即刻, 快手, 领英, 美团, 美团外卖, Netflix, 拼多多, QQ, QQ邮箱, QQ音乐, Reddit, Slack, Spotify, 淘宝, Telegram, TikTok, 今日头条, Uber, Uber Eats, 微信, 微博, WhatsApp, X, 闲鱼, 小黑盒, 小红书, YouTube, 知乎 |
| **Websites** | 铁路12306, 1688, Amazon, 百度搜索, 哔哩哔哩, Google Calendar, 携程旅行, 大众点评, 豆瓣, 抖音, GitHub, Instagram, 京东, Gmail, Google Maps, 美团, 淘宝网, Telegram, 百度贴吧, 百度热搜, 微博, 搜狗微信, WhatsApp, 小红书, 小宇宙, QQ音乐, YouTube, 知乎, BOSS直聘 |
| **How-to skills** | App 自带函数, 改 OpenAsk 自己的设置, 把内容整理成文字, 处理 PDF 文档, 查清一件事, 消息与邮件, 做小应用, 写技能 |
<!-- generated:knowledge:end -->

</details>

<details>
<summary>Supported model providers</summary>

<!-- generated:providers:start -->
<!-- Generated by ./gradlew updateReadme; do not edit by hand -->
Presets for DeepSeek, 通义千问, 阿里云百炼 Token Plan, Kimi, 智谱, 智谱 Coding Plan, 硅基流动, 火山方舟, 火山方舟 Coding Plan, 火山方舟 Agent Plan, MiniMax, 阶跃星辰, 腾讯混元, 百度千帆, OpenRouter, OpenCode Go, Anthropic, Gemini, OpenAI, xAI, Mistral, Groq, Cloudflare Workers AI, Ollama, LM Studio and more; for any other provider pick Custom (自定义), which takes any OpenAI-compatible, Anthropic, Gemini or OpenAI Responses endpoint.
<!-- generated:providers:end -->

</details>

## On-Device Privacy & Architecture

- **Zero proprietary servers**: OpenAsk runs no relay or telemetry backend. Conversations, screenshots, and web pages you attach go only to the model provider you select.
- **Local encrypted credentials**: API keys remain stored locally on the phone. Conversations, memories, and step-by-step execution traces stay on-device and can be inspected or deleted at any time.
- **Default-off sensitive switches**: Automatic update checks, SMS/verification-code reading, clipboard reading, call recording, and post-call summaries all default to off and require explicit opt-in.
- **Explicit human confirmation**: Checkout/payment actions, password screens, and irreversible steps pause for manual confirmation ([What OpenAsk asks first](docs/modes.en.md) · [Disclaimer & privacy](docs/disclaimer.en.md)).
- **Inspectable architecture**: Need engineering internals, build steps, or bug reporting? Read the [Architecture notes](docs/dev/architecture.md) or [open an issue](https://github.com/tongwei0715/OpenAsk/issues/new/choose).

## License

[Apache-2.0](LICENSE) · [NOTICE](NOTICE) · [Third-party notices](licenses/THIRD_PARTY_NOTICES.md)
