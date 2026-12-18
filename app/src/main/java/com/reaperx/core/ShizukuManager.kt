package com.reaperx.core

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
