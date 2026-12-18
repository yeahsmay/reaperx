# fix8.py
import os

content = r'''package com.reaperx.core

import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.BatteryManager
import com.reaperx.config.AppConfig
import java.io.File
import java.net.InetAddress

data class SystemStats(
    val ramTotalMb: Long,
    val ramUsedMb: Long,
    val ramFreeMb: Long,
    val cpuUsagePct: Float,
    val batteryPct: Int,
    val batteryTempC: Float,
    val timestampMs: Long,
    val cpuFreqGhz: Float,
    val refreshRateHz: Int,
    val netDelayMs: Int
)

class SystemReader(private val context: Context) {
    private var lastTotal = 0L
    private var lastIdle = 0L
    private var primed = false
    private val cores = Runtime.getRuntime().availableProcessors().coerceAtLeast(1)
    private var lastNetCheck = 0L
    private var cachedDelay = 18

    fun snapshot(): SystemStats {
        return runCatching {
            val mem = readMemInfo()
            val cpu = readCpuPercent()
            val freq = readCpuFreqGhz()
            val hz = readRefreshRate()
            val net = readNetDelayCached()
            val bm = context.getSystemService(Context.BATTERY_SERVICE) as? BatteryManager
            val pct = bm?.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)?.coerceIn(0, 100) ?: 0
            val intent = context.registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
            val temp = (intent?.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0) ?: 0) / 10f
            SystemStats(
                mem.first, mem.second, mem.third, cpu, pct, temp, System.currentTimeMillis(),
                freq, hz, net
            )
        }.getOrElse {
            SystemStats(0, 0, 0, 0f, 0, 0f, System.currentTimeMillis(), 0f, 60, 0)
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
            ((load1 / cores.toFloat()) * 100f).coerceIn(0f, 100f)
        }.getOrDefault(0f)
    }

    private fun readCpuFreqGhz(): Float {
        val paths = listOf(
            "/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq",
            "/sys/devices/system/cpu/cpu4/cpufreq/scaling_cur_freq",
            "/sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_cur_freq"
        )
        for (p in paths) {
            runCatching {
                val f = File(p)
                if (f.exists() && f.canRead()) {
                    val khz = f.readText().trim().toLongOrNull() ?: 0L
                    if (khz > 0L) return khz / 1000000f
                }
            }
        }
        return 0f
    }

    private fun readRefreshRate(): Int {
        return runCatching {
            @Suppress("DEPRECATION")
            val dm = context.resources.displayMetrics
            val wm = context.getSystemService(Context.WINDOW_SERVICE) as android.view.WindowManager
            @Suppress("DEPRECATION")
            val d = wm.defaultDisplay
            val hz = d.refreshRate
            if (hz > 1f) hz.toInt() else if (dm.density > 0) 60 else 60
        }.getOrDefault(60)
    }

    private fun readNetDelayCached(): Int {
        val now = System.currentTimeMillis()
        if (now - lastNetCheck < 5000L) return cachedDelay
        lastNetCheck = now
        runCatching {
            val t0 = System.currentTimeMillis()
            val reachable = InetAddress.getByName("8.8.8.8").isReachable(200)
            cachedDelay = if (reachable) (System.currentTimeMillis() - t0).toInt().coerceIn(1, 999) else 999
        }
        return cachedDelay
    }

    fun isUnderPressure(s: SystemStats): Boolean =
        s.ramFreeMb < AppConfig.LOW_RAM_THRESHOLD_MB || s.batteryTempC > AppConfig.HIGH_BATTERY_TEMP_C
}
'''

path = "app/src/main/java/com/reaperx/core/SystemReader.kt"
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path, "w", encoding="utf-8") as f:
    f.write(content)
print("OK SystemReader v5") 