package com.reaperx.ui

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.sp
import com.reaperx.ReaperApp
import com.reaperx.config.AppConfig
import com.reaperx.core.BoostEngine
import com.reaperx.core.GameModeController
import com.reaperx.core.SystemReader
import com.reaperx.core.SystemStats
import com.reaperx.data.Prefs
import com.reaperx.ui.screens.BoostScreen
import com.reaperx.ui.screens.DashboardScreen
import com.reaperx.ui.screens.GameModeScreen
import com.reaperx.ui.screens.SettingsScreen
import com.reaperx.ui.theme.Bg
import com.reaperx.ui.theme.ReaperTheme
import com.reaperx.ui.theme.Surface
import kotlinx.coroutines.delay

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val app = application as ReaperApp
        val rd = SystemReader(this)
        val be = BoostEngine(this, app.shizuku, rd)
        val gm = GameModeController(this, app.shizuku)
        val pf = Prefs(this)
        setContent {
            ReaperTheme {
                ReaperRoot(rd, be, gm, pf)
            }
        }
    }
}

@Composable
private fun ReaperRoot(
    rd: SystemReader,
    be: BoostEngine,
    gm: GameModeController,
    pf: Prefs
) {
    var stats by remember { mutableStateOf<SystemStats?>(null) }
    var tab by remember { mutableIntStateOf(0) }
    var ga by remember { mutableStateOf(pf.gameModeAuto) }

    LaunchedEffect(Unit) {
        while (true) {
            val s = rd.snapshot()
            stats = s
            if (pf.autoBoost && rd.isUnderPressure(s)) {
                be.execute()
            }
            if (ga && gm.hasUsageAccess()) {
                gm.tick()
            }
            delay(AppConfig.POLL_INTERVAL_MS)
        }
    }

    Scaffold(
        containerColor = Bg,
        bottomBar = {
            NavigationBar(containerColor = Surface) {
                NavigationBarItem(selected = tab == 0, onClick = { tab = 0 }, icon = { Text("D") }, label = { Text("Dash", fontSize = 10.sp) })
                NavigationBarItem(selected = tab == 1, onClick = { tab = 1 }, icon = { Text("B") }, label = { Text("Boost", fontSize = 10.sp) })
                NavigationBarItem(selected = tab == 2, onClick = { tab = 2 }, icon = { Text("G") }, label = { Text("Game", fontSize = 10.sp) })
                NavigationBarItem(selected = tab == 3, onClick = { tab = 3 }, icon = { Text("S") }, label = { Text("Set", fontSize = 10.sp) })
            }
        }
    ) { pad ->
        Box(Modifier.padding(pad)) {
            when (tab) {
                0 -> DashboardScreen(stats)
                1 -> BoostScreen(be)
                2 -> GameModeScreen(gm, ga) { ga = it; pf.gameModeAuto = it }
                3 -> SettingsScreen(pf)
            }
        }
    }
}
