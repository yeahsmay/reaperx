package com.reaperx.data

import android.content.Context

class Prefs(context: Context) {
    private val sp = context.getSharedPreferences("reaperx", Context.MODE_PRIVATE)
    var autoBoost: Boolean
        get() = sp.getBoolean("ab", true)
        set(v) = sp.edit().putBoolean("ab", v).apply()
    var hudEnabled: Boolean
        get() = sp.getBoolean("he", false)
        set(v) = sp.edit().putBoolean("he", v).apply()
    var gameModeAuto: Boolean
        get() = sp.getBoolean("gm", true)
        set(v) = sp.edit().putBoolean("gm", v).apply()
}
