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

add_import("import androidx.compose.material3.Slider")

speed_line = '    var speed by remember(url) { mutableFloatStateOf(prefs.getFloat("speed:" + url, 1f)) }'
if speed_line not in source:
    raise SystemExit("Could not find per-video speed preference anchor")
if 'var volume by remember(url)' not in source:
    source = source.replace(speed_line, speed_line + '\n    var volume by remember(url) { mutableFloatStateOf(prefs.getFloat("volume:" + url, 1f).coerceIn(0f, 1f)) }', 1)

side_effect = '    SideEffect {\n        player.setPlaybackSpeed(speed)'
if side_effect not in source:
    raise SystemExit("Could not find player SideEffect anchor")
source = source.replace(side_effect, '    SideEffect {\n        player.volume = volume\n        player.setPlaybackSpeed(speed)', 1)

status_line = '            Text("Позиция сохраняется автоматически. Закладка запоминает отдельный момент.",'
if status_line not in source:
    raise SystemExit("Could not find player status text anchor")
volume_ui = '''            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Text("Громкость", color = Color.White, style = MaterialTheme.typography.labelMedium)
                Slider(
                    value = volume,
                    onValueChange = {
                        volume = it.coerceIn(0f, 1f)
                        prefs.edit().putFloat("volume:" + url, volume).apply()
                        player.volume = volume
                    },
                    valueRange = 0f..1f,
                    modifier = Modifier.weight(1f)
                )
                Text((volume * 100).toInt().toString() + "%", color = Color.White, style = MaterialTheme.typography.labelSmall)
            }
'''
if 'Text("Громкость"' not in source:
    source = source.replace(status_line, volume_ui + status_line, 1)

kt.write_text(source, encoding="utf-8")
print("Added per-video volume memory and an in-player volume slider.")
