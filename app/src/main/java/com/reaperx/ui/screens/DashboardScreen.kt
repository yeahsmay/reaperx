package com.reaperx.ui.screens
import androidx.compose.foundation.layout.*
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.reaperx.core.SystemStats
import com.reaperx.ui.theme.*
@Composable fun DashboardScreen(s: SystemStats?) {
    Column(Modifier.fillMaxSize().padding(20.dp)) {
        Text("REAPERX", fontSize = 26.sp, color = Accent); Spacer(Modifier.height(16.dp))
        if (s == null) { Text("Membaca...", color = TextMuted); return }
        Text("RAM: \${s.ramFreeMb} / \${s.ramTotalMb} MB", color = Green, fontSize = 16.sp); Spacer(Modifier.height(8.dp))
        Text("CPU: \${s.cpuUsagePct.toInt()}%", color = Amber, fontSize = 16.sp); Spacer(Modifier.height(8.dp))
        Text("BATERAI: \${s.batteryPct}% • \${s.batteryTempC}°C", color = if (s.batteryTempC > 42f) Accent else Green, fontSize = 16.sp)
    }
}
