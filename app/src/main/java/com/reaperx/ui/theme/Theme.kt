package com.reaperx.ui.theme
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
@Composable fun ReaperTheme(c: @Composable () -> Unit) { MaterialTheme(colorScheme = darkColorScheme(primary = Accent, background = Bg, surface = Surface, onBackground = TextPrimary, onSurface = TextPrimary), content = c) }
