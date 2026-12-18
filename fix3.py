# fix3.py
import os

FILES = {
"app/src/main/java/com/reaperx/ReaperApp.kt": r"""package com.reaperx

import android.app.Application
import com.reaperx.core.ShizukuManager

class ReaperApp : Application() {
    lateinit var shizuku: ShizukuManager
        private set

    override fun onCreate() {
        super.onCreate()
        shizuku = ShizukuManager()
        runCatching { shizuku.init() }
    }
}
""",
"app/src/main/java/com/reaperx/core/ShizukuManager.kt": r"""package com.reaperx.core

import android.content.pm.PackageManager
import rikka.shizuku.Shizuku

class ShizukuManager {
    @Volatile
    var permissionGranted: Boolean = false
        private set

    private var listenerAttached = false

    fun init() {
        if (!listenerAttached) {
            listenerAttached = true
            Shizuku.addRequestPermissionResultListener { _, grantResult ->
                permissionGranted = grantResult == PackageManager.PERMISSION_GRANTED
            }
        }
        if (!Shizuku.pingBinder()) return
        val granted = runCatching { Shizuku.checkSelfPermission() }.getOrDefault(-1)
        if (granted == PackageManager.PERMISSION_GRANTED) {
            permissionGranted = true
        } else {
            runCatching { Shizuku.requestPermission(0) }
        }
    }

    fun isAvailable(): Boolean = runCatching {
        Shizuku.pingBinder() && Shizuku.getVersion() >= 6
    }.getOrDefault(false)

    fun runShell(cmd: String): Pair<Int, String> {
        if (!isAvailable()) return -1 to "no_shizuku"
        return runCatching {
            val p = ProcessBuilder("sh", "-c", cmd).redirectErrorStream(true).start()
            val out = p.inputStream.bufferedReader().use { it.readText() }
            p.waitFor() to out
        }.getOrElse { -1 to (it.message ?: "err") }
    }
}
""",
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

    fun snapshot(): SystemStats {
        return runCatching {
            val mem = readMemInfo()
            val cpu = readCpuUsage()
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

    private fun readCpuUsage(): Float {
        val f = File("/proc/stat")
        if (!f.exists() || !f.canRead()) return 0f
        val lines = runCatching { f.readLines() }.getOrDefault(emptyList())
        val first = lines.firstOrNull { it.startsWith("cpu ") } ?: return 0f
        val p = first.trim().split(Regex("[ \t]+")).drop(1).mapNotNull { it.toLongOrNull() }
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
"app/src/main/java/com/reaperx/ui/MainActivity.kt": r"""package com.reaperx.ui

import android.Manifest
import android.app.Activity
import android.content.pm.PackageManager
import android.graphics.Color
import android.os.Build
import android.os.Bundle
import android.view.Gravity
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
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private var pollJob: Job? = null

    private lateinit var reader: SystemReader
    private lateinit var boost: BoostEngine
    private lateinit var gm: GameModeController
    private lateinit var prefs: Prefs

    private lateinit var tvStats: TextView
    private lateinit var tvInfo: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        runCatching {
            if (Build.VERSION.SDK_INT >= 33 &&
                checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 100)
            }
        }

        val app = application as? ReaperApp
        reader = SystemReader(this)
        prefs = Prefs(this)
        boost = BoostEngine(this, app?.shizuku ?: com.reaperx.core.ShizukuManager(), reader)
        gm = GameModeController(this, app?.shizuku ?: com.reaperx.core.ShizukuManager())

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

        tvStats = TextView(this)
        tvStats.setTextColor(Color.WHITE)
        tvStats.textSize = 16f
        tvStats.setPadding(0, 40, 0, 40)
        tvStats.text = "Membaca sensor..."
        root.addView(tvStats)

        fun addBtn(label: String, action: () -> Unit) {
            val b = Button(this)
            b.text = label
            b.setOnClickListener { runCatching { action() } }
            root.addView(b)
        }

        addBtn("JALANKAN BOOST") {
            scope.launch {
                val r = boost.execute()
                tvInfo.text = "Freed: " + r.freedMb + " MB (" + r.durationMs + " ms)"
            }
        }

        addBtn("TOGGLE OVERLAY HUD") {
            prefs.hudEnabled = !prefs.hudEnabled
            tvInfo.text = "HUD: " + prefs.hudEnabled
        }

        addBtn("TOGGLE AUTO GAME MODE") {
            prefs.gameModeAuto = !prefs.gameModeAuto
            tvInfo.text = "Auto Game: " + prefs.gameModeAuto
        }

        tvInfo = TextView(this)
        tvInfo.setTextColor(Color.parseColor("#9AA0A6"))
        tvInfo.textSize = 14f
        tvInfo.setPadding(0, 30, 0, 0)
        root.addView(tvInfo)

        val scroll = ScrollView(this)
        scroll.addView(root)
        setContentView(scroll)

        pollJob = scope.launch {
            while (true) {
                runCatching {
                    val s = reader.snapshot()
                    tvStats.text = "RAM " + s.ramFreeMb + " / " + s.ramTotalMb + " MB\nCPU " +
                        s.cpuUsagePct.toInt() + "%\nBATERAI " + s.batteryPct + "% " + s.batteryTempC + " C"
                    if (prefs.autoBoost && reader.isUnderPressure(s)) {
                        boost.execute()
                    }
                    if (prefs.gameModeAuto && gm.hasUsageAccess()) {
                        gm.tick()
                    }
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
"app/src/main/java/com/reaperx/core/BoostEngine.kt": r"""package com.reaperx.core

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
        runCatching {
            if (System.currentTimeMillis() - last < AppConfig.BOOST_COOLDOWN_MS) {
                return@withContext BoostReport(false, 0, emptyList(), 0)
            }
            val before = reader.snapshot()
            val st = System.currentTimeMillis()
            val cmds = mutableListOf<String>()
            if (AppConfig.USE_SHIZUKU && shizuku.isAvailable() && shizuku.permissionGranted) {
                AppConfig.BOOST_COMMANDS.forEach { c ->
                    runCatching { shizuku.runShell(c) }
                    cmds += c
                }
            } else {
                val am = context.getSystemService(Context.ACTIVITY_SERVICE) as? ActivityManager
                runCatching { am?.killBackgroundProcesses(context.packageName) }
                cmds += "killBackgroundProcesses"
            }
            last = System.currentTimeMillis()
            val freed = (reader.snapshot().ramFreeMb - before.ramFreeMb).coerceAtLeast(0)
            BoostReport(true, freed, cmds, System.currentTimeMillis() - st)
        }.getOrElse {
            BoostReport(false, 0, emptyList(), 0)
        }
    }
}
"""
}

for path, content in FILES.items():
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
print("OK 5 file anti-crash ditulis")