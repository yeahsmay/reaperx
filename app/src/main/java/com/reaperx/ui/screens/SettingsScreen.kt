package com.reaperx.ui.screens
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.reaperx.data.Prefs
import com.reaperx.ui.theme.*
@Composable fun SettingsScreen(p: Prefs) {
    var ab by remember { mutableStateOf(p.autoBoost) }; var he by remember { mutableStateOf(p.hudEnabled) }
    Column(Modifier.fillMaxSize().padding(20.dp)) {
        Text("SETELAN", fontSize = 26.sp, color = Accent); Spacer(Modifier.height(16.dp))
        Row(verticalAlignment = Alignment.CenterVertically) { Text("Auto Boost", color = TextMuted, modifier = Modifier.weight(1f)); Switch(ab, { ab = it; p.autoBoost = it }) }
        Spacer(Modifier.height(10.dp))
        Row(verticalAlignment = Alignment.CenterVertically) { Text("Overlay HUD", color = TextMuted, modifier = Modifier.weight(1f)); Switch(he, { he = it; p.hudEnabled = it }) }
    }
}
