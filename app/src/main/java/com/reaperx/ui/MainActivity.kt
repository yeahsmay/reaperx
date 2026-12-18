package com.reaperx.ui

import android.app.Activity
import android.graphics.Color
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import com.reaperx.ReaperApp
import com.reaperx.core.BoostEngine
import com.reaperx.core.GameModeController
import com.reaperx.core.SystemReader
import com.reaperx.data.Prefs
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

class MainActivity : Activity() {
    private lateinit var reader: SystemReader
    private lateinit var boost: BoostEngine
    private lateinit var gm: GameModeController
    private lateinit var prefs: Prefs
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private var pollJob: Job? = null

    private lateinit var tvStats: TextView
    private lateinit var tvBoost: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val app = application as ReaperApp
        reader = SystemReader(this)
        boost = BoostEngine(this, app.shizuku, reader)
        gm = GameModeController(this, app.shizuku)
        prefs = Prefs(this)

        val root = LinearLayout(this)
        root.orientation = LinearLayout.VERTICAL
        root.setBackgroundColor(Color.parseColor("#0A0A0C"))
        root.setPadding(40, 60, 40, 40)

        val title = TextView(this)
        title.text = "REAPERX"
        title.setTextColor(Color.parseColor("#FF3B30"))
        title.textSize = 26f
        title.gravity = Gravity.CENTER
        root.addView(title)

        tvStats = TextView(this)
        tvStats.setTextColor(Color.WHITE)
        tvStats.textSize = 16f
        tvStats.setPadding(0, 30, 0, 30)
        root.addView(tvStats)

        val btnBoost = Button(this)
        btnBoost.text = "JALANKAN BOOST"
        btnBoost.setOnClickListener {
            scope.launch {
                val r = boost.execute()
                tvBoost.text = "Freed: " + r.freedMb + " MB (" + r.durationMs + " ms)"
            }
        }
        root.addView(btnBoost)

        val btnHud = Button(this)
        btnHud.text = "TOGGLE OVERLAY HUD"
        btnHud.setOnClickListener {
            prefs.hudEnabled = !prefs.hudEnabled
            tvBoost.text = "HUD: " + prefs.hudEnabled
        }
        root.addView(btnHud)

        val btnGame = Button(this)
        btnGame.text = "TOGGLE AUTO GAME MODE"
        btnGame.setOnClickListener {
            prefs.gameModeAuto = !prefs.gameModeAuto
            tvBoost.text = "Auto Game: " + prefs.gameModeAuto
        }
        root.addView(btnGame)

        tvBoost = TextView(this)
        tvBoost.setTextColor(Color.parseColor("#9AA0A6"))
        tvBoost.textSize = 14f
        tvBoost.setPadding(0, 30, 0, 0)
        root.addView(tvBoost)

        val scroll = ScrollView(this)
        scroll.addView(root)
        setContentView(scroll)

        pollJob = scope.launch {
            while (true) {
                val s = reader.snapshot()
                tvStats.text = "RAM " + s.ramFreeMb + " / " + s.ramTotalMb + " MB\nCPU " +
                    s.cpuUsagePct.toInt() + "%\nBATERAI " + s.batteryPct + "% " + s.batteryTempC + " C"
                if (prefs.autoBoost && reader.isUnderPressure(s)) boost.execute()
                if (prefs.gameModeAuto && gm.hasUsageAccess()) gm.tick()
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
