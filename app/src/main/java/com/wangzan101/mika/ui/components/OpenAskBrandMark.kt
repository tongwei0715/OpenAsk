package com.wangzan101.mika.ui.components

import androidx.annotation.DrawableRes
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.size
import androidx.compose.material3.Icon
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.path
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.wangzan101.mika.R
import com.wangzan101.mika.ui.theme.MikaTheme
import kotlin.math.PI
import kotlin.math.sin

/** OpenAsk Brand Logo Kit v2 palette tokens (Reciprocal Dialogue Waves). */
object OpenAskBrandColors {
    val BrandCobalt = Color(0xFF1B3FE4)
    val DarkCobalt = Color(0xFF5B82FF)
    val Ink = Color(0xFF141820)
    val DarkBackground = Color(0xFF0F1424)
    val LightBackground = Color(0xFFFFFFFF)
}

@DrawableRes
val OpenAskBrandMarkDrawableRes: Int = R.drawable.ic_openask_mark

val OpenAskBrandMarkVector: ImageVector by lazy {
    ImageVector.Builder(
        name = "OpenAskBrandMark",
        defaultWidth = 24.dp,
        defaultHeight = 24.dp,
        viewportWidth = 24f,
        viewportHeight = 24f,
    ).apply {
        path(
            fill = null,
            stroke = SolidColor(OpenAskBrandColors.BrandCobalt),
            strokeLineWidth = 2.0890f,
            strokeLineCap = StrokeCap.Round,
            strokeLineJoin = StrokeJoin.Round,
        ) {
            // ll_outer
            moveTo(3.7056f, 11.1706f)
            arcTo(
                horizontalEllipseRadius = 9.1238f,
                verticalEllipseRadius = 9.1238f,
                theta = 0f,
                isMoreThanHalf = false,
                isPositiveArc = true,
                x1 = 12.8294f,
                y1 = 20.2944f,
            )
            // ll_inner
            moveTo(3.7056f, 15.2256f)
            arcTo(
                horizontalEllipseRadius = 5.0688f,
                verticalEllipseRadius = 5.0688f,
                theta = 0f,
                isMoreThanHalf = false,
                isPositiveArc = true,
                x1 = 8.7744f,
                y1 = 20.2944f,
            )
            // ur_outer
            moveTo(20.2944f, 12.8294f)
            arcTo(
                horizontalEllipseRadius = 9.1238f,
                verticalEllipseRadius = 9.1238f,
                theta = 0f,
                isMoreThanHalf = false,
                isPositiveArc = true,
                x1 = 11.1706f,
                y1 = 3.7056f,
            )
            // ur_inner
            moveTo(20.2944f, 8.7744f)
            arcTo(
                horizontalEllipseRadius = 5.0688f,
                verticalEllipseRadius = 5.0688f,
                theta = 0f,
                isMoreThanHalf = false,
                isPositiveArc = true,
                x1 = 15.2256f,
                y1 = 3.7056f,
            )
        }
    }.build()
}

/** Reciprocal Dialogue Waves brand mark for in-app Compose surfaces. */
@Composable
fun OpenAskBrandMark(
    modifier: Modifier = Modifier,
    size: Dp = 24.dp,
    tint: Color = MikaTheme.colors.accent,
    contentDescription: String? = null,
) {
    Icon(
        imageVector = OpenAskBrandMarkVector,
        contentDescription = contentDescription,
        tint = tint,
        modifier = modifier.size(size),
    )
}

/**
 * 平滑双声脉冲包络：在周期 [0, 1) 的 [start, start + duration] 窗口内输出 sin²(πu) ∈ [0, 1]，
 * 让两道弧波像声波发声与回应一样自然起落。
 */
internal fun dialogueWavePulse(phase: Float, start: Float, duration: Float): Float {
    if (duration <= 0f) return 0f
    val wrapped = ((phase % 1f) + 1f) % 1f
    val elapsed = ((wrapped - start) % 1f + 1f) % 1f
    if (elapsed >= duration) return 0f
    val s = sin(PI * (elapsed / duration)).toFloat()
    return (s * s).coerceIn(0f, 1f)
}

/**
 * OpenAsk 双声共鸣波动态徽章（Reciprocal Dialogue Waves）：
 * 左下两道弧（用户提问波）先后向外漾出，随后右上两道弧（AI 回应波）彼此接力回应；
 * 开启减弱动态效果时回退为标准静态双声波标志。
 */
@Composable
fun OpenAskDialogueWavesLogo(
    size: Dp = 56.dp,
    reduceMotion: Boolean = false,
    modifier: Modifier = Modifier,
) {
    val c = MikaTheme.colors
    val phaseState = if (reduceMotion) null else rememberInfiniteTransition(label = "openask-dialogue-waves").animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 2800, easing = LinearEasing),
            repeatMode = RepeatMode.Restart,
        ),
        label = "openask-dialogue-phase",
    )

    val tileBg = if (c.isDark) Color(0xFF141B2D) else OpenAskBrandColors.LightBackground
    val waveColor = if (c.isDark) OpenAskBrandColors.DarkCobalt else OpenAskBrandColors.BrandCobalt

    Box(
        modifier
            .size(size)
            .shadow(
                elevation = if (c.isDark) 0.dp else 10.dp,
                shape = SquircleShape,
                clip = false,
                ambientColor = waveColor.copy(alpha = 0.16f),
                spotColor = waveColor.copy(alpha = 0.22f),
            )
            .clip(SquircleShape)
            .background(tileBg)
            .border(0.75.dp, c.edge, SquircleShape),
        contentAlignment = Alignment.Center,
    ) {
        Canvas(Modifier.fillMaxSize()) {
            // 仅在绘制阶段读取动画相位，避免 60/120fps 触发外层容器与阴影每帧重组
            val phase = phaseState?.value ?: -1f
            val k = this.size.minDimension / 100f
            val scale = 1.04f
            val baseSw = 6.8f * scale * k
            val rIn = 16.5f * scale * k
            val rOut = 29.7f * scale * k
            val cx1 = (50f + (23f - 50f) * scale) * k
            val cy1 = (50f + (77f - 50f) * scale) * k
            val cx2 = (50f + (77f - 50f) * scale) * k
            val cy2 = (50f + (23f - 50f) * scale) * k

            fun drawWave(cx: Float, cy: Float, baseR: Float, startAngle: Float, pulse: Float, isOuter: Boolean) {
                val animated = !reduceMotion && phase >= 0f
                val alpha = if (animated) 0.34f + 0.66f * pulse else 1f
                val swell = if (animated) (if (isOuter) 2.2f else 1.5f) * k * pulse else 0f
                val r = baseR + swell
                val sw = if (animated) baseSw * (0.94f + 0.14f * pulse) else baseSw
                drawArc(
                    color = waveColor.copy(alpha = alpha),
                    startAngle = startAngle,
                    sweepAngle = 90f,
                    useCenter = false,
                    topLeft = Offset(cx - r, cy - r),
                    size = Size(r * 2f, r * 2f),
                    style = Stroke(width = sw, cap = StrokeCap.Round),
                )
            }

            // 前半拍：左下角（提问方）内弧先发声、外弧顺势漾向中心
            val llInner = if (phase >= 0f) dialogueWavePulse(phase, start = 0.00f, duration = 0.34f) else 0f
            val llOuter = if (phase >= 0f) dialogueWavePulse(phase, start = 0.11f, duration = 0.36f) else 0f
            // 后半拍：右上角（回应方）内弧接话、外弧向中心回响
            val urInner = if (phase >= 0f) dialogueWavePulse(phase, start = 0.50f, duration = 0.34f) else 0f
            val urOuter = if (phase >= 0f) dialogueWavePulse(phase, start = 0.61f, duration = 0.36f) else 0f

            drawWave(cx1, cy1, rIn, 270f, llInner, isOuter = false)
            drawWave(cx1, cy1, rOut, 270f, llOuter, isOuter = true)
            drawWave(cx2, cy2, rIn, 90f, urInner, isOuter = false)
            drawWave(cx2, cy2, rOut, 90f, urOuter, isOuter = true)
        }
    }
}
