package com.reaperx.core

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
