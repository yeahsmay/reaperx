package com.reaperx.core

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
