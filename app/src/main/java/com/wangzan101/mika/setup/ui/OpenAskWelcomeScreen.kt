package com.wangzan101.mika.setup.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.wangzan101.mika.ui.components.MikaButton
import com.wangzan101.mika.ui.components.OpenAskBrandPill
import com.wangzan101.mika.ui.components.OpenAskDialogueWavesLogo
import com.wangzan101.mika.ui.components.PageBackground
import com.wangzan101.mika.ui.components.ProgressDots
import com.wangzan101.mika.ui.theme.MikaTheme
import com.wangzan101.mika.ui.theme.MikaType
import com.wangzan101.mika.ui.theme.OpenAskBrand

/** OpenAsk 品牌欢迎页：最新 Logo 英雄区 + 渐变主标题 + Material 3 色阶能力卡片。 */
@Composable
fun OpenAskWelcomeScreen(onStart: () -> Unit) {
    val c = MikaTheme.colors
    PageBackground {
        Column(
            Modifier
                .fillMaxSize()
                .windowInsetsPadding(WindowInsets.statusBars)
                .windowInsetsPadding(WindowInsets.navigationBars),
        ) {
            Column(
                Modifier
                    .weight(1f)
                    .verticalScroll(rememberScrollState())
                    .padding(horizontal = 20.dp),
            ) {
                Column(
                    Modifier
                        .fillMaxWidth()
                        .padding(top = 36.dp, bottom = 22.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                ) {
                    OpenAskDialogueWavesLogo(size = 72.dp, reduceMotion = MikaTheme.reduceMotion)
                    OpenAskBrandPill(Modifier.padding(top = 16.dp))
                    Text(
                        WelcomeCopy.TITLE,
                        Modifier.padding(top = 14.dp),
                        style = MikaType.LargeTitle.copy(
                            fontSize = 30.sp,
                            lineHeight = 37.sp,
                            brush = OpenAskBrand.heroGradient(c.isDark),
                        ),
                        textAlign = TextAlign.Center,
                    )
                    Text(
                        WelcomeCopy.LEAD,
                        Modifier
                            .padding(top = 8.dp)
                            .widthIn(max = 310.dp),
                        style = MikaType.Value,
                        color = c.ink2,
                        textAlign = TextAlign.Center,
                    )
                }

                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    WelcomeCopy.FEATURES.forEach { f ->
                        WelcomeFeatureCard(f.icon, f.title, f.body)
                    }
                }
                Spacer(Modifier.height(16.dp))
            }

            Column(
                Modifier
                    .fillMaxWidth()
                    .padding(start = 20.dp, end = 20.dp, top = 8.dp, bottom = 14.dp),
            ) {
                ProgressDots(Onboarding.DOTS, Onboarding.dot(OnboardingStep.Welcome), Modifier.padding(top = 4.dp))
                Text(
                    WelcomeCopy.NOTE,
                    Modifier
                        .fillMaxWidth()
                        .padding(top = 10.dp, bottom = 12.dp, start = 12.dp, end = 12.dp),
                    style = MikaType.Hint,
                    color = c.ink3,
                    textAlign = TextAlign.Center,
                )
                MikaButton(
                    WelcomeCopy.START,
                    onStart,
                    Modifier
                        .fillMaxWidth()
                        .testTag("welcome-start"),
                )
            }
        }
    }
}

@Composable
private fun WelcomeFeatureCard(icon: ImageVector, title: String, body: String) {
    val c = MikaTheme.colors
    val shape = WelcomeCardShape
    Row(
        Modifier
            .fillMaxWidth()
            .clip(shape)
            .background(OpenAskBrand.tonalCardBg(c.isDark))
            .border(0.5.dp, c.edge, shape)
            .padding(horizontal = 16.dp, vertical = 14.dp),
        horizontalArrangement = Arrangement.spacedBy(14.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            Modifier
                .size(38.dp)
                .clip(CircleShape)
                .background(OpenAskBrand.activePillBg(c.isDark)),
            contentAlignment = Alignment.Center,
        ) {
            Icon(icon, null, Modifier.size(19.dp), tint = OpenAskBrand.activePillInk(c.isDark))
        }
        Column(Modifier.weight(1f)) {
            Text(title, style = MikaType.Value.copy(fontWeight = FontWeight.SemiBold), color = c.ink)
            Text(body, Modifier.padding(top = 2.dp), style = MikaType.Caption, color = c.ink2)
        }
    }
}

private val WelcomeCardShape = RoundedCornerShape(20.dp)
