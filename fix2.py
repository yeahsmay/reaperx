# fix2.py
import os

FILES = {
"app/src/main/java/com/reaperx/core/GameModeController.kt": r"""package com.reaperx.core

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
        return ops.checkOpNoThrow(
            AppOpsManager.OPSTR_GET_USAGE_STATS,
            Process.myUid(),
            context.packageName
        ) == AppOpsManager.MODE_ALLOWED
    }

    fun tick(): Mode {
        val usm = context.getSystemService(Context.USAGE_STATS_SERVICE) as UsageStatsManager
        val end = System.currentTimeMillis()
        val pkg = usm.queryUsageStats(
            UsageStatsManager.INTERVAL_DAILY,
            end - 10000,
            end
        )?.maxByOrNull { it.lastTimeUsed }?.packageName
        val want = if (pkg in AppConfig.MONITORED_GAME_PACKAGES) Mode.GAME else Mode.NORMAL
        if (want != current) {
            current = want
            if (shizuku.isAvailable() && shizuku.permissionGranted) {
                val gov = if (want == Mode.GAME) AppConfig.GAME_MODE_GOVERNOR else AppConfig.NORMAL_GOVERNOR
                val cmd = "for p in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do echo " +
                    gov + " > \$p 2>/dev/null; done"
                shizuku.runShell(cmd)
            }
        }
        return current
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

    fun init() {
        Shizuku.addRequestPermissionResultListener { _, grantResult ->
            permissionGranted = grantResult == PackageManager.PERMISSION_GRANTED
        }
        if (!Shizuku.pingBinder()) return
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
            val p = ProcessBuilder("sh", "-c", cmd).redirectErrorStream(true).start()
            val out = p.inputStream.bufferedReader().use { it.readText() }
            p.waitFor() to out
        } catch (t: Throwable) {
            -1 to (t.message ?: "err")
        }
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
"""
}

for path, content in FILES.items():
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
print("OK 3 file core diperbaiki")