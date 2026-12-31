import os
from pathlib import Path

project = Path(os.environ["PROJECT_DIR"])
kt = next(project.rglob("MainActivity.kt"))
source = kt.read_text(encoding="utf-8")

# Add per-video subtitle appearance controls without replacing the player.
signature = "private fun ExoVideo("
pos = source.find(signature)
if pos < 0:
    raise SystemExit("ExoVideo not found")
head, player = source[:pos], source[pos:]

state_anchor = '    var speed by remember(url) { mutableFloatStateOf(prefs.getFloat("speed:" + url, 1f)) }'
state_add = '''
    var subtitleSize by remember(url) { mutableFloatStateOf(prefs.getFloat("subtitle_size:" + url, 22f)) }
    var subtitleColorIndex by remember(url) { mutableIntStateOf(prefs.getInt("subtitle_color:" + url, 0).coerceIn(0, 2)) }
    val subtitleColors = listOf(android.graphics.Color.WHITE, android.graphics.Color.YELLOW, android.graphics.Color.CYAN)
    val subtitleColorNames = listOf("Белый", "Жёлтый", "Голубой")
'''
if "var subtitleSize by remember(url)" not in player:
    if state_anchor not in player:
        raise SystemExit("ExoVideo speed state anchor missing")
    player = player.replace(state_anchor, state_anchor + state_add, 1)

# Apply settings on every PlayerView update, including when the player is first created.
view_anchor = '''                it.player = player
                it.resizeMode = aspectModes[aspectIndex]
'''
view_add = '''                it.player = player
                it.resizeMode = aspectModes[aspectIndex]
                it.subtitleView?.setFixedTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, subtitleSize)
                it.subtitleView?.setStyle(androidx.media3.ui.CaptionStyleCompat(
                    subtitleColors[subtitleColorIndex],
                    android.graphics.Color.TRANSPARENT,
                    android.graphics.Color.TRANSPARENT,
                    androidx.media3.ui.CaptionStyleCompat.EDGE_TYPE_OUTLINE,
                    android.graphics.Color.BLACK,
                    null
                ))
'''
if "setFixedTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, subtitleSize)" not in player:
    if view_anchor not in player:
        raise SystemExit("PlayerView update anchor missing")
    player = player.replace(view_anchor, view_add, 1)

factory_anchor = '''                this.player = player
                useController = true
                resizeMode = aspectModes[aspectIndex]
'''
factory_add = '''                this.player = player
                useController = true
                resizeMode = aspectModes[aspectIndex]
                subtitleView?.setFixedTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, subtitleSize)
                subtitleView?.setStyle(androidx.media3.ui.CaptionStyleCompat(
                    subtitleColors[subtitleColorIndex],
                    android.graphics.Color.TRANSPARENT,
                    android.graphics.Color.TRANSPARENT,
                    androidx.media3.ui.CaptionStyleCompat.EDGE_TYPE_OUTLINE,
                    android.graphics.Color.BLACK,
                    null
                ))
'''
if "subtitleView?.setFixedTextSize" not in player:
    if factory_anchor not in player:
        raise SystemExit("PlayerView factory anchor missing")
    player = player.replace(factory_anchor, factory_add, 1)

controls_anchor = '            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {'
controls = '''            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
                OutlinedButton(
                    onClick = {
                        subtitleSize = if (subtitleSize >= 30f) 16f else subtitleSize + 2f
                        prefs.edit().putFloat("subtitle_size:" + url, subtitleSize).apply()
                    },
                    modifier = Modifier.weight(1f),
                    contentPadding = PaddingValues(horizontal = 5.dp, vertical = 7.dp)
                ) { Text("Текст: " + subtitleSize.toInt() + "sp", maxLines = 1) }
                OutlinedButton(
                    onClick = {
                        subtitleColorIndex = (subtitleColorIndex + 1) % subtitleColors.size
                        prefs.edit().putInt("subtitle_color:" + url, subtitleColorIndex).apply()
                    },
                    modifier = Modifier.weight(1f),
                    contentPadding = PaddingValues(horizontal = 5.dp, vertical = 7.dp)
                ) { Text(subtitleColorNames[subtitleColorIndex], maxLines = 1) }
            }
'''
if "Текст: " + ' + subtitleSize.toInt()' not in player:
    if controls_anchor not in player:
        raise SystemExit("Player controls row anchor missing")
    player = player.replace(controls_anchor, controls + controls_anchor, 1)

source = head + player
kt.write_text(source, encoding="utf-8")
print("Added per-video subtitle size and color controls.")
