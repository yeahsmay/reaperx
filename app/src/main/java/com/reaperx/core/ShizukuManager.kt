package com.reaperx.core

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
