package com.reaperx.ui.widgets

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
