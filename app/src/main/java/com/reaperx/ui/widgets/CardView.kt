package com.reaperx.ui.widgets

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
