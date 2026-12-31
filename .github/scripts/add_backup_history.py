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
    "import org.json.JSONArray",
    "import org.json.JSONObject",
]:
    add_import(imp)

# Create a JSON backup file containing all app preferences.
anchor = '    val wallpaperPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->'
if anchor not in source:
    raise SystemExit("Wallpaper picker anchor missing")
if "val backupLauncher =" not in source:
    insert = r'''
    val backupLauncher = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/json")) { uri ->
        if (uri != null) {
            runCatching {
                val json = JSONObject()
                prefs.all.forEach { (key, value) ->
                    when (value) {
                        is Set<*> -> json.put(key, JSONArray(value.map { it.toString() }))
                        is String, is Boolean, is Int, is Long, is Float -> json.put(key, value)
                    }
                }
                context.contentResolver.openOutputStream(uri)?.bufferedWriter()?.use { it.write(json.toString(2)) }
            }
        }
    }
    val restoreLauncher = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            runCatching {
                val json = context.contentResolver.openInputStream(uri)?.bufferedReader()?.use { it.readText() }?.let { JSONObject(it) }
                    ?: throw IllegalStateException("Empty backup")
                val editor = prefs.edit().clear()
                json.keys().forEach { key ->
                    val value = json.get(key)
                    when (value) {
                        is JSONArray -> {
                            val values = buildSet { for (i in 0 until value.length()) add(value.getString(i)) }
                            editor.putStringSet(key, values)
                        }
                        is Boolean -> editor.putBoolean(key, value)
                        is Int -> editor.putInt(key, value)
                        is Long -> editor.putLong(key, value)
                        is Double -> editor.putFloat(key, value.toFloat())
                        is String -> editor.putString(key, value)
                    }
                }
                editor.apply()
                favorites = prefs.getStringSet("favorites", emptySet())?.toSet() ?: emptySet()
                wallpaper = prefs.getString("wallpaper", null)
                dim = prefs.getFloat("dim", .72f)
                accentArgb = prefs.getInt("accent", 0xFF9B7BFF.toInt())
                appIconIndex = prefs.getInt("app_icon", 0)
                setAnixAppIcon(context, appIconIndex)
            }
        }
    }
'''
    source = source.replace(anchor, insert + "\n" + anchor, 1)

# Provide a safe history-clearing action for saved playback positions.
old_call = 'Page.Settings -> SettingsScreen(wallpaper, dim, accentArgb, { accentArgb = it; prefs.edit().putInt("accent", it).apply() }, appIconIndex, { appIconIndex = it; prefs.edit().putInt("app_icon", it).apply(); setAnixAppIcon(iconContext, it) }, { wallpaperPicker.launch(arrayOf("image/*")) }, { wallpaper = null; prefs.edit().remove("wallpaper").apply() }, { dim = it; prefs.edit().putFloat("dim", it).apply() })'
new_call = 'Page.Settings -> SettingsScreen(wallpaper, dim, accentArgb, { accentArgb = it; prefs.edit().putInt("accent", it).apply() }, appIconIndex, { appIconIndex = it; prefs.edit().putInt("app_icon", it).apply(); setAnixAppIcon(iconContext, it) }, { wallpaperPicker.launch(arrayOf("image/*")) }, { wallpaper = null; prefs.edit().remove("wallpaper").apply() }, { dim = it; prefs.edit().putFloat("dim", it).apply() }, { backupLauncher.launch("AnixPlayer-backup.json") }, { restoreLauncher.launch(arrayOf("application/json", "text/*", "*/*")) }, { prefs.all.keys.filter { it.startsWith("position:") || it.startsWith("bookmark:") }.forEach { key -> prefs.edit().remove(key).apply() } })'
if old_call in source:
    source = source.replace(old_call, new_call, 1)
elif "backupLauncher.launch" not in source:
    raise SystemExit("SettingsScreen call anchor missing")

old_sig = '@Composable private fun SettingsScreen(wallpaper: String?, dim: Float, accentArgb: Int, onAccent: (Int) -> Unit, appIconIndex: Int, onAppIcon: (Int) -> Unit, onPick: () -> Unit, onClear: () -> Unit, onDim: (Float) -> Unit) {'
new_sig = '@Composable private fun SettingsScreen(wallpaper: String?, dim: Float, accentArgb: Int, onAccent: (Int) -> Unit, appIconIndex: Int, onAppIcon: (Int) -> Unit, onPick: () -> Unit, onClear: () -> Unit, onDim: (Float) -> Unit, onBackup: () -> Unit, onRestore: () -> Unit, onClearHistory: () -> Unit) {'
if old_sig in source:
    source = source.replace(old_sig, new_sig, 1)
elif "onClearHistory: () -> Unit" not in source:
    raise SystemExit("SettingsScreen signature anchor missing")

heading = '        Text("Персонализируй внешний вид AnixPlayer", color = Muted, modifier = Modifier.padding(top = 4.dp, bottom = 18.dp))\n'
card = r'''        Card(colors = CardDefaults.cardColors(containerColor = SurfaceDark), shape = RoundedCornerShape(18.dp), modifier = Modifier.fillMaxWidth()) {
            Column(Modifier.padding(16.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Default.Backup, null, tint = MaterialTheme.colorScheme.primary)
                    Spacer(Modifier.width(10.dp))
                    Text("Резервная копия и история", color = Color.White, fontWeight = FontWeight.SemiBold)
                }
                Text("Сохрани избранное, оформление и настройки в JSON-файл. Его можно восстановить позже.", color = Muted, style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = 6.dp, bottom = 12.dp))
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = onBackup, modifier = Modifier.weight(1f)) { Text("Экспорт") }
                    OutlinedButton(onClick = onRestore, modifier = Modifier.weight(1f)) { Text("Импорт") }
                }
                OutlinedButton(onClick = onClearHistory, modifier = Modifier.fillMaxWidth().padding(top = 6.dp)) {
                    Icon(Icons.Default.DeleteSweep, null)
                    Spacer(Modifier.width(7.dp))
                    Text("Очистить историю и закладки")
                }
            }
        }
        Spacer(Modifier.height(14.dp))
'''
if heading in source and 'Резервная копия и история' not in source:
    source = source.replace(heading, heading + card, 1)
elif 'Резервная копия и история' not in source:
    raise SystemExit("Settings heading anchor missing")

kt.write_text(source, encoding="utf-8")
print("Added JSON settings/favorites backup, restore, and playback history cleanup.")
