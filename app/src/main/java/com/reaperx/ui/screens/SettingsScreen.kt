package com.reaperx.ui.screens

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.reaperx.data.Prefs
import com.reaperx.ui.theme.Accent
import com.reaperx.ui.theme.TextMuted

@Composable
fun SettingsScreen(p: Prefs) {
    var ab by remember { mutableStateOf(p.autoBoost) }
    var he by remember { mutableStateOf(p.hudEnabled) }
    Column(Modifier.fillMaxSize().padding(20.dp)) {
        Text("SETELAN", fontSize = 26.sp, color = Accent)
        Spacer(Modifier.height(16.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("Auto Boost", color = TextMuted, modifier = Modifier.weight(1f))
            Switch(checked = ab, onCheckedChange = { ab = it; p.autoBoost = it })
        }
        Spacer(Modifier.height(10.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("Overlay HUD", color = TextMuted, modifier = Modifier.weight(1f))
            Switch(checked = he, onCheckedChange = { he = it; p.hudEnabled = it })
        }
    }
}
