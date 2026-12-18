package com.reaperx.ui.screens
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.reaperx.config.AppConfig
import com.reaperx.core.GameModeController
import com.reaperx.ui.theme.*
@Composable fun GameModeScreen(gm: GameModeController, on: Boolean, set: (Boolean) -> Unit) {
    Column(Modifier.fillMaxSize().padding(20.dp)) {
        Text("GAME MODE", fontSize = 26.sp, color = Accent); Spacer(Modifier.height(16.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("Auto Game Mode", color = TextMuted); Spacer(Modifier.width(12.dp))
            Switch(checked = on, onCheckedChange = set)
        }
        Spacer(Modifier.height(12.dp))
        Text("Paket game: \${AppConfig.MONITORED_GAME_PACKAGES.size}", color = TextMuted, fontSize = 12.sp)
    }
}
