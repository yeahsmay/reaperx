package com.reaperx.config

object AppConfig {
    const val POLL_INTERVAL_MS = 1000L
    const val HUD_UPDATE_MS = 500L
    const val BOOST_COOLDOWN_MS = 8000L
    const val LOW_RAM_THRESHOLD_MB = 512L
    const val HIGH_BATTERY_TEMP_C = 42.0f
    const val USE_SHIZUKU = true
    val MONITORED_GAME_PACKAGES = listOf(
        "com.mobilelegends.mi",
        "com.tencent.ig",
        "com.pubg.imobile",
        "com.garena.game.codm",
        "com.mojang.minecraftpe",
        "com.roblox.client",
        "com.dts.freefiremax",
        "com.dts.freefireth"
    )
    val BOOST_COMMANDS = listOf(
        "sync",
        "echo 3 > /proc/sys/vm/drop_caches",
        "am kill-all"
    )
    const val GAME_MODE_GOVERNOR = "performance"
    const val NORMAL_GOVERNOR = "schedutil"
}
