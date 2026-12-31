import os
import re
from pathlib import Path

project = Path(os.environ["PROJECT_DIR"])
matches = list(project.rglob("MainActivity.kt"))
if not matches:
    raise SystemExit("MainActivity.kt not found")
p = matches[0]
s = p.read_text(encoding="utf-8")

s = s.replace("private val Accent = Color(0xFF9B7BFF)\n", "")
s = re.sub(r"\bAccent\b", "MaterialTheme.colorScheme.primary", s)

state_line = '    var dim by remember { mutableFloatStateOf(prefs.getFloat("dim", .72f)) }\n'
if state_line not in s:
    raise SystemExit("Could not find theme state insertion point")
s = s.replace(
    state_line,
    state_line
    + '    var accentArgb by remember { mutableStateOf(prefs.getInt("accent", 0xFF9B7BFF.toInt())) }\n'
    + '    val accentColor = Color(accentArgb)\n'
)

old_theme = "MaterialTheme(colorScheme = darkColorScheme(primary = MaterialTheme.colorScheme.primary, background = Bg, surface = SurfaceDark))"
if old_theme not in s:
    raise SystemExit("Could not find MaterialTheme declaration")
s = s.replace(
    old_theme,
    "MaterialTheme(colorScheme = darkColorScheme(primary = accentColor, background = Bg, surface = SurfaceDark))"
)

old_call = 'Page.Settings -> SettingsScreen(wallpaper, dim, { wallpaperPicker.launch(arrayOf("image/*")) }, { wallpaper = null; prefs.edit().remove("wallpaper").apply() }, { dim = it; prefs.edit().putFloat("dim", it).apply() })'
new_call = 'Page.Settings -> SettingsScreen(wallpaper, dim, accentArgb, { accentArgb = it; prefs.edit().putInt("accent", it).apply() }, { wallpaperPicker.launch(arrayOf("image/*")) }, { wallpaper = null; prefs.edit().remove("wallpaper").apply() }, { dim = it; prefs.edit().putFloat("dim", it).apply() })'
if old_call not in s:
    raise SystemExit("Could not find SettingsScreen call")
s = s.replace(old_call, new_call)

old_sig = '@Composable private fun SettingsScreen(wallpaper: String?, dim: Float, onPick: () -> Unit, onClear: () -> Unit, onDim: (Float) -> Unit) {'
new_sig = '@Composable private fun SettingsScreen(wallpaper: String?, dim: Float, accentArgb: Int, onAccent: (Int) -> Unit, onPick: () -> Unit, onClear: () -> Unit, onDim: (Float) -> Unit) {'
if old_sig not in s:
    raise SystemExit("Could not find SettingsScreen declaration")
s = s.replace(old_sig, new_sig)

heading = '        Text("Персонализируй внешний вид AnixPlayer", color = Muted, modifier = Modifier.padding(top = 4.dp, bottom = 18.dp))\n'
if heading not in s:
    raise SystemExit("Could not find settings heading")

color_card = '''        Card(colors = CardDefaults.cardColors(containerColor = SurfaceDark), shape = RoundedCornerShape(18.dp)) {
            Column(Modifier.padding(16.dp)) {
                Text("Цвет темы", color = Color.White, fontWeight = FontWeight.SemiBold)
                Text("Выбери цвет кнопок, значков и выделения", color = Muted, style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = 4.dp, bottom = 12.dp))
                val choices = listOf("Фиолетовый" to 0xFF9B7BFF.toInt(), "Синий" to 0xFF448AFF.toInt(), "Голубой" to 0xFF26C6DA.toInt(), "Зелёный" to 0xFF4CAF50.toInt(), "Оранжевый" to 0xFFFF9800.toInt(), "Красный" to 0xFFEF5350.toInt(), "Розовый" to 0xFFEC407A.toInt(), "Золотой" to 0xFFFFC107.toInt())
                choices.chunked(4).forEach { group ->
                    Row(Modifier.fillMaxWidth().padding(vertical = 5.dp), horizontalArrangement = Arrangement.spacedBy(18.dp), verticalAlignment = Alignment.CenterVertically) {
                        group.forEach { (name, value) ->
                            Box(Modifier.size(42.dp).clip(RoundedCornerShape(50)).background(Color(value)).clickable { onAccent(value) }, contentAlignment = Alignment.Center) {
                                if (accentArgb == value) Icon(Icons.Default.Check, contentDescription = name, tint = Color.White)
                            }
                        }
                    }
                }
                Text("Выбран: " + (choices.firstOrNull { it.second == accentArgb }?.first ?: "Свой цвет"), color = Muted, style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = 8.dp))
            }
        }
        Spacer(Modifier.height(14.dp))
'''
s = s.replace(heading, heading + color_card)
p.write_text(s, encoding="utf-8")
print("Added persistent theme color picker:", p)
