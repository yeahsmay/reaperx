# simplify.py
import os, shutil

# hapus folder yang konflik
for p in ["app/src/main/java/com/reaperx/ui/theme", "app/src/main/java/com/reaperx/ui/screens"]:
    if os.path.isdir(p):
        shutil.rmtree(p)

FILES = {
"settings.gradle.kts": """pluginManagement {
    repositories { google(); mavenCentral(); gradlePluginPortal() }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories { google(); mavenCentral() }
}
rootProject.name = "ReaperX"
include(":app")
""",
"build.gradle.kts": """plugins {
    id("com.android.application") version "8.5.2" apply false
    id("org.jetbrains.kotlin.android") version "2.0.10" apply false
}
""",
"gradle.properties": """org.gradle.jvmargs=-Xmx2g -Dfile.encoding=UTF-8
android.useAndroidX=true
kotlin.code.style=official
android.nonTransitiveRClass=true
""",
"app/build.gradle.kts": """plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}
android {
    namespace = "com.reaperx"
    compileSdk = 34
    defaultConfig {
        applicationId = "com.reaperx"
        minSdk = 26
        targetSdk = 34
        versionCode = 1
        versionName = "1.0.0"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}
dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("dev.rikka.shizuku:api:13.1.5")
    implementation("dev.rikka.shizuku:provider:13.1.5")
}
""",
"app/src/main/AndroidManifest.xml": """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:tools="http://schemas.android.com/tools">
    <uses-permission android:name="android.permission.PACKAGE_USAGE_STATS" tools:ignore="ProtectedPermissions"/>
    <uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW"/>
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE"/>
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_SPECIAL_USE"/>
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS"/>
    <application
        android:name=".ReaperApp"
        android:label="@string/app_name"
        android:icon="@drawable/ic_reaper"
        android:theme="@android:style/Theme.Material.NoActionBar">
        <activity android:name=".ui.MainActivity" android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN"/>
                <category android:name="android.intent.category.LAUNCHER"/>
            </intent-filter>
        </activity>
        <service android:name=".service.HudService" android:exported="false"
            android:foregroundServiceType="specialUse">
            <property android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"
                android:value="performance_hud_overlay"/>
        </service>
        <provider android:name="rikka.shizuku.ShizukuProvider"
            android:authorities="${applicationId}.shizuku"
            android:enabled="true" android:exported="true"/>
    </application>
</manifest>
""",
"app/src/main/java/com/reaperx/ui/MainActivity.kt": """package com.reaperx.ui

import android.app.Activity
import android.graphics.Color
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import com.reaperx.ReaperApp
import com.reaperx.core.BoostEngine
import com.reaperx.core.GameModeController
import com.reaperx.core.SystemReader
import com.reaperx.data.Prefs
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

class MainActivity : Activity() {
    private lateinit var reader: SystemReader
    private lateinit var boost: BoostEngine
    private lateinit var gm: GameModeController
    private lateinit var prefs: Prefs
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private var pollJob: Job? = null

    private lateinit var tvStats: TextView
    private lateinit var tvBoost: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val app = application as ReaperApp
        reader = SystemReader(this)
        boost = BoostEngine(this, app.shizuku, reader)
        gm = GameModeController(this, app.shizuku)
        prefs = Prefs(this)

        val root = LinearLayout(this)
        root.orientation = LinearLayout.VERTICAL
        root.setBackgroundColor(Color.parseColor("#0A0A0C"))
        root.setPadding(40, 60, 40, 40)

        val title = TextView(this)
        title.text = "REAPERX"
        title.setTextColor(Color.parseColor("#FF3B30"))
        title.textSize = 26f
        title.gravity = Gravity.CENTER
        root.addView(title)

        tvStats = TextView(this)
        tvStats.setTextColor(Color.WHITE)
        tvStats.textSize = 16f
        tvStats.setPadding(0, 30, 0, 30)
        root.addView(tvStats)

        val btnBoost = Button(this)
        btnBoost.text = "JALANKAN BOOST"
        btnBoost.setOnClickListener {
            scope.launch {
                val r = boost.execute()
                tvBoost.text = "Freed: " + r.freedMb + " MB (" + r.durationMs + " ms)"
            }
        }
        root.addView(btnBoost)

        val btnHud = Button(this)
        btnHud.text = "TOGGLE OVERLAY HUD"
        btnHud.setOnClickListener {
            prefs.hudEnabled = !prefs.hudEnabled
            tvBoost.text = "HUD: " + prefs.hudEnabled
        }
        root.addView(btnHud)

        val btnGame = Button(this)
        btnGame.text = "TOGGLE AUTO GAME MODE"
        btnGame.setOnClickListener {
            prefs.gameModeAuto = !prefs.gameModeAuto
            tvBoost.text = "Auto Game: " + prefs.gameModeAuto
        }
        root.addView(btnGame)

        tvBoost = TextView(this)
        tvBoost.setTextColor(Color.parseColor("#9AA0A6"))
        tvBoost.textSize = 14f
        tvBoost.setPadding(0, 30, 0, 0)
        root.addView(tvBoost)

        val scroll = ScrollView(this)
        scroll.addView(root)
        setContentView(scroll)

        pollJob = scope.launch {
            while (true) {
                val s = reader.snapshot()
                tvStats.text = "RAM " + s.ramFreeMb + " / " + s.ramTotalMb + " MB\\nCPU " +
                    s.cpuUsagePct.toInt() + "%\\nBATERAI " + s.batteryPct + "% " + s.batteryTempC + " C"
                if (prefs.autoBoost && reader.isUnderPressure(s)) boost.execute()
                if (prefs.gameModeAuto && gm.hasUsageAccess()) gm.tick()
                delay(1000L)
            }
        }
    }

    override fun onDestroy() {
        pollJob?.cancel()
        scope.cancel()
        super.onDestroy()
    }
}
"""
}

for path, content in FILES.items():
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
print("OK simplify selesai")