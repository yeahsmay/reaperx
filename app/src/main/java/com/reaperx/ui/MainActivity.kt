package com.reaperx.ui
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.sp
import com.reaperx.ReaperApp
import com.reaperx.config.AppConfig
import com.reaperx.core.*
import com.reaperx.data.Prefs
import com.reaperx.ui.screens.*
import com.reaperx.ui.theme.*
import kotlinx.coroutines.delay
class MainActivity : ComponentActivity() {
    override fun onCreate(s: Bundle?) {
        super.onCreate(s)
        val app = application as ReaperApp
        val rd = SystemReader(this); val be = BoostEngine(this, app.shizuku, rd); val gm = GameModeController(this, app.shizuku); val pf = Prefs(this)
        setContent {
            ReaperTheme {
                var stats by remember { mutableStateOf<SystemStats?>(null) }; var tab by remember { mutableIntStateOf(0) }; var ga by remember { mutableStateOf(pf.gameModeAuto) }
                LaunchedEffect(Unit) { while (true) { val x = rd.snapshot(); stats = x; if (pf.autoBoost && rd.isUnderPressure(x)) be.execute(); if (ga && gm.hasUsageAccess()) gm.tick(); delay(AppConfig.POLL_INTERVAL_MS) } }
                Scaffold(containerColor = Bg, bottomBar = { NavigationBar(containerColor = Surface) {
                    NavigationBarItem(tab==0, {tab=0}, icon={Text("📊")}, label={Text("Dash", fontSize=10.sp)})
                    NavigationBarItem(tab==1, {tab=1}, icon={Text("⚡")}, label={Text("Boost", fontSize=10.sp)})
                    NavigationBarItem(tab==2, {tab=2}, icon={Text("🎮")}, label={Text("Game", fontSize=10.sp)})
                    NavigationBarItem(tab==3, {tab=3}, icon={Text("⚙")}, label={Text("Set", fontSize=10.sp)})
                }}) { pad -> Box(Modifier.padding(pad)) {
                    when (tab) { 0 -> DashboardScreen(stats); 1 -> BoostScreen(be); 2 -> GameModeScreen(gm, ga) { ga = it; pf.gameModeAuto = it }; 3 -> SettingsScreen(pf) }
                } }
            }
        }
    }
}
