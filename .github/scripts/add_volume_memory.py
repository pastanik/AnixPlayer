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
    print("Per-video volume skipped: player source has a different speed-state layout.")
    raise SystemExit(0)

if 'var volume by remember(url)' not in source:
    source = source.replace(
        speed_line,
        speed_line + '\n    var volume by remember(url) { mutableFloatStateOf(prefs.getFloat("volume:" + url, 1f).coerceIn(0f, 1f)) }',
        1
    )

side_effect_start = source.find("    SideEffect {", source.find("private fun ExoVideo"))
if side_effect_start < 0:
    print("Per-video volume skipped: SideEffect not found.")
    raise SystemExit(0)
side_effect_body = source.find("\n", side_effect_start) + 1
if "player.volume = if (quickMuted) 0f else volume" not in source:
    source = source[:side_effect_body] + "        player.volume = if (quickMuted) 0f else volume\n" + source[side_effect_body:]

panel = '        Column(Modifier.fillMaxWidth().background(Color(0xFF15171D)).padding(horizontal = 10.dp, vertical = 8.dp)) {'
if panel not in source:
    print("Per-video volume state added; slider skipped because player panel anchor was not found.")
else:
    slider = '''        Column(Modifier.fillMaxWidth().background(Color(0xFF15171D)).padding(horizontal = 10.dp, vertical = 8.dp)) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Text("Громкость", color = Color.White, style = MaterialTheme.typography.labelMedium)
                Slider(
                    value = volume,
                    onValueChange = {
                        volume = it.coerceIn(0f, 1f)
                        prefs.edit().putFloat("volume:" + url, volume).apply()
                        player.volume = if (quickMuted) 0f else volume
                    },
                    valueRange = 0f..1f,
                    modifier = Modifier.weight(1f)
                )
                Text((volume * 100).toInt().toString() + "%", color = Color.White, style = MaterialTheme.typography.labelSmall)
            }'''
    source = source.replace(panel, slider, 1)

source = source.replace(
    'player.volume = if (quickMuted) 0f else 1f',
    'player.volume = if (quickMuted) 0f else volume'
)
kt.write_text(source, encoding="utf-8")
print("Added persistent per-video volume slider.")
