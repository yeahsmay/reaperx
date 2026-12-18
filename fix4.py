# fix4.py
import os

FILES = {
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
        val shizuku = app?.shizuku ?: ShizukuManager()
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
                val r = boost.execute()
                tvInfo.text = "Freed: " + r.freedMb + " MB (" + r.durationMs + " ms)\n" +
                    r.commands.joinToString(" | ")
            }
        }

        addBtn("TOGGLE OVERLAY HUD", "#2A2D34") {
            if (!Settings.canDrawOverlays(this)) {
                startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                    Uri.parse("package:" + packageName)))
                tvInfo.text = "Izin overlay dibuka, tekan lagi setelah allow."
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
                    tvStats.text = "RAM " + s.ramFreeMb + " / " + s.ramTotalMb + " MB (" + pct + "%)\n" +
                        "CPU " + s.cpuUsagePct.toInt() + "%\n" +
                        "BATERAI " + s.batteryPct + "% " + s.batteryTempC + " C"
                    if (prefs.autoBoost && reader.isUnderPressure(s)) boost.execute()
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
""",
"app/src/main/java/com/reaperx/service/HudService.kt": r"""package com.reaperx.service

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
        wm.addView(root, p)

        scope.launch {
            while (true) {
                runCatching {
                    val s = reader.snapshot()
                    val tv = TextView(this@HudService)
                    tv.text = "RAM " + s.ramFreeMb + "MB  CPU " + s.cpuUsagePct.toInt() + "%  " + s.batteryTempC + "C"
                    tv.setTextColor(Color.WHITE)
                    tv.textSize = 12f
                    view?.removeAllViews()
                    view?.addView(tv)
                }
                delay(AppConfig.HUD_UPDATE_MS)
            }
        }
    }

    override fun onDestroy() {
        scope.cancel()
        runCatching { view?.let { wm.removeView(it) } }
        super.onDestroy()
    }
}
"""
}

for path, content in FILES.items():
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
print("OK v2 ditulis")
