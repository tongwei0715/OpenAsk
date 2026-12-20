package com.wangzan101.mika.settings.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextDirection
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.wangzan101.mika.R
import com.wangzan101.mika.core.device.shell.BuiltinShellStatus
import com.wangzan101.mika.settings.AccessibilityState
import com.wangzan101.mika.settings.Prerequisites
import com.wangzan101.mika.settings.Problem
import com.wangzan101.mika.settings.SystemStatus
import com.wangzan101.mika.ui.components.DirectionalIcon
import com.wangzan101.mika.ui.components.MikaLogo
import com.wangzan101.mika.ui.components.OpenAskBrandMark
import com.wangzan101.mika.ui.components.OpenAskWordmark
import com.wangzan101.mika.ui.components.SquircleShape
import com.wangzan101.mika.ui.theme.MikaIcons
import com.wangzan101.mika.ui.theme.MikaTheme
import com.wangzan101.mika.ui.theme.MikaType
import com.wangzan101.mika.ui.theme.OpenAskBrand

/**
 * 设置页顶部 OpenAsk 就绪总览卡：仅在无阻塞/警告问题时展示（有问题时由 [StatusSummary] 接管）。
 * 展示最新 OpenAsk Logo、当前主模型与手机能力状态胶囊，点击直达对应配置页。
 */
@Composable
internal fun OpenAskReadinessCard(
    status: SystemStatus,
    check: Prerequisites.Check,
    mainModel: String?,
    versionName: String = "",
    evolutionSummary: String? = null,
    onOpenModels: () -> Unit,
    onOpenPhoneOps: () -> Unit,
    onOpenEvolution: (() -> Unit)? = null,
) {
    val hasProblem = check.problems.any { it != Problem.FocusMayLeak }
    if (hasProblem) return

    val c = MikaTheme.colors
    val shape = ReadinessCardShape
    val phoneReady = status.sdkInt >= Prerequisites.MIN_SDK &&
        status.builtinShell == BuiltinShellStatus.Running &&
        status.accessibility == AccessibilityState.On
    val phoneLabel = when {
        status.sdkInt < Prerequisites.MIN_SDK -> stringResource(R.string.pill_unsupported)
        phoneReady -> stringResource(R.string.pill_available)
        else -> stringResource(R.string.pill_needs_attention)
    }
    val modelTitle = stringResource(R.string.settings_model)
    val modelValue = mainModel ?: stringResource(R.string.settings_not_set)
    val phoneTitle = stringResource(R.string.settings_phone_ops)

    Column(
        Modifier
            .fillMaxWidth()
            .padding(bottom = 12.dp)
            .clip(shape)
            .background(OpenAskBrand.tonalCardBg(c.isDark))
            .border(0.5.dp, c.edge, shape)
            .padding(16.dp)
            .testTag("openask-readiness-card"),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Row(
            Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            MikaLogo(
                size = 40.dp,
                shape = SquircleShape,
                modifier = Modifier.border(0.5.dp, c.edge, SquircleShape),
            )
            Column(Modifier.weight(1f)) {
                OpenAskWordmark(fontSize = 18.sp)
                if (versionName.isNotBlank()) {
                    Text(
                        "v$versionName",
                        Modifier.padding(top = 2.dp),
                        style = MikaType.Hint.copy(textDirection = TextDirection.Ltr),
                        color = c.ink3,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
            }
            Box(
                Modifier
                    .size(32.dp)
                    .clip(CircleShape)
                    .background(OpenAskBrand.activePillBg(c.isDark)),
                contentAlignment = Alignment.Center,
            ) {
                OpenAskBrandMark(
                    size = 16.dp,
                    tint = OpenAskBrand.activePillInk(c.isDark),
                    contentDescription = null,
                )
            }
        }
        Row(
            Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            ReadinessChip(
                label = modelTitle,
                value = modelValue,
                ok = mainModel != null,
                onClick = onOpenModels,
                modifier = Modifier.weight(1f),
            )
            ReadinessChip(
                label = phoneTitle,
                value = phoneLabel,
                ok = phoneReady,
                onClick = onOpenPhoneOps,
                modifier = Modifier.weight(1f),
            )
        }
        onOpenEvolution?.let { openEvolution ->
            val evoTitle = stringResource(R.string.openask_evolution_title)
            val evoValue = evolutionSummary ?: stringResource(R.string.openask_evolution_sub)
            Row(
                Modifier
                    .fillMaxWidth()
                    .clip(ReadinessChipShape)
                    .background(c.surface)
                    .border(0.5.dp, c.edge, ReadinessChipShape)
                    .clickable(role = Role.Button, onClick = openEvolution)
                    .clearAndSetSemantics {
                        role = Role.Button
                        contentDescription = "$evoTitle · $evoValue"
                    }
                    .padding(horizontal = 12.dp, vertical = 9.dp)
                    .testTag("openask-readiness-evolution"),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                OpenAskBrandMark(size = 14.dp, tint = c.accent, contentDescription = null)
                Text(
                    evoTitle,
                    style = MikaType.Hint.copy(fontWeight = FontWeight.SemiBold),
                    color = c.ink,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                Text(
                    evoValue,
                    Modifier.weight(1f),
                    style = MikaType.Micro,
                    color = c.ink3,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                DirectionalIcon(MikaIcons.Chevron, null, Modifier.size(13.dp), tint = c.ink3)
            }
        }
    }
}

@Composable
private fun ReadinessChip(
    label: String,
    value: String,
    ok: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val c = MikaTheme.colors
    Column(
        modifier
            .clip(ReadinessChipShape)
            .background(c.surface)
            .border(0.5.dp, c.edge, ReadinessChipShape)
            .clickable(role = Role.Button, onClick = onClick)
            // 合并为整块按钮语义：播报更完整，同时避免与下方设置列表项的同名文本节点冲突
            .clearAndSetSemantics {
                role = Role.Button
                contentDescription = "$label · $value"
            }
            .padding(horizontal = 12.dp, vertical = 9.dp),
        verticalArrangement = Arrangement.spacedBy(3.dp),
    ) {
        Row(
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            Box(
                Modifier
                    .size(7.dp)
                    .clip(CircleShape)
                    .background(if (ok) c.ok else c.warnSolid),
            )
            Text(
                label,
                style = MikaType.Micro,
                color = c.ink3,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
        }
        Text(
            value,
            style = MikaType.Hint.copy(fontWeight = FontWeight.SemiBold),
            color = c.ink,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

private val ReadinessCardShape = RoundedCornerShape(22.dp)
private val ReadinessChipShape = RoundedCornerShape(14.dp)
