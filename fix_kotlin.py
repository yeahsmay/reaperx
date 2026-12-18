# fix_kotlin.py
import os

FILES = {
"app/src/main/AndroidManifest.xml": """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:tools="http://schemas.android.com/tools">
    <uses-permission android:name="android.permission.PACKAGE_USAGE_STATS" tools:ignore="ProtectedPermissions"/>
    <uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW"/>
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE"/>
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_SPECIAL_USE"/>
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS"/>
    <application
        android:name=".ReaperApp"
        android:label="@string/app_name"
        android:icon="@drawable/ic_reaper"
        android:theme="@style/Theme.ReaperX">
        <activity android:name=".ui.MainActivity" android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN"/>
                <category android:name="android.intent.category.LAUNCHER"/>
            </intent-filter>
        </activity>
        <service android:name=".service.HudService" android:exported="false"
            android:foregroundServiceType="specialUse">
            <property android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"
                android:value="performance_hud_overlay"/>
        </service>
        <provider android:name="rikka.shizuku.ShizukuProvider"
            android:authorities="${applicationId}.shizuku"
            android:enabled="true" android:exported="true"/>
    </application>
</manifest>
""",
"app/src/main/java/com/reaperx/service/HudService.kt": """package com.reaperx.service

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.graphics.PixelFormat
import android.os.IBinder
import android.provider.Settings
import android.view.Gravity
import android.view.WindowManager
import android.widget.LinearLayout
import android.widget.TextView
import com.reaperx.R
import com.reaperx.config.AppConfig
import com.reaperx.core.SystemReader
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

class HudService : Service() {
    private lateinit var wm: WindowManager
    private var view: LinearLayout? = null
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private lateinit var reader: SystemReader

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        reader = SystemReader(this)
        wm = getSystemService(Context.WINDOW_SERVICE) as WindowManager
        val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        nm.createNotificationChannel(NotificationChannel("hud", "ReaperX", NotificationManager.IMPORTANCE_LOW))
        startForeground(1, Notification.Builder(this, "hud")
            .setContentTitle("ReaperX HUD")
            .setSmallIcon(R.drawable.ic_reaper)
            .setOngoing(true)
            .build())
        if (Settings.canDrawOverlays(this)) {
            val root = LinearLayout(this)
            root.setBackgroundColor(Color.parseColor("#CC0A0A0C"))
            root.setPadding(24, 12, 24, 12)
            val p = WindowManager.LayoutParams(
                WindowManager.LayoutParams.WRAP_CONTENT,
                WindowManager.LayoutParams.WRAP_CONTENT,
                WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
                PixelFormat.TRANSLUCENT
            )
            p.gravity = Gravity.TOP or Gravity.START
            p.x = 24
            p.y = 120
            view = root
            wm.addView(root, p)
        }
        scope.launch {
            while (true) {
                val s = reader.snapshot()
                val root = view
                if (root != null) {
                    root.removeAllViews()
                    val tv = TextView(this@HudService)
                    tv.text = "RAM " + s.ramFreeMb + "MB  CPU " + s.cpuUsagePct.toInt() + "%  " + s.batteryTempC + "C"
                    tv.setTextColor(Color.WHITE)
                    tv.textSize = 12f
                    root.addView(tv)
                }
                delay(AppConfig.HUD_UPDATE_MS)
            }
        }
    }

    override fun onDestroy() {
        scope.cancel()
        view?.let { wm.removeView(it) }
        super.onDestroy()
    }
}
""",
"app/src/main/java/com/reaperx/core/ShizukuManager.kt": """package com.reaperx.core

import android.content.pm.PackageManager
import rikka.shizuku.Shizuku
import java.io.BufferedReader
import java.io.InputStreamReader

class ShizukuManager {
    @Volatile
    var permissionGranted: Boolean = false
        private set

    fun init() {
        Shizuku.addRequestPermissionResultListener { _, grantResult ->
            permissionGranted = grantResult == PackageManager.PERMISSION_GRANTED
        }
        if (Shizuku.isRemote() || !Shizuku.pingBinder()) return
        if (Shizuku.checkSelfPermission() == PackageManager.PERMISSION_GRANTED) {
            permissionGranted = true
        } else {
            Shizuku.requestPermission(0)
        }
    }

    fun isAvailable(): Boolean = Shizuku.pingBinder() && Shizuku.getVersion() >= 6

    fun runShell(cmd: String): Pair<Int, String> {
        if (!isAvailable()) return -1 to "no_shizuku"
        return try {
            val p = Shizuku.newProcess(arrayOf("sh", "-c", cmd), null, null)
            val out = BufferedReader(InputStreamReader(p.inputStream)).readText()
            p.waitFor() to out
        } catch (t: Throwable) {
            -1 to (t.message ?: "err")
        }
    }
}
""",
"app/src/main/java/com/reaperx/core/GameModeController.kt": """package com.reaperx.core

import android.app.AppOpsManager
import android.app.usage.UsageStatsManager
import android.content.Context
import android.os.Process
import com.reaperx.config.AppConfig

class GameModeController(
    private val context: Context,
    private val shizuku: ShizukuManager
) {
    enum class Mode { NORMAL, GAME }
    private var current = Mode.NORMAL

    fun hasUsageAccess(): Boolean {
        val ops = context.getSystemService(Context.APP_OPS_SERVICE) as AppOpsManager
        return ops.checkOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS, Process.myUid(), context.packageName) == AppOpsManager.MODE_ALLOWED
    }

    fun tick(): Mode {
        val usm = context.getSystemService(Context.USAGE_STATS_SERVICE) as UsageStatsManager
        val end = System.currentTimeMillis()
        val pkg = usm.queryUsageStats(UsageStatsManager.INTERVAL_DAILY, end - 10000, end)
            ?.maxByOrNull { it.lastTimeUsed }?.packageName
        val want = if (pkg in AppConfig.MONITORED_GAME_PACKAGES) Mode.GAME else Mode.NORMAL
        if (want != current) {
            current = want
            if (shizuku.isAvailable() && shizuku.permissionGranted) {
                val gov = if (want == Mode.GAME) AppConfig.GAME_MODE_GOVERNOR else AppConfig.NORMAL_GOVERNOR
                val cmd = "for p in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do echo " + gov + " > $p 2>/dev/null; done"
                shizuku.runShell(cmd)
            }
        }
        return current
    }
}
""",
"app/src/main/java/com/reaperx/ui/screens/DashboardScreen.kt": """package com.reaperx.ui.screens

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.reaperx.core.SystemStats
import com.reaperx.ui.theme.Accent
import com.reaperx.ui.theme.Amber
import com.reaperx.ui.theme.Green
import com.reaperx.ui.theme.TextMuted

@Composable
fun DashboardScreen(s: SystemStats?) {
    Column(Modifier.fillMaxSize().padding(20.dp)) {
        Text("REAPERX", fontSize = 26.sp, color = Accent)
        Spacer(Modifier.height(16.dp))
        if (s == null) {
            Text("Membaca sensor...", color = TextMuted)
            return
        }
        Text("RAM: " + s.ramFreeMb + " / " + s.ramTotalMb + " MB", color = Green, fontSize = 16.sp)
        Spacer(Modifier.height(8.dp))
        Text("CPU: " + s.cpuUsagePct.toInt() + "%", color = Amber, fontSize = 16.sp)
        Spacer(Modifier.height(8.dp))
        Text("BATERAI: " + s.batteryPct + "% - " + s.batteryTempC + " C",
            color = if (s.batteryTempC > 42f) Accent else Green, fontSize = 16.sp)
    }
}
""",
"app/src/main/java/com/reaperx/ui/screens/BoostScreen.kt": """package com.reaperx.ui.screens

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.reaperx.core.BoostEngine
import com.reaperx.core.BoostReport
import com.reaperx.ui.theme.Accent
import com.reaperx.ui.theme.TextMuted
import kotlinx.coroutines.launch

@Composable
fun BoostScreen(engine: BoostEngine) {
    var report by remember { mutableStateOf<BoostReport?>(null) }
    val scope = rememberCoroutineScope()
    Column(Modifier.fillMaxSize().padding(20.dp)) {
        Text("BOOST", fontSize = 26.sp, color = Accent)
        Spacer(Modifier.height(16.dp))
        Button(
            onClick = { scope.launch { report = engine.execute() } },
            colors = ButtonDefaults.buttonColors(containerColor = Accent)
        ) {
            Text("JALANKAN BOOST")
        }
        Spacer(Modifier.height(12.dp))
        val r = report
        if (r != null) {
            Text("Freed: " + r.freedMb + " MB (" + r.durationMs + " ms)", color = TextMuted)
        }
    }
}
""",
"app/src/main/java/com/reaperx/ui/screens/GameModeScreen.kt": """package com.reaperx.ui.screens

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.reaperx.config.AppConfig
import com.reaperx.core.GameModeController
import com.reaperx.ui.theme.Accent
import com.reaperx.ui.theme.TextMuted

@Composable
fun GameModeScreen(gm: GameModeController, on: Boolean, set: (Boolean) -> Unit) {
    Column(Modifier.fillMaxSize().padding(20.dp)) {
        Text("GAME MODE", fontSize = 26.sp, color = Accent)
        Spacer(Modifier.height(16.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("Auto Game Mode", color = TextMuted)
            Spacer(Modifier.width(12.dp))
            Switch(checked = on, onCheckedChange = set)
        }
        Spacer(Modifier.height(12.dp))
        Text("Paket game: " + AppConfig.MONITORED_GAME_PACKAGES.size, color = TextMuted, fontSize = 12.sp)
    }
}
""",
"app/src/main/java/com/reaperx/ui/screens/SettingsScreen.kt": """package com.reaperx.ui.screens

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
""",
"app/src/main/java/com/reaperx/ui/MainActivity.kt": """package com.reaperx.ui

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
""",
"app/src/main/java/com/reaperx/core/BoostEngine.kt": """package com.reaperx.core

import android.app.ActivityManager
import android.content.Context
import com.reaperx.config.AppConfig
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

data class BoostReport(
    val executed: Boolean,
    val freedMb: Long,
    val commands: List<String>,
    val durationMs: Long
)

class BoostEngine(
    private val context: Context,
    private val shizuku: ShizukuManager,
    private val reader: SystemReader
) {
    private var last = 0L

    suspend fun execute(): BoostReport = withContext(Dispatchers.IO) {
        if (System.currentTimeMillis() - last < AppConfig.BOOST_COOLDOWN_MS) {
            return@withContext BoostReport(false, 0, emptyList(), 0)
        }
        val before = reader.snapshot()
        val st = System.currentTimeMillis()
        val cmds = mutableListOf<String>()
        if (AppConfig.USE_SHIZUKU && shizuku.isAvailable() && shizuku.permissionGranted) {
            AppConfig.BOOST_COMMANDS.forEach { c ->
                shizuku.runShell(c)
                cmds += c
            }
        } else {
            val am = context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager
            am.killBackgroundProcesses(context.packageName)
            cmds += "killBackgroundProcesses"
        }
        last = System.currentTimeMillis()
        val freed = (reader.snapshot().ramFreeMb - before.ramFreeMb).coerceAtLeast(0)
        BoostReport(true, freed, cmds, System.currentTimeMillis() - st)
    }
}
""",
"app/src/main/java/com/reaperx/core/SystemReader.kt": """package com.reaperx.core

import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.BatteryManager
import com.reaperx.config.AppConfig
import java.io.File

data class SystemStats(
    val ramTotalMb: Long,
    val ramUsedMb: Long,
    val ramFreeMb: Long,
    val cpuUsagePct: Float,
    val batteryPct: Int,
    val batteryTempC: Float,
    val timestampMs: Long
)

class SystemReader(private val context: Context) {
    private var lastTotal = 0L
    private var lastIdle = 0L

    fun snapshot(): SystemStats {
        val mem = readMemInfo()
        val cpu = readCpuUsage()
        val bm = context.getSystemService(Context.BATTERY_SERVICE) as BatteryManager
        val pct = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY).coerceIn(0, 100)
        val intent = context.registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        val temp = (intent?.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0) ?: 0) / 10f
        return SystemStats(mem.first, mem.second, mem.third, cpu, pct, temp, System.currentTimeMillis())
    }

    private fun readMemInfo(): Triple<Long, Long, Long> {
        val f = File("/proc/meminfo")
        if (!f.exists()) return Triple(0, 0, 0)
        var t = 0L
        var a = 0L
        f.forEachLine { line ->
            if (line.startsWith("MemTotal:")) t = line.filter { it.isDigit() }.toLongOrNull() ?: 0L
            if (line.startsWith("MemAvailable:")) a = line.filter { it.isDigit() }.toLongOrNull() ?: 0L
        }
        val tm = t / 1024
        val fm = a / 1024
        return Triple(tm, (tm - fm).coerceAtLeast(0), fm)
    }

    private fun readCpuUsage(): Float {
        val f = File("/proc/stat")
        if (!f.exists()) return 0f
        val first = f.readLines().firstOrNull { it.startsWith("cpu ") } ?: return 0f
        val p = first.split(Regex("\\s+")).drop(1).mapNotNull { it.toLongOrNull() }
        if (p.size < 4) return 0f
        val idle = p[3] + (if (p.size > 4) p[4] else 0L)
        val tot = p.sum()
        val dt = tot - lastTotal
        val di = idle - lastIdle
        lastTotal = tot
        lastIdle = idle
        if (dt <= 0) return 0f
        return ((dt - di).toFloat() / dt.toFloat() * 100f).coerceIn(0f, 100f)
    }

    fun isUnderPressure(s: SystemStats): Boolean =
        s.ramFreeMb < AppConfig.LOW_RAM_THRESHOLD_MB || s.batteryTempC > AppConfig.HIGH_BATTERY_TEMP_C
}
""",
"app/src/main/java/com/reaperx/ReaperApp.kt": """package com.reaperx

import android.app.Application
import com.reaperx.core.ShizukuManager

class ReaperApp : Application() {
    lateinit var shizuku: ShizukuManager
        private set

    override fun onCreate() {
        super.onCreate()
        shizuku = ShizukuManager()
        shizuku.init()
    }
}
""",
"app/src/main/java/com/reaperx/config/AppConfig.kt": """package com.reaperx.config

object AppConfig {
    const val POLL_INTERVAL_MS = 1000L
    const val HUD_UPDATE_MS = 500L
    const val BOOST_COOLDOWN_MS = 8000L
    const val LOW_RAM_THRESHOLD_MB = 512L
    const val HIGH_BATTERY_TEMP_C = 42.0f
    const val USE_SHIZUKU = true
    val MONITORED_GAME_PACKAGES = listOf(
        "com.mobilelegends.mi",
        "com.tencent.ig",
        "com.pubg.imobile",
        "com.garena.game.codm",
        "com.mojang.minecraftpe",
        "com.roblox.client",
        "com.dts.freefiremax",
        "com.dts.freefireth"
    )
    val BOOST_COMMANDS = listOf(
        "sync",
        "echo 3 > /proc/sys/vm/drop_caches",
        "am kill-all"
    )
    const val GAME_MODE_GOVERNOR = "performance"
    const val NORMAL_GOVERNOR = "schedutil"
}
""",
"app/src/main/java/com/reaperx/data/Prefs.kt": """package com.reaperx.data

import android.content.Context

class Prefs(context: Context) {
    private val sp = context.getSharedPreferences("reaperx", Context.MODE_PRIVATE)
    var autoBoost: Boolean
        get() = sp.getBoolean("ab", true)
        set(v) = sp.edit().putBoolean("ab", v).apply()
    var hudEnabled: Boolean
        get() = sp.getBoolean("he", false)
        set(v) = sp.edit().putBoolean("he", v).apply()
    var gameModeAuto: Boolean
        get() = sp.getBoolean("gm", true)
        set(v) = sp.edit().putBoolean("gm", v).apply()
}
"""
}

count = 0
for path, content in FILES.items():
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    count += 1
print("OK " + str(count) + " file Kotlin & manifest ditulis ulang.")