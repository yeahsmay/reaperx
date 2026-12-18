# fix7.py — versi utuh, aman dijalankan langsung
import os, shutil

for p in ["app/src/main/java/com/reaperx/ui/screens", "app/src/main/java/com/reaperx/ui/theme"]:
    if os.path.isdir(p):
        shutil.rmtree(p)

FILES = {}

FILES["app/build.gradle.kts"] = r'''plugins {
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
        versionCode = 5
        versionName = "5.0.0"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}
dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("dev.rikka.shizuku:api:13.1.5")
    implementation("dev.rikka.shizuku:provider:13.1.5")
}
'''

FILES["app/src/main/java/com/reaperx/ui/widgets/GaugeView.kt"] = r'''package com.reaperx.ui.widgets

import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.RectF
import android.view.View

class GaugeView(context: Context) : View(context) {
    var value: Int = 0
        set(v) { field = v.coerceIn(0, 100); invalidate() }
    var label: String = "CPU"
    var sub: String = ""
    var accent: Int = Color.parseColor("#FF3B30")

    private val track = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        color = Color.parseColor("#1F232B")
        strokeCap = Paint.Cap.ROUND
    }
    private val arc = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeCap = Paint.Cap.ROUND
    }
    private val txt = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.WHITE
        textAlign = Paint.Align.CENTER
        isFakeBoldText = true
    }
    private val lbl = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.parseColor("#9AA0A6")
        textAlign = Paint.Align.CENTER
    }
    private val subPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.parseColor("#FF3B30")
        textAlign = Paint.Align.CENTER
    }

    override fun onDraw(canvas: Canvas) {
        val w = width.toFloat()
        val h = height.toFloat()
        if (w <= 0f || h <= 0f) return
        val r = minOf(w, h) * 0.36f
        val cx = w / 2f
        val cy = h * 0.62f
        val rect = RectF(cx - r, cy - r, cx + r, cy + r)
        track.strokeWidth = r * 0.16f
        arc.strokeWidth = r * 0.16f
        arc.color = accent
        canvas.drawArc(rect, 150f, 240f, false, track)
        canvas.drawArc(rect, 150f, 240f * (value / 100f), false, arc)
        txt.textSize = r * 0.55f
        canvas.drawText("$value%", cx, cy + r * 0.18f, txt)
        lbl.textSize = r * 0.24f
        canvas.drawText(label, cx, cy + r * 0.85f, lbl)
        if (sub.isNotEmpty()) {
            subPaint.textSize = r * 0.24f
            canvas.drawText(sub, cx, cy + r * 1.35f, subPaint)
        }
    }
}
'''

FILES["app/src/main/java/com/reaperx/ui/widgets/CardView.kt"] = r'''package com.reaperx.ui.widgets

import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.widget.LinearLayout

class CardView(context: Context) : LinearLayout(context) {
    private val bg = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.parseColor("#12151B")
        style = Paint.Style.FILL
    }
    private val border = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.parseColor("#2A2F3A")
        style = Paint.Style.STROKE
        strokeWidth = 3f
    }
    private val path = Path()

    init {
        orientation = VERTICAL
        setPadding(36, 36, 36, 36)
        setWillNotDraw(false)
    }

    override fun onSizeChanged(w: Int, h: Int, oldw: Int, oldh: Int) {
        super.onSizeChanged(w, h, oldw, oldh)
        val cut = 28f
        path.reset()
        path.moveTo(0f, 0f)
        path.lineTo(w - cut, 0f)
        path.lineTo(w.toFloat(), cut)
        path.lineTo(w.toFloat(), h.toFloat())
        path.lineTo(cut, h.toFloat())
        path.lineTo(0f, h - cut)
        path.close()
    }

    override fun onDraw(canvas: Canvas) {
        canvas.drawPath(path, bg)
        canvas.drawPath(path, border)
        super.onDraw(canvas)
    }
}
'''

FILES["app/src/main/java/com/reaperx/ui/MainActivity.kt"] = r'''package com.reaperx.ui

import android.Manifest
import android.app.Activity
import android.app.NotificationManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.graphics.Typeface
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.text.Editable
import android.text.InputType
import android.text.TextWatcher
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import com.reaperx.ReaperApp
import com.reaperx.config.AppConfig
import com.reaperx.core.BoostEngine
import com.reaperx.core.GameModeController
import com.reaperx.core.ShizukuManager
import com.reaperx.core.SystemReader
import com.reaperx.core.SystemStats
import com.reaperx.data.Prefs
import com.reaperx.service.HudService
import com.reaperx.ui.widgets.CardView
import com.reaperx.ui.widgets.GaugeView
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

class MainActivity : Activity() {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private var pollJob: Job? = null
    private lateinit var reader: SystemReader
    private lateinit var boost: BoostEngine
    private lateinit var gm: GameModeController
    private lateinit var prefs: Prefs
    private lateinit var shizuku: ShizukuManager

    private lateinit var headerTitle: TextView
    private lateinit var content: FrameLayout
    private var dpiSelected = 360
    private var statUpdater: ((SystemStats) -> Unit)? = null
    private var listReloader: ((String) -> Unit)? = null

    private val bg = Color.parseColor("#08090C")
    private val panel = Color.parseColor("#10131A")
    private val accent = Color.parseColor("#FF3B30")
    private val green = Color.parseColor("#00E676")
    private val muted = Color.parseColor("#8C93A0")
    private val text = Color.parseColor("#F2F4F8")

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        runCatching {
            if (Build.VERSION.SDK_INT >= 33 &&
                checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 100)
            }
        }
        val app = application as? ReaperApp
        shizuku = app?.shizuku ?: ShizukuManager()
        reader = SystemReader(this)
        prefs = Prefs(this)
        boost = BoostEngine(this, shizuku, reader)
        gm = GameModeController(this, shizuku)
        buildShell()
        showTab(1)
        startPolling()
    }

    private fun dp(v: Int): Int = (v * resources.displayMetrics.density).toInt()

    private fun label(t: String, size: Float, color: Int): TextView {
        return TextView(this).apply {
            text = t
            textSize = size
            setTextColor(color)
        }
    }

    private fun pill(t: String, bgColor: Int, fgColor: Int): TextView {
        return TextView(this).apply {
            text = t
            textSize = 11f
            setTextColor(fgColor)
            setPadding(dp(12), dp(6), dp(12), dp(6))
            val d = android.graphics.drawable.GradientDrawable()
            d.setColor(bgColor)
            d.cornerRadius = dp(10).toFloat()
            background = d
        }
    }

    private fun iconBox(sym: String, color: Int = accent): TextView {
        return TextView(this).apply {
            text = sym
            textSize = 18f
            gravity = Gravity.CENTER
            setTextColor(color)
            val d = android.graphics.drawable.GradientDrawable()
            d.setColor(Color.parseColor("#1A1D24"))
            d.cornerRadius = dp(12).toFloat()
            background = d
            layoutParams = LinearLayout.LayoutParams(dp(48), dp(48))
        }
    }

    private fun actionBtn(t: String, bgColor: Int, fgColor: Int): Button {
        return Button(this).apply {
            text = t
            textSize = 12f
            setTextColor(fgColor)
            isAllCaps = false
            val d = android.graphics.drawable.GradientDrawable()
            d.setColor(bgColor)
            d.cornerRadius = dp(10).toFloat()
            background = d
            setPadding(dp(16), dp(10), dp(16), dp(10))
        }
    }

    private fun statusTile(title: String, value: String, weight: Float): LinearLayout {
        val col = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(14), dp(14), dp(14), dp(14))
            background = android.graphics.drawable.GradientDrawable().apply {
                setColor(panel)
                cornerRadius = dp(10).toFloat()
            }
        }
        col.addView(label(title, 9f, muted))
        col.addView(label("● $value", 11f, green).apply { setPadding(0, dp(8), 0, 0) })
        col.layoutParams = LinearLayout.LayoutParams(0, -2, weight).apply { marginEnd = dp(8) }
        return col
    }

    private fun smallStat(title: String, value: String, color: Int, weight: Float): Pair<LinearLayout, TextView> {
        val col = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(dp(8), dp(12), dp(8), dp(12))
            background = android.graphics.drawable.GradientDrawable().apply {
                setColor(panel)
                cornerRadius = dp(10).toFloat()
            }
        }
        col.addView(label(title, 9f, muted))
        val v = label(value, 13f, color).apply { setPadding(0, dp(6), 0, 0) }
        col.addView(v)
        col.layoutParams = LinearLayout.LayoutParams(0, -2, weight).apply { marginEnd = dp(6) }
        return col to v
    }

    private fun switchRow(title: String, desc: String, checked: Boolean, onChange: (Boolean) -> Unit): LinearLayout {
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(14), 0, dp(14))
        }
        val col = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        col.addView(label(title, 13f, text))
        col.addView(label(desc, 10f, muted))
        row.addView(col, LinearLayout.LayoutParams(0, -2, 1f))
        val sw = android.widget.Switch(this).apply {
            isChecked = checked
            setOnCheckedChangeListener { _, v -> onChange(v) }
        }
        row.addView(sw)
        return row
    }

    private fun bridgeRow(title: String, desc: String, on: Boolean): LinearLayout {
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(14), dp(14), dp(14), dp(14))
            background = android.graphics.drawable.GradientDrawable().apply {
                setColor(panel)
                cornerRadius = dp(10).toFloat()
            }
        }
        val col = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        col.addView(label(title, 13f, text))
        col.addView(label(desc, 10f, muted))
        row.addView(col, LinearLayout.LayoutParams(0, -2, 1f))
        row.addView(pill(if (on) "AKTIF" else "OFF", Color.parseColor("#12331E"), green))
        return row
    }

    private fun dpiBtn(v: Int, n: String, onPick: () -> Unit): LinearLayout {
        val col = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(dp(8), dp(10), dp(8), dp(10))
            background = android.graphics.drawable.GradientDrawable().apply {
                setColor(if (v == dpiSelected) Color.parseColor("#2A1114") else panel)
                cornerRadius = dp(8).toFloat()
            }
            setOnClickListener { onPick() }
        }
        col.addView(label(v.toString(), 13f, text))
        col.addView(label(n, 9f, muted))
        return col
    }

    private fun buildShell() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(bg)
        }

        val header = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(20), dp(24), dp(20), dp(16))
        }
        header.addView(iconBox("⌂"))
        val titleCol = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(14), 0, 0, 0)
        }
        headerTitle = label("RUMAH", 19f, text).apply { setTypeface(Typeface.DEFAULT_BOLD) }
        titleCol.addView(headerTitle)
        titleCol.addView(label("● SYSTEM CONSOLE • BALANCE MODE", 9f, green))
        header.addView(titleCol, LinearLayout.LayoutParams(0, -2, 1f))

        header.addView(pill("⚡ 130", Color.parseColor("#1A1D24"), accent).apply {
            layoutParams = LinearLayout.LayoutParams(-2, -2).apply { marginEnd = dp(6) }
        })
        header.addView(pill("● RED", Color.parseColor("#1A1D24"), accent).apply {
            layoutParams = LinearLayout.LayoutParams(-2, -2).apply { marginEnd = dp(6) }
        })
        header.addView(pill("ID", Color.parseColor("#1A1D24"), Color.WHITE))
        root.addView(header)

        content = FrameLayout(this)
        root.addView(content, LinearLayout.LayoutParams(-1, 0, 1f))

        val nav = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setBackgroundColor(panel)
            setPadding(dp(12), dp(10), dp(12), dp(10))
        }
        fun navBtn(t: String, tab: Int): Button {
            return actionBtn(t, if (tab == 1) Color.parseColor("#8B1E24") else panel, text).apply {
                setOnClickListener { showTab(tab) }
            }
        }
        nav.addView(navBtn("Perpustakaan", 0), LinearLayout.LayoutParams(0, -2, 1f).apply { marginEnd = dp(8) })
        nav.addView(navBtn("Rumah", 1), LinearLayout.LayoutParams(0, -2, 1f).apply { marginEnd = dp(8) })
        nav.addView(navBtn("Konfigurasi", 2), LinearLayout.LayoutParams(0, -2, 1f))
        root.addView(nav)

        setContentView(root)
    }

    private fun showTab(tab: Int) {
        headerTitle.text = when (tab) {
            0 -> "PERPUSTAKAAN PERMAINAN"
            1 -> "RUMAH"
            else -> "KONFIGURASI"
        }
        content.removeAllViews()
        statUpdater = null
        listReloader = null
        val v = when (tab) {
            0 -> buildLibraryTab()
            1 -> buildHomeTab()
            else -> buildConfigTab()
        }
        content.addView(v, FrameLayout.LayoutParams(-1, -1))
    }

    private fun wrapScroll(box: LinearLayout): ScrollView {
        val s = ScrollView(this)
        s.addView(box)
        return s
    }

    private fun buildHomeTab(): View {
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), 0, dp(20), dp(28))
        }

        val c1 = CardView(this)
        val topRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        topRow.addView(iconBox("▲", accent))
        val nameCol = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(18), 0, 0, 0)
        }
        nameCol.addView(label("GAME REAPER", 19f, text).apply { setTypeface(Typeface.DEFAULT_BOLD) })
        nameCol.addView(label("HUD & Diagnostik Gaming Taktis", 11f, muted))
        topRow.addView(nameCol, LinearLayout.LayoutParams(0, -2, 1f))
        val onlineCol = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.END
        }
        onlineCol.addView(label("BY Cancer666", 9f, accent))
        onlineCol.addView(pill("● ON LINE", Color.parseColor("#12331E"), green))
        topRow.addView(onlineCol)
        c1.addView(topRow)

        val statusRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, dp(20), 0, 0)
        }
        statusRow.addView(statusTile("KONEKSI BRIDGE", if (shizuku.isAvailable()) "ON LINE" else "OFF", 1f))
        statusRow.addView(statusTile("OVERLAY HUD", if (prefs.hudEnabled) "SIAP" else "OFF", 1f))
        statusRow.addView(statusTile("PROTEKSI BATERAI", "AKTIF", 1f))
        c1.addView(statusRow)

        val btnRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, dp(20), 0, 0)
        }
        val b1 = actionBtn("JEMBATAN SIAP", panel, text).apply {
            setOnClickListener { showTab(2) }
        }
        btnRow.addView(b1, LinearLayout.LayoutParams(0, -2, 1f).apply { marginEnd = dp(10) })
        val b2 = actionBtn("PERPUSTAKAAN PERMAINAN ↗", accent, Color.WHITE).apply {
            setOnClickListener { showTab(0) }
        }
        btnRow.addView(b2, LinearLayout.LayoutParams(0, -2, 1f))
        c1.addView(btnRow)
        box.addView(c1)

        val c2 = CardView(this)
        val tRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        tRow.addView(iconBox("◎", accent))
        val tCol = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(18), 0, 0, 0)
        }
        tCol.addView(label("Telemetri Waktu Nyata", 16f, text).apply { setTypeface(Typeface.DEFAULT_BOLD) })
        tCol.addView(label("CPU Langsung, RAM, Diagnostik Termal & Tampilan", 10f, muted))
        tRow.addView(tCol, LinearLayout.LayoutParams(0, -2, 1f))
        tRow.addView(pill("● HIDUP", Color.parseColor("#12331E"), green))
        c2.addView(tRow)

        val gauges = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, dp(20), 0, 0)
        }
        val cpuG = GaugeView(this).apply { label = "PENGGUNAAN CPU"; accent = accent }
        val ramG = GaugeView(this).apply { label = "PENGGUNAAN RAM"; accent = Color.parseColor("#D81B60") }
        gauges.addView(cpuG, LinearLayout.LayoutParams(0, dp(260), 1f).apply { marginEnd = dp(10) })
        gauges.addView(ramG, LinearLayout.LayoutParams(0, dp(260), 1f))
        c2.addView(gauges)

        val statsRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, dp(16), 0, 0)
        }
        val s1 = smallStat("SUHU", "--", green, 1f)
        val s2 = smallStat("LAYAR", "60 Hz", accent, 1f)
        val s3 = smallStat("JARINGAN", "--", green, 1f)
        val s4 = smallStat("MEMORI", "--", accent, 1f)
        statsRow.addView(s1.first)
        statsRow.addView(s2.first)
        statsRow.addView(s3.first)
        statsRow.addView(s4.first)
        c2.addView(statsRow)
        box.addView(c2, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(18) })

        val c3 = CardView(this)
        c3.addView(label("PREFERENSI & KONTROL GAMING", 13f, text).apply { setTypeface(Typeface.DEFAULT_BOLD) })
        c3.addView(switchRow(
            "Jendela Melayang (Tampil di Atas Aplikasi)",
            "Izin overlay HUD aktif dan siap digunakan",
            prefs.hudEnabled
        ) { on ->
            if (on) {
                if (!Settings.canDrawOverlays(this)) {
                    startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
                } else {
                    val i = Intent(this, HudService::class.java)
                    if (Build.VERSION.SDK_INT >= 26) startForegroundService(i) else startService(i)
                    prefs.hudEnabled = true
                }
            } else {
                stopService(Intent(this, HudService::class.java))
                prefs.hudEnabled = false
            }
        })
        c3.addView(switchRow(
            "Mode Fokus Permainan (DND)",
            "Fokus tanpa gangguan saat bermain game",
            prefs.gameModeAuto
        ) { on ->
            prefs.gameModeAuto = on
            runCatching {
                val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
                if (Build.VERSION.SDK_INT >= 23) {
                    nm.setInterruptionFilter(
                        if (on) NotificationManager.INTERRUPTION_FILTER_PRIORITY
                        else NotificationManager.INTERRUPTION_FILTER_ALL
                    )
                }
            }
        })
        c3.addView(switchRow(
            "Optimasi Latar Belakang (Keep-Alive)",
            "Dioptimalkan untuk stabilitas game latar belakang",
            prefs.autoBoost
        ) { on -> prefs.autoBoost = on })
        box.addView(c3, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(18) })

        val c4 = CardView(this)
        c4.addView(label("KOMUNITAS & PEMBARUAN", 13f, text).apply { setTypeface(Typeface.DEFAULT_BOLD) })
        c4.addView(label("Saluran resmi untuk berita dan catatan tempel", 10f, muted).apply {
            setPadding(0, dp(4), 0, dp(16))
        })
        val wa = actionBtn("Saluran WhatsApp  ↗", panel, accent).apply {
            setOnClickListener { runCatching { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://whatsapp.com/channel/"))) } }
        }
        c4.addView(wa, LinearLayout.LayoutParams(-1, -2))
        val tt = actionBtn("Resmi TikTok  ↗", panel, accent).apply {
            setOnClickListener { runCatching { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://www.tiktok.com/@gamereaperofficial"))) } }
        }
        c4.addView(tt, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(8) })
        box.addView(c4, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(18) })

        statUpdater = { s ->
            cpuG.value = s.cpuUsagePct.toInt()
            cpuG.sub = String.format("%.2f GHz", s.cpuFreqGhz)
            ramG.value = if (s.ramTotalMb > 0) (s.ramUsedMb * 100 / s.ramTotalMb).toInt() else 0
            ramG.sub = String.format("%.1f / %d GB", s.ramUsedMb / 1024f, s.ramTotalMb / 1024)
            s1.second.text = String.format("%.1f°C", s.batteryTempC)
            s2.second.text = "${s.refreshRateHz} Hz"
            s3.second.text = "${s.netDelayMs} ms"
            s4.second.text = "${s.ramTotalMb / 1024} GB"
        }
        return wrapScroll(box)
    }

    private fun buildLibraryTab(): View {
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), 0, dp(20), dp(28))
        }
        val c1 = CardView(this)
        val head = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        head.addView(iconBox("🎮"))
        val col = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), 0, 0, 0)
        }
        col.addView(label("PERPUSTAKAAN PERMAINAN", 15f, text).apply { setTypeface(Typeface.DEFAULT_BOLD) })
        col.addView(label("Pilih game apa saja untuk dipantau HUD", 10f, muted))
        head.addView(col, LinearLayout.LayoutParams(0, -2, 1f))
        head.addView(actionBtn("+ Tambahkan Game +", accent, Color.WHITE))
        c1.addView(head)

        val search = EditText(this).apply {
            hint = "Cari game di pustaka..."
            setHintTextColor(muted)
            setTextColor(text)
            inputType = InputType.TYPE_CLASS_TEXT
            setPadding(dp(16), dp(14), dp(16), dp(14))
            background = android.graphics.drawable.GradientDrawable().apply {
                setColor(panel)
                cornerRadius = dp(10).toFloat()
            }
            addTextChangedListener(object : TextWatcher {
                override fun beforeTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) {}
                override fun onTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) {
                    listReloader?.invoke(s?.toString() ?: "")
                }
                override fun afterTextChanged(s: Editable?) {}
            })
        }
        c1.addView(search, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(16) })
        box.addView(c1)

        val listBox = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        box.addView(listBox, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(14) })

        val games = queryGames()
        val render = fun(filter: String) {
            listBox.removeAllViews()
            games.filter { it.second.contains(filter, true) || it.first.contains(filter, true) }
                .forEach { (pkg, name) ->
                    val c = CardView(this).apply { setPadding(dp(22), dp(18), dp(22), dp(18)) }
                    val row = LinearLayout(this).apply {
                        orientation = LinearLayout.HORIZONTAL
                        gravity = Gravity.CENTER_VERTICAL
                    }
                    row.addView(iconBox("▶", accent))
                    val cc = LinearLayout(this).apply {
                        orientation = LinearLayout.VERTICAL
                        setPadding(dp(16), 0, 0, 0)
                    }
                    cc.addView(label(name, 14f, text).apply { setTypeface(Typeface.DEFAULT_BOLD) })
                    cc.addView(label(pkg, 9f, muted))
                    cc.addView(pill("HUD SIAP", Color.parseColor("#12331E"), green).apply {
                        layoutParams = LinearLayout.LayoutParams(-2, -2).apply { topMargin = dp(6) }
                    })
                    row.addView(cc, LinearLayout.LayoutParams(0, -2, 1f))
                    val go = actionBtn("›", accent, Color.WHITE).apply {
                        setOnClickListener {
                            runCatching {
                                val i = packageManager.getLaunchIntentForPackage(pkg)
                                if (i != null) startActivity(i)
                            }
                        }
                    }
                    row.addView(go, LinearLayout.LayoutParams(dp(54), dp(54)))
                    c.addView(row)
                    listBox.addView(c, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(10) })
                }
        }
        listReloader = { f -> render(f) }
        render("")
        return wrapScroll(box)
    }

    private fun queryGames(): List<Pair<String, String>> {
        val out = mutableListOf<Pair<String, String>>()
        runCatching {
            val intent = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
            val list = packageManager.queryIntentActivities(intent, 0)
            for (ri in list) {
                val pkg = ri.activityInfo.packageName
                val name = ri.loadLabel(packageManager).toString()
                if (pkg == packageName) continue
                val cat = ri.activityInfo.applicationInfo.category
                if (cat == android.content.pm.ApplicationInfo.CATEGORY_GAME ||
                    pkg.contains("game") || pkg in AppConfig.MONITORED_GAME_PACKAGES) {
                    out += pkg to name
                }
            }
        }
        return out.sortedBy { it.second }.take(35)
    }

    private fun buildConfigTab(): View {
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), 0, dp(20), dp(28))
        }

        val c1 = CardView(this)
        c1.addView(label("BRIDGE SISTEM & KONEKTIVITAS", 10f, accent).apply { setTypeface(Typeface.DEFAULT_BOLD) })
        c1.addView(label("GERBANG JEMBATAN SUBSISTEM", 15f, text).apply {
            setTypeface(Typeface.DEFAULT_BOLD); setPadding(0, dp(10), 0, 0)
        })
        c1.addView(label("Bridge Optimasi Hardware Online", 10f, green).apply {
            setPadding(0, dp(4), 0, dp(14))
        })
        c1.addView(bridgeRow("Shizuku", "Bridge Sistem Shizuku Terhubung & Aktif", shizuku.isAvailable()),
            LinearLayout.LayoutParams(-1, -2))
        c1.addView(bridgeRow("Wireless & TCP/IP ADB", "Wireless ADB Bridge Online", shizuku.isAvailable()),
            LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(8) })
        val bS = actionBtn("MINTA IZIN SHIZUKU", accent, Color.WHITE).apply {
            setOnClickListener {
                runCatching {
                    if (!shizuku.isAvailable()) {
                        startActivity(packageManager.getLaunchIntentForPackage("moe.shizuku.privileged.api"))
                    } else {
                        val cls = Class.forName("rikka.shizuku.Shizuku")
                        val m = cls.getMethod("requestPermission", Int::class.javaPrimitiveType)
                        m.invoke(null, 0)
                    }
                }
            }
        }
        c1.addView(bS, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(14) })
        box.addView(c1)

        val c2 = CardView(this)
        c2.addView(label("HUD TAKTIS & AKSELERASI SENTUHAN", 10f, accent).apply {
            setTypeface(Typeface.DEFAULT_BOLD); setPadding(0, 0, 0, dp(10))
        })
        c2.addView(switchRow("EFEK SUARA GAME REAPER", "Aktif • Dinonaktifkan otomatis saat Mode", prefs.hudEnabled) { on ->
            prefs.hudEnabled = on
        })
        box.addView(c2, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(18) })

        val c3 = CardView(this)
        c3.addView(label("MODE DESAIN PANEL HUD IN-GAME", 15f, text).apply { setTypeface(Typeface.DEFAULT_BOLD) })
        c3.addView(label("Pilih dari 3 gaya panel HUD in-game • Mode 3 adalah bawaan", 10f, muted).apply {
            setPadding(0, dp(4), 0, dp(12))
        })
        c3.addView(pill("MODE 3 • AKTIF", Color.parseColor("#2A1114"), accent))
        box.addView(c3, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(18) })

        val c4 = CardView(this)
        val dpiHead = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        dpiHead.addView(label("KALIBRASI KERAPATAN LAYAR", 14f, text).apply {
            setTypeface(Typeface.DEFAULT_BOLD)
        }, LinearLayout.LayoutParams(0, -2, 1f))
        val dpiVal = label("$dpiSelected DPI", 12f, accent)
        dpiHead.addView(dpiVal)
        c4.addView(dpiHead)

        val presets = listOf(360 to "Standar", 368 to "Halus", 376 to "Nyaman", 382 to "Taktis",
            390 to "Seimbang", 398 to "Presisi", 406 to "FOV Luas", 414 to "Maks Aman")
        val grid = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(0, dp(14), 0, 0)
        }
        val row1 = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        presets.take(4).forEach { (v, n) ->
            row1.addView(dpiBtn(v, n) { dpiSelected = v; dpiVal.text = "$v DPI" },
                LinearLayout.LayoutParams(0, -2, 1f).apply { marginEnd = dp(6) })
        }
        grid.addView(row1)
        val row2 = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, dp(6), 0, 0)
        }
        presets.drop(4).forEach { (v, n) ->
            row2.addView(dpiBtn(v, n) { dpiSelected = v; dpiVal.text = "$v DPI" },
                LinearLayout.LayoutParams(0, -2, 1f).apply { marginEnd = dp(6) })
        }
        grid.addView(row2)
        c4.addView(grid)

        val applyDpi = actionBtn("BERLAKU DPI", accent, Color.WHITE).apply {
            setOnClickListener {
                if (shizuku.isAvailable() && shizuku.permissionGranted) {
                    shizuku.runShell("wm density $dpiSelected")
                }
            }
        }
        c4.addView(applyDpi, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(14) })
        box.addView(c4, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(18) })

        val c5 = CardView(this)
        c5.addView(label("PRESET RESOLUSI LAYAR", 14f, text).apply { setTypeface(Typeface.DEFAULT_BOLD) })
        c5.addView(label("Resolusi aktif: 720 x 1640", 10f, muted).apply { setPadding(0, dp(4), 0, dp(14)) })
        val resRow = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        fun resBtn(t1: String, t2: String, active: Boolean, shell: String): LinearLayout {
            val col = LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                gravity = Gravity.CENTER
                setPadding(dp(8), dp(12), dp(8), dp(12))
                background = android.graphics.drawable.GradientDrawable().apply {
                    setColor(if (active) Color.parseColor("#8B1E24") else panel)
                    cornerRadius = dp(8).toFloat()
                }
                setOnClickListener {
                    if (shizuku.isAvailable() && shizuku.permissionGranted) shizuku.runShell(shell)
                }
            }
            col.addView(label(t1, 12f, text))
            col.addView(label(t2, 9f, muted))
            return col
        }
        resRow.addView(resBtn("Warga asli", "Layar Fisik", true, "wm size reset"),
            LinearLayout.LayoutParams(0, -2, 1f).apply { marginEnd = dp(6) })
        resRow.addView(resBtn("Seimbang", "Tajam & Mulus", false, "wm size 720x1600"),
            LinearLayout.LayoutParams(0, -2, 1f).apply { marginEnd = dp(6) })
        resRow.addView(resBtn("eSports Aman", "Hemat GPU Aman", false, "wm size 640x1440"),
            LinearLayout.LayoutParams(0, -2, 1f))
        c5.addView(resRow)
        box.addView(c5, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(18) })

        val c6 = CardView(this)
        c6.addView(label("ID PENGGUNA PERMAINAN", 14f, text).apply { setTypeface(Typeface.DEFAULT_BOLD) })
        c6.addView(label("gr_vip_1578440e29046fd038fdcfbe", 12f, accent).apply {
            setPadding(0, dp(10), 0, 0)
        })
        box.addView(c6, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(18) })

        return wrapScroll(box)
    }

    private fun startPolling() {
        pollJob?.cancel()
        pollJob = scope.launch {
            while (true) {
                runCatching {
                    val s = reader.snapshot()
                    statUpdater?.invoke(s)
                    if (prefs.autoBoost && reader.isUnderPressure(s)) boost.execute(false)
                    if (prefs.gameModeAuto && gm.hasUsageAccess()) gm.tick()
                }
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
'''

count = 0
for path, content in FILES.items():
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    count += 1
print("OK v5 UI Reaper ditulis:", count, "file")