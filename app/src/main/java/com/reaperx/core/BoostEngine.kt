package com.reaperx.core

import android.app.ActivityManager
import android.content.Context
import android.content.pm.PackageManager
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

    suspend fun execute(aggressive: Boolean = false): BoostReport = withContext(Dispatchers.IO) {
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
                if (aggressive) {
                    killBackgroundPackages(cmds)
                }
            } else {
                val am = context.getSystemService(Context.ACTIVITY_SERVICE) as? ActivityManager
                runCatching { am?.killBackgroundProcesses(context.packageName) }
                cmds += "killBackgroundProcesses(self)"
            }
            last = System.currentTimeMillis()
            val freed = (reader.snapshot().ramFreeMb - before.ramFreeMb).coerceAtLeast(0)
            BoostReport(true, freed, cmds, System.currentTimeMillis() - st)
        }.getOrElse {
            BoostReport(false, 0, emptyList(), 0)
        }
    }

    private fun killBackgroundPackages(cmds: MutableList<String>) {
        runCatching {
            val pm = context.packageManager
            val pkgs = pm.getInstalledApplications(PackageManager.GET_META_DATA)
            val self = context.packageName
            val killed = mutableListOf<String>()
            for (app in pkgs) {
                val p = app.packageName
                if (p == self) continue
                if (p.startsWith("android") || p.startsWith("com.android") || p.startsWith("com.google") || p.startsWith("com.sec")) continue
                if (p in AppConfig.MONITORED_GAME_PACKAGES) continue
                val out = shizuku.runShell("am force-stop " + p)
                if (out.first == 0) killed += p
                if (killed.size >= 12) break
            }
            if (killed.isNotEmpty()) cmds += "force-stop " + killed.size + " paket"
        }
    }
}
