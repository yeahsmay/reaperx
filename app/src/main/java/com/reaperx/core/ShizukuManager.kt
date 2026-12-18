package com.reaperx.core
import android.content.pm.PackageManager
import rikka.shizuku.Shizuku
import java.io.BufferedReader
import java.io.InputStreamReader
class ShizukuManager {
    @Volatile var permissionGranted = false; private set
    fun init() {
        Shizuku.addRequestPermissionResultListener { _, r -> permissionGranted = r == PackageManager.PERMISSION_GRANTED }
        if (Shizuku.isRemote() || !Shizuku.pingBinder()) return
        if (Shizuku.checkSelfPermission() == PackageManager.PERMISSION_GRANTED) permissionGranted = true
        else Shizuku.requestPermission(0)
    }
    fun isAvailable() = Shizuku.pingBinder() && Shizuku.getVersion() >= 6
    fun runShell(cmd: String): Pair<Int,String> {
        if (!isAvailable()) return -1 to "no_shizuku"
        return try {
            val p = Shizuku.newProcess(arrayOf("sh","-c",cmd), null, null)
            p.waitFor() to BufferedReader(InputStreamReader(p.inputStream)).readText()
        } catch (t: Throwable) { -1 to (t.message ?: "err") }
    }
}
