package com.reaperx.service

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
