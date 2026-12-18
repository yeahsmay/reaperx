package com.reaperx.ui.screens
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.reaperx.core.BoostEngine
import com.reaperx.core.BoostReport
import com.reaperx.ui.theme.*
import kotlinx.coroutines.launch
@Composable fun BoostScreen(engine: BoostEngine) {
    var rep by remember { mutableStateOf<BoostReport?>(null) }; val sc = rememberCoroutineScope()
    Column(Modifier.fillMaxSize().padding(20.dp)) {
        Text("BOOST", fontSize = 26.sp, color = Accent); Spacer(Modifier.height(16.dp))
        Button(onClick = { sc.launch { rep = engine.execute() } }, colors = ButtonDefaults.buttonColors(containerColor = Accent)) { Text("JALANKAN BOOST") }
        Spacer(Modifier.height(12.dp))
        rep?.let { Text("Freed: \${it.freedMb} MB  (\${it.durationMs} ms)", color = Accent) }
    }
}
