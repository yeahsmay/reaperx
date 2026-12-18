package com.reaperx.core
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.BatteryManager
import com.reaperx.config.AppConfig
import java.io.File
data class SystemStats(val ramTotalMb: Long, val ramUsedMb: Long, val ramFreeMb: Long, val cpuUsagePct: Float, val batteryPct: Int, val batteryTempC: Float, val timestampMs: Long)
class SystemReader(private val context: Context) {
    private var lastTotal = 0L; private var lastIdle = 0L
    fun snapshot(): SystemStats {
        val mem = readMemInfo(); val cpu = readCpuUsage()
        val bm = context.getSystemService(Context.BATTERY_SERVICE) as BatteryManager
        val pct = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY).coerceIn(0,100)
        val temp = context.registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))?.getIntExtra(BatteryManager.EXTRA_TEMPERATURE,0) ?: 0
        return SystemStats(mem.first, mem.second, mem.third, cpu, pct, temp/10f, System.currentTimeMillis())
    }
    private fun readMemInfo(): Triple<Long,Long,Long> {
        val f = File("/proc/meminfo"); if (!f.exists()) return Triple(0,0,0)
        var t = 0L; var a = 0L
        f.forEachLine { if (it.startsWith("MemTotal:")) t = it.filter{c->c.isDigit()}.toLongOrNull() ?: 0L; if (it.startsWith("MemAvailable:")) a = it.filter{c->c.isDigit()}.toLongOrNull() ?: 0L }
        val tm = t/1024; val fm = a/1024
        return Triple(tm, (tm-fm).coerceAtLeast(0), fm)
    }
    private fun readCpuUsage(): Float {
        val f = File("/proc/stat"); if (!f.exists()) return 0f
        val first = f.readLines().firstOrNull { it.startsWith("cpu ") } ?: return 0f
        val p = first.split(Regex("\\s+")).drop(1).mapNotNull{it.toLongOrNull()}
        if (p.size < 4) return 0f
        val idle = p[3] + (if (p.size > 4) p[4] else 0L); val tot = p.sum()
        val dt = tot - lastTotal; val di = idle - lastIdle; lastTotal = tot; lastIdle = idle
        if (dt <= 0) return 0f
        return ((dt-di).toFloat()/dt.toFloat()*100f).coerceIn(0f,100f)
    }
    fun isUnderPressure(s: SystemStats) = s.ramFreeMb < AppConfig.LOW_RAM_THRESHOLD_MB || s.batteryTempC > AppConfig.HIGH_BATTERY_TEMP_C
}
