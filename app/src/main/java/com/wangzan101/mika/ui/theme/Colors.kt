package com.wangzan101.mika.ui.theme

import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.compositeOver
import com.wangzan101.mika.settings.ThemeAccent

/**
 * OpenAsk 静态品牌点睛色（朱砂红火花）与 Material 3 色阶容器令牌，
 * 仅用于品牌字标、欢迎渐变与容器层级，不进入可切换的 [ThemeAccent] 枚举。
 */
object OpenAskBrand {
    val VermilionLight = Color(0xFFFF4A1F)
    val VermilionDark = Color(0xFFFF5D36)
    val VermilionSoftLight = Color(0x1CFF4A1F)
    val VermilionSoftDark = Color(0x2BFF5D36)
    val VermilionTextLight = Color(0xFFD4330D)
    val VermilionTextDark = Color(0xFFFF6E4A)

    val TonalCardLight = Color(0xFFEEF3FA)
    val TonalCardDark = Color(0xFF151A26)
    val TonalCardHighLight = Color(0xFFE3EBF6)
    val TonalCardHighDark = Color(0xFF1D2434)
    val ActivePillLight = Color(0xFFD3E3FD)
    val ActivePillDark = Color(0xFF1C3461)
    val ActivePillInkLight = Color(0xFF041E49)
    val ActivePillInkDark = Color(0xFFD8E6FF)

    fun spark(dark: Boolean): Color = if (dark) VermilionDark else VermilionLight
    fun sparkSoft(dark: Boolean): Color = if (dark) VermilionSoftDark else VermilionSoftLight
    fun sparkText(dark: Boolean): Color = if (dark) VermilionTextDark else VermilionTextLight
    fun tonalCardBg(dark: Boolean): Color = if (dark) TonalCardDark else TonalCardLight
    fun tonalCardHighBg(dark: Boolean): Color = if (dark) TonalCardHighDark else TonalCardHighLight
    fun activePillBg(dark: Boolean): Color = if (dark) ActivePillDark else ActivePillLight
    fun activePillInk(dark: Boolean): Color = if (dark) ActivePillInkDark else ActivePillInkLight

    /** OpenAsk 品牌问候渐变：深海钴 -> 靛紫 -> 朱砂火花。 */
    fun heroGradient(dark: Boolean): Brush = Brush.horizontalGradient(
        if (dark) listOf(Color(0xFF618BFF), Color(0xFFA485FF), Color(0xFFFF7868))
        else listOf(Color(0xFF1B3FE4), Color(0xFF6048C8), Color(0xFFF04E3A)),
    )
}

/**
 * 界面用到的全部颜色。页面一律从 [MikaTheme.colors] 取,不写死色值。
 * 实色只用在强调(主按钮、选中、开关、用户消息)和状态(成功、需要你、出错);图标块一律中性。
 */
@Immutable
class MikaColors(
    /** 页面背景。 */
    val bg: Color,
    /** 卡片、分组。 */
    val surface: Color,
    /** 浅填充:次按钮、分段控件底、代码块底。 */
    val fill: Color,
    /** 文字三级:正文、次要、辅助。 */
    val ink: Color,
    val ink2: Color,
    val ink3: Color,
    /** 正文与辅助之间:比正文淡一点点的字(插话收成小字后用它)。 */
    val inkSoft: Color,
    /** 分隔线。 */
    val hair: Color,
    /** 卡片描边。 */
    val edge: Color,
    val accent: Color,
    val accentSoft: Color,
    /** 强调色上的文字和图标。 */
    val onAccent: Color,
    val ok: Color,
    val okSoft: Color,
    /** 「需要你」:[warn] 用于文字,[warnSolid] 用于圆点、描边。 */
    val warn: Color,
    val warnSolid: Color,
    val warnSoft: Color,
    val bad: Color,
    val badSoft: Color,
    /** 图标块的底。 */
    val neutralSoft: Color,
    /** Mika 回答的底:比页面背景深一点点的灰,和用户的蓝色气泡区分开。 */
    val answer: Color,
    /** 灰色胶囊、关着的开关。 */
    val greySoft: Color,
    /** 悬浮玻璃(输入栏、浮在内容上的按钮)的底和描边。 */
    val glass: Color,
    val glassEdge: Color,
    /** 卡片阴影;深色下卡片只靠描边,为透明。 */
    val cardShadow: Color,
    /** 悬浮元素的阴影。 */
    val floatShadow: Color,
    /** 开关的圆钮。 */
    val thumb: Color,
    /**
     * 图表里分类的颜色(例如每家服务商一种),按固定的先后取;超出的归到 [seriesOther]。
     * 只给图形上色,文字一律用 ink 三级。
     */
    val series: List<Color>,
    val seriesOther: Color,
    /** 图表的网格线。 */
    val grid: Color,
    val isDark: Boolean,
) {
    /** 换一种强调色,其余不变;淡底的透明度和原来一样(浅色 10%、深色 16%)。 */
    fun withAccent(accent: Color, onAccent: Color) = MikaColors(
        bg = bg, surface = surface, fill = fill, ink = ink, ink2 = ink2, ink3 = ink3, inkSoft = inkSoft, hair = hair, edge = edge,
        accent = accent, accentSoft = accent.copy(alpha = if (isDark) 0x29 / 255f else 0x1A / 255f), onAccent = onAccent,
        ok = ok, okSoft = okSoft, warn = warn, warnSolid = warnSolid, warnSoft = warnSoft, bad = bad, badSoft = badSoft,
        neutralSoft = neutralSoft, answer = answer, greySoft = greySoft, glass = glass, glassEdge = glassEdge,
        cardShadow = cardShadow, floatShadow = floatShadow, thumb = thumb, series = series, seriesOther = seriesOther,
        grid = grid, isDark = isDark,
    )

    /**
     * 聊天页用的颜色:浅色下页面是纯白,Mika 的回答是浅灰实色气泡,用户气泡是实色淡强调色;
     * 深色下回答是比页面亮一级的实色。实色不叠透明黑,避免发灰发脏。
     */
    fun forChat(): MikaColors {
        val page = if (isDark) bg else Color(0xFFF6F8FC)
        return MikaColors(
            bg = page, surface = surface, fill = fill, ink = ink, ink2 = ink2, ink3 = ink3, inkSoft = inkSoft, hair = hair, edge = edge,
            accent = accent, accentSoft = accentSoft, onAccent = onAccent,
            ok = ok, okSoft = okSoft, warn = warn, warnSolid = warnSolid, warnSoft = warnSoft, bad = bad, badSoft = badSoft,
            neutralSoft = neutralSoft, answer = if (isDark) Color(0xFF151A26) else Color(0xFFFFFFFF), greySoft = greySoft,
            glass = if (isDark) glass else Color(0xEBFFFFFF), glassEdge = glassEdge,
            cardShadow = cardShadow, floatShadow = floatShadow, thumb = thumb, series = series, seriesOther = seriesOther,
            grid = grid, isDark = isDark,
        )
    }

    /**
     * 简约列表页(设置、AI 电话)的配色:浅灰页面上放纯白分组,分组不描边不投影。
     * 深色下页面纯黑,分组深灰。
     */
    fun forPlainList(): MikaColors = MikaColors(
        bg = if (isDark) Color(0xFF000000) else Color(0xFFEDF1F8),
        surface = if (isDark) Color(0xFF141824) else Color(0xFFFFFFFF),
        fill = fill, ink = ink, ink2 = ink2, ink3 = ink3, inkSoft = inkSoft, hair = hair,
        edge = if (isDark) Color(0x18F2F4F8) else Color(0x12111318),
        accent = accent, accentSoft = accentSoft, onAccent = onAccent,
        ok = ok, okSoft = okSoft, warn = warn, warnSolid = warnSolid, warnSoft = warnSoft, bad = bad, badSoft = badSoft,
        neutralSoft = neutralSoft, answer = answer, greySoft = greySoft, glass = glass, glassEdge = glassEdge,
        cardShadow = Color.Transparent, floatShadow = floatShadow, thumb = thumb, series = series, seriesOther = seriesOther,
        grid = grid, isDark = isDark,
    )

    /** 用户气泡的底:淡强调色压成实色。 */
    val userBubble: Color
        get() = accent.copy(alpha = if (isDark) 0.30f else 0.17f).compositeOver(if (isDark) bg else surface)
}

val LightColors = MikaColors(
    bg = Color(0xFFF3F6FB),
    surface = Color(0xFFFFFFFF),
    fill = Color(0xFFE8EEF7),
    ink = Color(0xFF111318),
    ink2 = Color(0xFF555B66),
    ink3 = Color(0xFF6B7280),
    inkSoft = Color(0xFF373C47),
    hair = Color(0x14111318),
    edge = Color(0x12111318),
    accent = Color(0xFF2454D8),
    accentSoft = Color(0x1A2454D8),
    onAccent = Color(0xFFFFFFFF),
    ok = Color(0xFF16804B),
    okSoft = Color(0x1F16804B),
    warn = Color(0xFFA15C00),
    warnSolid = Color(0xFFE8920C),
    warnSoft = Color(0x21E8920C),
    bad = Color(0xFFD63638),
    badSoft = Color(0x1CD63638),
    neutralSoft = Color(0x0D111318),
    answer = Color(0xFFFFFFFF),
    greySoft = Color(0x24767680),
    glass = Color(0xD6FFFFFF),
    glassEdge = Color(0x14111318),
    cardShadow = Color(0xFF111318),
    floatShadow = Color(0xFF111318),
    thumb = Color(0xFFFFFFFF),
    series = listOf(Color(0xFF2454D8), Color(0xFFE0622D), Color(0xFF16804B)),
    seriesOther = Color(0xFFA5ACB8),
    grid = Color(0x12111318),
    isDark = false,
)

val DarkColors = MikaColors(
    bg = Color(0xFF0B0E14),
    surface = Color(0xFF141824),
    fill = Color(0xFF1F2536),
    ink = Color(0xFFF2F4F8),
    ink2 = Color(0xFFA0A7B4),
    ink3 = Color(0xFF78808E),
    inkSoft = Color(0xFFC8CDD6),
    hair = Color(0x17F2F4F8),
    edge = Color(0x14F2F4F8),
    accent = Color(0xFF4573F5),
    accentSoft = Color(0x294573F5),
    onAccent = Color(0xFFFFFFFF),
    ok = Color(0xFF3ECF7E),
    okSoft = Color(0x263ECF7E),
    warn = Color(0xFFFFB84D),
    warnSolid = Color(0xFFFFA726),
    warnSoft = Color(0x29FFA726),
    bad = Color(0xFFFF5C63),
    badSoft = Color(0x26FF5C63),
    neutralSoft = Color(0x14F2F4F8),
    answer = Color(0xFF151A26),
    greySoft = Color(0x38767680),
    glass = Color(0xD6141824),
    glassEdge = Color(0x1FF2F4F8),
    cardShadow = Color.Transparent,
    floatShadow = Color(0xFF000000),
    thumb = Color(0xFFFFFFFF),
    series = listOf(Color(0xFF4573F5), Color(0xFFE8703E), Color(0xFF3ECF7E)),
    seriesOther = Color(0xFF5D6473),
    grid = Color(0x14F2F4F8),
    isDark = true,
)

/** 按深浅色和强调色取整套颜色。蓝色就是 [LightColors] / [DarkColors] 本身;别的颜色只换强调色那三项。 */
fun palette(dark: Boolean, accent: ThemeAccent): MikaColors {
    val base = if (dark) DarkColors else LightColors
    if (accent == ThemeAccent.Blue) return base
    val (color, on) = accentTone(accent, dark)
    return base.withAccent(color, on)
}

/**
 * 强调色在浅色 / 深色下的取值,和它上面的文字、图标色。
 * 文字的对比度不低于默认蓝色,和页面背景的对比度不低于 3:1(见 `AccentPaletteTest`)。
 */
fun accentTone(accent: ThemeAccent, dark: Boolean): Pair<Color, Color> = when (accent) {
    ThemeAccent.Blue -> (if (dark) DarkColors else LightColors).let { it.accent to it.onAccent }
    ThemeAccent.Indigo -> Color(if (dark) 0xFF6A67F5 else 0xFF4640C6) to Color.White
    ThemeAccent.Purple -> Color(if (dark) 0xFFA44BE2 else 0xFF7B2CBE) to Color.White
    ThemeAccent.Pink -> Color(if (dark) 0xFFDF2F66 else 0xFFB01950) to Color.White
    ThemeAccent.Teal -> Color(if (dark) 0xFF0C847E else 0xFF056762) to Color.White
    // 深色下的石墨是浅灰,上面配深色字
    ThemeAccent.Graphite -> if (dark) Color(0xFFECEFF5) to Color(0xFF14161C) else Color(0xFF14161C) to Color.White
}

/** 没有包在 [MikaTheme] 里时(比如界面测试)按浅色。 */
val LocalMikaColors = staticCompositionLocalOf { LightColors }
