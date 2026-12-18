package com.reaperx.service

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
