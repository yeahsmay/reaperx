package com.reaperx.ui.theme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
private val scheme = darkColorScheme(
    primary = Accent,
    background = Bg,
    surface = Surface,
    onBackground = TextPrimary,
    onSurface = TextPrimary
)
@Composable
fun ReaperTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = scheme, typography = ReaperTypography, content = content)
}
