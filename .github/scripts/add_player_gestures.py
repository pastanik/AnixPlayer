import os
from pathlib import Path

project = Path(os.environ["PROJECT_DIR"])
kt = next(project.rglob("MainActivity.kt"))
source = kt.read_text(encoding="utf-8")

def add_import(value):
    global source
    if value not in source:
        package_end = source.find("\n", source.find("package "))
        source = source[:package_end + 1] + value + "\n" + source[package_end + 1:]

for imp in [
    "import android.media.AudioManager",
    "import androidx.compose.foundation.gestures.detectDragGestures",
    "import androidx.compose.ui.input.pointer.pointerInput",
    "import androidx.compose.ui.geometry.Offset",
]:
    add_import(imp)

anchor = '            modifier = Modifier.fillMaxWidth().weight(1f)\n        )'
replacement = '''            modifier = Modifier.fillMaxWidth().weight(1f).pointerInput(player) {
                var startX = 0f
                var totalX = 0f
                var totalY = 0f
                detectDragGestures(
                    onDragStart = { point -> startX = point.x; totalX = 0f; totalY = 0f },
                    onDragEnd = { },
                    onDragCancel = { },
                    onDrag = { change, amount ->
                        change.consume()
                        totalX += amount.x
                        totalY += amount.y
                        if (kotlin.math.abs(totalX) > kotlin.math.abs(totalY)) {
                            val jump = (amount.x * 180L / 900f).toLong()
                            player.seekTo((player.currentPosition + jump).coerceIn(0L, player.duration.coerceAtLeast(0L)))
                        } else {
                            val activityWindow = activity?.window
                            if (startX < size.width / 2f) {
                                if (activityWindow != null) {
                                    val attrs = activityWindow.attributes
                                    val current = if (attrs.screenBrightness < 0f) 0.5f else attrs.screenBrightness
                                    attrs.screenBrightness = (current - amount.y / 700f).coerceIn(0.05f, 1f)
                                    activityWindow.attributes = attrs
                                }
                            } else {
                                val audio = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
                                val maxVolume = audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
                                val currentVolume = audio.getStreamVolume(AudioManager.STREAM_MUSIC)
                                val step = if (amount.y < 0) 1 else -1
                                if (kotlin.math.abs(totalY) > 14f) {
                                    audio.setStreamVolume(AudioManager.STREAM_MUSIC, (currentVolume + step).coerceIn(0, maxVolume), 0)
                                    totalY = 0f
                                }
                            }
                        }
                    }
                )
            }
        )'''
if anchor in source:
    source = source.replace(anchor, replacement, 1)
elif "pointerInput(player)" not in source:
    raise SystemExit("PlayerView gesture insertion point not found; no source changed.")

kt.write_text(source, encoding="utf-8")
print("Added swipe gestures: horizontal seek, left-side brightness, right-side system volume.")
