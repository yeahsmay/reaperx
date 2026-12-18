package com.reaperx

import android.app.Application
import com.reaperx.core.ShizukuManager

class ReaperApp : Application() {
    lateinit var shizuku: ShizukuManager
        private set

    override fun onCreate() {
        super.onCreate()
        shizuku = ShizukuManager()
        runCatching { shizuku.init() }
    }
}
