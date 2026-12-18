# fix6.py
import os

FILES = {
"app/src/main/java/com/reaperx/core/SystemReader.kt": r"""package com.reaperx.core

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
    private var primed = false
    private val cores = Runtime.getRuntime().availableProcessors().coerceAtLeast(1)

    fun snapshot(): SystemStats {
        return runCatching {
            val mem = readMemInfo()
            val cpu = readCpuPercent()
            val bm = context.getSystemService(Context.BATTERY_SERVICE) as? BatteryManager
            val pct = bm?.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)?.coerceIn(0, 100) ?: 0
            val intent = context.registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
            val temp = (intent?.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0) ?: 0) / 10f
            SystemStats(mem.first, mem.second, mem.third, cpu, pct, temp, System.currentTimeMillis())
        }.getOrElse {
            SystemStats(0, 0, 0, 0f, 0, 0f, System.currentTimeMillis())
        }
    }

    private fun readMemInfo(): Triple<Long, Long, Long> {
        val f = File("/proc/meminfo")
        if (!f.exists() || !f.canRead()) return Triple(0, 0, 0)
        var t = 0L
        var a = 0L
        runCatching {
            f.forEachLine { line ->
                if (line.startsWith("MemTotal:")) t = line.filter { it.isDigit() }.toLongOrNull() ?: 0L
                if (line.startsWith("MemAvailable:")) a = line.filter { it.isDigit() }.toLongOrNull() ?: 0L
            }
        }
        val tm = t / 1024
        val fm = a / 1024
        return Triple(tm, (tm - fm).coerceAtLeast(0), fm)
    }

    private fun readCpuPercent(): Float {
        val viaDelta = readCpuDelta()
        if (viaDelta > 0f) return viaDelta
        return readLoadAvgPercent()
    }

    private fun readCpuDelta(): Float {
        val f = File("/proc/stat")
        if (!f.exists() || !f.canRead()) return 0f
        val lines = runCatching { f.readLines() }.getOrDefault(emptyList())
        val first = lines.firstOrNull { it.startsWith("cpu ") } ?: return 0f
        val p = first.trim().split(Regex("[ \t]+")).drop(1).mapNotNull { it.toLongOrNull() }
        if (p.size < 4) return 0f
        val idle = p[3] + (if (p.size > 4) p[4] else 0L)
        val total = p.sum()
        if (!primed) {
            lastTotal = total
            lastIdle = idle
            primed = true
            return 0f
        }
        val dt = total - lastTotal
        val di = idle - lastIdle
        lastTotal = total
        lastIdle = idle
        if (dt <= 0) return 0f
        return ((dt - di).toFloat() / dt.toFloat() * 100f).coerceIn(0f, 100f)
    }

    private fun readLoadAvgPercent(): Float {
        return runCatching {
            val f = File("/proc/loadavg")
            if (!f.exists() || !f.canRead()) return 0f
            val tokens = f.readText().trim().split(Regex("[ \t]+"))
            val load1 = tokens.firstOrNull()?.toFloatOrNull() ?: 0f
            val pct = (load1 / cores.toFloat()) * 100f
            pct.coerceIn(0f, 100f)
        }.getOrDefault(0f)
    }

    fun isUnderPressure(s: SystemStats): Boolean =
        s.ramFreeMb < AppConfig.LOW_RAM_THRESHOLD_MB || s.batteryTempC > AppConfig.HIGH_BATTERY_TEMP_C
}
""",
"app/src/main/java/com/reaperx/service/HudService.kt": r"""package com.reaperx.service

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.app.usage.UsageStatsManager
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.graphics.PixelFormat
import android.os.IBinder
import android.provider.Settings
import android.view.Gravity
import android.view.MotionEvent
import android.view.WindowManager
import android.widget.LinearLayout
import android.widget.TextView
import com.reaperx.R
import com.reaperx.ReaperApp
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
    private var params: WindowManager.LayoutParams? = null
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

        if (!Settings.canDrawOverlays(this)) {
            stopSelf()
            return
        }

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
        params = p
        attachDrag(root, p)
        wm.addView(root, p)

        scope.launch {
            while (true) {
                runCatching {
                    val s = reader.snapshot()
                    val inGame = isGameForeground()
                    val tag = if (inGame) "[GAME] " else ""
                    val tv = TextView(this@HudService)
                    tv.text = tag + "RAM " + s.ramFreeMb + "MB CPU " + s.cpuUsagePct.toInt() + "% " + s.batteryTempC + "C"
                    tv.setTextColor(if (inGame) Color.parseColor("#FF3B30") else Color.WHITE)
                    tv.textSize = 12f
                    view?.removeAllViews()
                    view?.addView(tv)
                }
                delay(AppConfig.HUD_UPDATE_MS)
            }
        }
    }

    private fun attachDrag(root: LinearLayout, p: WindowManager.LayoutParams) {
        var dx = 0
        var dy = 0
        root.setOnTouchListener { _, e ->
            when (e.action) {
                MotionEvent.ACTION_DOWN -> {
                    dx = e.rawX.toInt() - p.x
                    dy = e.rawY.toInt() - p.y
                    true
                }
                MotionEvent.ACTION_MOVE -> {
                    p.x = e.rawX.toInt() - dx
                    p.y = e.rawY.toInt() - dy
                    runCatching { wm.updateViewLayout(root, p) }
                    true
                }
                else -> false
            }
        }
    }

    private fun isGameForeground(): Boolean {
        val app = application as? ReaperApp
        val sz = app?.shizuku
        if (sz != null && sz.isAvailable() && sz.permissionGranted) {
            val out = runCatching { sz.runShell("dumpsys activity activities | grep mResumedActivity").second }.getOrDefault("")
            if (AppConfig.MONITORED_GAME_PACKAGES.any { out.contains(it) }) return true
        }
        return runCatching {
            val usm = getSystemService(Context.USAGE_STATS_SERVICE) as UsageStatsManager
            val end = System.currentTimeMillis()
            val pkg = usm.queryUsageStats(UsageStatsManager.INTERVAL_DAILY, end - 10000, end)
                ?.maxByOrNull { it.lastTimeUsed }?.packageName
            pkg in AppConfig.MONITORED_GAME_PACKAGES
        }.getOrDefault(false)
    }

    override fun onDestroy() {
        scope.cancel()
        runCatching { view?.let { wm.removeView(it) } }
        super.onDestroy()
    }
}
""",
"app/src/main/java/com/reaperx/ui/MainActivity.kt": r"""package com.reaperx.ui

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.ScrollView
import android.widget.TextView
import com.reaperx.ReaperApp
import com.reaperx.core.BoostEngine
import com.reaperx.core.GameModeController
import com.reaperx.core.ShizukuManager
import com.reaperx.core.SystemReader
import com.reaperx.data.Prefs
import com.reaperx.service.HudService
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

class MainActivity : Activity() {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private var pollJob: Job? = null
    private lateinit var reader: SystemReader
    private lateinit var boost: BoostEngine
    private lateinit var gm: GameModeController
    private lateinit var prefs: Prefs
    private lateinit var shizuku: ShizukuManager
    private lateinit var tvStats: TextView
    private lateinit var tvInfo: TextView
    private lateinit var ramBar: ProgressBar

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        runCatching {
            if (Build.VERSION.SDK_INT >= 33 &&
                checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 100)
            }
        }
        val app = application as? ReaperApp
        shizuku = app?.shizuku ?: ShizukuManager()
        reader = SystemReader(this)
        prefs = Prefs(this)
        boost = BoostEngine(this, shizuku, reader)
        gm = GameModeController(this, shizuku)

        val root = LinearLayout(this)
        root.orientation = LinearLayout.VERTICAL
        root.setBackgroundColor(Color.parseColor("#0A0A0C"))
        root.setPadding(48, 80, 48, 48)

        val title = TextView(this)
        title.text = "REAPERX"
        title.setTextColor(Color.parseColor("#FF3B30"))
        title.textSize = 28f
        title.gravity = Gravity.CENTER
        root.addView(title)

        val sub = TextView(this)
        sub.text = "Performance & Game Overlay Suite"
        sub.setTextColor(Color.parseColor("#9AA0A6"))
        sub.textSize = 12f
        sub.gravity = Gravity.CENTER
        sub.setPadding(0, 8, 0, 32)
        root.addView(sub)

        ramBar = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal)
        ramBar.max = 100
        root.addView(ramBar)

        tvStats = TextView(this)
        tvStats.setTextColor(Color.WHITE)
        tvStats.textSize = 16f
        tvStats.setPadding(0, 32, 0, 32)
        tvStats.text = "Membaca sensor..."
        root.addView(tvStats)

        fun addBtn(label: String, bg: String, action: () -> Unit) {
            val b = Button(this)
            b.text = label
            b.setTextColor(Color.WHITE)
            val d = GradientDrawable()
            d.setColor(Color.parseColor(bg))
            d.cornerRadius = 24f
            b.background = d
            b.setOnClickListener { runCatching { action() } }
            root.addView(b)
        }

        addBtn("JALANKAN BOOST", "#FF3B30") {
            scope.launch {
                val r = boost.execute(false)
                tvInfo.text = "Freed: " + r.freedMb + " MB (" + r.durationMs + " ms)"
            }
        }

        addBtn("GAME MODE BOOST (AGGRESSIVE)", "#8E24AA") {
            scope.launch {
                val r = boost.execute(true)
                tvInfo.text = "Aggressive: " + r.freedMb + " MB, " + r.commands.size + " cmd"
            }
        }

        addBtn("TOGGLE OVERLAY HUD", "#2A2D34") {
            if (!Settings.canDrawOverlays(this)) {
                startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                    Uri.parse("package:" + packageName)))
                tvInfo.text = "Izin overlay dibuka."
                return@addBtn
            }
            if (prefs.hudEnabled) {
                stopService(Intent(this, HudService::class.java))
                prefs.hudEnabled = false
                tvInfo.text = "HUD: OFF"
            } else {
                val i = Intent(this, HudService::class.java)
                if (Build.VERSION.SDK_INT >= 26) startForegroundService(i) else startService(i)
                prefs.hudEnabled = true
                tvInfo.text = "HUD: ON"
            }
        }

        addBtn("TOGGLE AUTO GAME MODE", "#2A2D34") {
            prefs.gameModeAuto = !prefs.gameModeAuto
            tvInfo.text = "Auto Game: " + prefs.gameModeAuto
        }

        addBtn("IZIN USAGE ACCESS", "#1E88E5") {
            startActivity(Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS))
            tvInfo.text = "Aktifkan ReaperX di Usage Access lalu kembali."
        }

        addBtn("IZIN OVERLAY", "#1E88E5") {
            startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                Uri.parse("package:" + packageName)))
            tvInfo.text = "Aktifkan Display over other apps lalu kembali."
        }

        addBtn("IZIN SHIZUKU", "#1E88E5") {
            runCatching {
                if (!shizuku.isAvailable()) {
                    startActivity(packageManager.getLaunchIntentForPackage("moe.shizuku.privileged.api"))
                } else {
                    val cls = Class.forName("rikka.shizuku.Shizuku")
                    val m = cls.getMethod("requestPermission", Int::class.javaPrimitiveType)
                    m.invoke(null, 0)
                }
            }
            tvInfo.text = "Shizuku: cek notifikasi izin."
        }

        tvInfo = TextView(this)
        tvInfo.setTextColor(Color.parseColor("#9AA0A6"))
        tvInfo.textSize = 13f
        tvInfo.setPadding(0, 32, 0, 0)
        root.addView(tvInfo)

        val scroll = ScrollView(this)
        scroll.addView(root)
        setContentView(scroll)

        pollJob = scope.launch {
            while (true) {
                runCatching {
                    val s = reader.snapshot()
                    val pct = if (s.ramTotalMb > 0) (s.ramUsedMb * 100 / s.ramTotalMb).toInt() else 0
                    ramBar.progress = pct
                    val sz = if (shizuku.isAvailable() && shizuku.permissionGranted) "AKTIF" else "OFF"
                    tvStats.text = "RAM " + s.ramFreeMb + " / " + s.ramTotalMb + " MB (" + pct + "%)\n" +
                        "CPU " + s.cpuUsagePct.toInt() + "%\n" +
                        "BATERAI " + s.batteryPct + "% " + s.batteryTempC + " C\n" +
                        "SHIZUKU: " + sz
                    if (prefs.autoBoost && reader.isUnderPressure(s)) boost.execute(false)
                    if (prefs.gameModeAuto && gm.hasUsageAccess()) gm.tick()
                }
                delay(1000L)
            }
        }
    }

    override fun onDestroy() {
        pollJob?.cancel()
        scope.cancel()
        super.onDestroy()
    }
}
"""
}

for path, content in FILES.items():
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
print("OK v4 ditulis")
