package com.reaperx
import android.app.Application
import com.reaperx.core.ShizukuManager
class ReaperApp : Application() {
    lateinit var shizuku: ShizukuManager
    override fun onCreate() { super.onCreate(); shizuku = ShizukuManager(); shizuku.init() }
}
