package com.reaperx.service
import android.app.*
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
import kotlinx.coroutines.*
class HudService : Service() {
    private lateinit var wm: WindowManager; private var view: LinearLayout? = null
    private val scope = CoroutineScope(SupervisorJob()+Dispatchers.Main); private lateinit var reader: SystemReader
    override fun onBind(intent: Intent?): IBinder? = null
    override fun onCreate() {
        super.onCreate(); reader = SystemReader(this); wm = getSystemService(Context.WINDOW_SERVICE) as WindowManager
        val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        nm.createNotificationChannel(NotificationChannel("hud","ReaperX",NotificationManager.IMPORTANCE_LOW))
        startForeground(1, Notification.Builder(this,"hud").setContentTitle("ReaperX HUD").setSmallIcon(R.drawable.ic_reaper).build())
        if (Settings.canDrawOverlays(this)) {
            view = LinearLayout(this).apply { setBackgroundColor(Color.parseColor("#CC0A0A0C")); setPadding(20,10,20,10) }
            val p = WindowManager.LayoutParams(-2,-2,WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL, PixelFormat.TRANSLUCENT)
            p.gravity = Gravity.TOP or Gravity.START; p.x = 24; p.y = 120
            wm.addView(view, p)
        }
        scope.launch { while (true) { view?.let { v ->
            val s = reader.snapshot(); v.removeAllViews()
            v.addView(TextView(this@HudService).apply { text = "RAM \${s.ramFreeMb}MB  CPU \${s.cpuUsagePct.toInt()}%  \${s.batteryTempC}°C"; setTextColor(Color.WHITE); textSize = 12f })
        }; delay(AppConfig.HUD_UPDATE_MS) } }
    }
    override fun onDestroy() { scope.cancel(); view?.let{wm.removeView(it)}; super.onDestroy() }
}
