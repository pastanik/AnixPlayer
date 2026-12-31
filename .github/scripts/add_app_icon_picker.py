import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path

project = Path(os.environ["PROJECT_DIR"])
main_files = list(project.rglob("MainActivity.kt"))
manifest_files = list(project.rglob("AndroidManifest.xml"))
if not main_files or not manifest_files:
    raise SystemExit("MainActivity.kt or AndroidManifest.xml not found")
kt = main_files[0]
manifest = manifest_files[0]
s = kt.read_text(encoding="utf-8")

# Persist the selected launcher icon and expose the picker in Settings.
state_line = '    var accentArgb by remember { mutableStateOf(prefs.getInt("accent", 0xFF9B7BFF.toInt())) }\n'
if state_line not in s:
    raise SystemExit("Accent state insertion point missing")
if 'var appIconIndex by remember' not in s:
    s = s.replace(state_line, state_line + '    var appIconIndex by remember { mutableStateOf(prefs.getInt("app_icon", 0)) }\n    val iconContext = LocalContext.current\n')

old_call = 'Page.Settings -> SettingsScreen(wallpaper, dim, accentArgb, { accentArgb = it; prefs.edit().putInt("accent", it).apply() }, { wallpaperPicker.launch(arrayOf("image/*")) }, { wallpaper = null; prefs.edit().remove("wallpaper").apply() }, { dim = it; prefs.edit().putFloat("dim", it).apply() })'
new_call = 'Page.Settings -> SettingsScreen(wallpaper, dim, accentArgb, { accentArgb = it; prefs.edit().putInt("accent", it).apply() }, appIconIndex, { appIconIndex = it; prefs.edit().putInt("app_icon", it).apply(); setAnixAppIcon(iconContext, it) }, { wallpaperPicker.launch(arrayOf("image/*")) }, { wallpaper = null; prefs.edit().remove("wallpaper").apply() }, { dim = it; prefs.edit().putFloat("dim", it).apply() })'
if old_call not in s and 'SettingsScreen(wallpaper, dim, accentArgb' not in s:
    raise SystemExit("SettingsScreen call not found")
if old_call in s:
    s = s.replace(old_call, new_call)
else:
    raise SystemExit("SettingsScreen call signature differs; refusing unsafe replacement")

old_sig = '@Composable private fun SettingsScreen(wallpaper: String?, dim: Float, accentArgb: Int, onAccent: (Int) -> Unit, onPick: () -> Unit, onClear: () -> Unit, onDim: (Float) -> Unit) {'
new_sig = '@Composable private fun SettingsScreen(wallpaper: String?, dim: Float, accentArgb: Int, onAccent: (Int) -> Unit, appIconIndex: Int, onAppIcon: (Int) -> Unit, onPick: () -> Unit, onClear: () -> Unit, onDim: (Float) -> Unit) {'
if old_sig not in s:
    raise SystemExit("SettingsScreen signature not found")
s = s.replace(old_sig, new_sig)

heading = '        Text("Персонализируй внешний вид AnixPlayer", color = Muted, modifier = Modifier.padding(top = 4.dp, bottom = 18.dp))\n'
icon_card = '''        Card(colors = CardDefaults.cardColors(containerColor = SurfaceDark), shape = RoundedCornerShape(18.dp), modifier = Modifier.fillMaxWidth()) {
            Column(Modifier.padding(16.dp)) {
                Text("Иконка приложения", color = Color.White, fontWeight = FontWeight.SemiBold)
                Text("Выбери стиль значка AnixPlayer. Изменение появится на рабочем столе.", color = Muted, style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = 4.dp, bottom = 12.dp))
                val iconChoices = listOf("AnixPlayer" to 0xFF8B5CF6.toInt(), "Аниме • Сакура" to 0xFFEC6B9A.toInt(), "Аниме • Лазурь" to 0xFF35A7D8.toInt(), "Аниме • Изумруд" to 0xFF36A987.toInt(), "Аниме • Ночь" to 0xFF53618E.toInt(), "Аниме • Янтарь" to 0xFFE59A3A.toInt())
                iconChoices.chunked(3).forEachIndexed { rowIndex, group ->
                    Row(Modifier.fillMaxWidth().padding(vertical = 5.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        group.forEachIndexed { colIndex, choice ->
                            val index = rowIndex * 3 + colIndex
                            Column(Modifier.weight(1f).clip(RoundedCornerShape(12.dp)).clickable { onAppIcon(index) }.background(if (appIconIndex == index) choice.second.copy(alpha = 0.18f) else Color(0xFF252936)).padding(vertical = 10.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                                Box(Modifier.size(48.dp).clip(RoundedCornerShape(14.dp)).background(Color(choice.second)), contentAlignment = Alignment.Center) {
                                    if (index == 0) Icon(Icons.Default.PlayArrow, null, tint = Color.White, modifier = Modifier.size(34.dp))
                                    else Text("✦", color = Color.White, style = MaterialTheme.typography.headlineMedium)
                                }
                                Text(choice.first, color = Color.White, style = MaterialTheme.typography.labelSmall, maxLines = 1)
                                if (appIconIndex == index) Text("Выбрано", color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.labelSmall)
                            }
                        }
                        repeat(3 - group.size) { Spacer(Modifier.weight(1f)) }
                    }
                }
            }
        }
        Spacer(Modifier.height(14.dp))
'''
placeholder = '''        Card(colors = CardDefaults.cardColors(containerColor = SurfaceDark), shape = RoundedCornerShape(18.dp)) {
            Column(Modifier.padding(16.dp)) { Text("Иконка приложения", color = Color.White, fontWeight = FontWeight.SemiBold); Text("В этой первой версии используется фирменная иконка AnixPlayer. Переключение вариантов и пользовательская иконка будут добавлены отдельным этапом: Android требует для этого заранее подготовленные варианты значка.", color = Muted, style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = 6.dp)) }
        }'''
if placeholder in s:
    s = s.replace(placeholder, icon_card.rstrip())
elif 'val iconChoices = listOf(' not in s:
    if heading not in s:
        raise SystemExit("Settings heading insertion point missing")
    s = s.replace(heading, heading + icon_card)
s=s.replace('choice.second.copy(alpha = 0.18f)', 'Color(choice.second).copy(alpha = 0.18f)')


# Add runtime launcher-alias switcher.
helper = '''
private fun setAnixAppIcon(context: Context, selected: Int) {
    val aliases = listOf("AnixIconDefault", "AnixIconSakura", "AnixIconAzure", "AnixIconEmerald", "AnixIconNight", "AnixIconAmber")
    val pm = context.packageManager
    aliases.forEachIndexed { index, alias ->
        val component = android.content.ComponentName(context.packageName, context.packageName + "." + alias)
        pm.setComponentEnabledSetting(component,
            if (index == selected.coerceIn(0, aliases.lastIndex)) android.content.pm.PackageManager.COMPONENT_ENABLED_STATE_ENABLED
            else android.content.pm.PackageManager.COMPONENT_ENABLED_STATE_DISABLED,
            android.content.pm.PackageManager.DONT_KILL_APP)
    }
}
'''
if 'private fun setAnixAppIcon(' not in s:
    s += '\n' + helper
kt.write_text(s, encoding="utf-8")

# Generate lightweight vector launcher icons, including original anime-inspired mascots.
ANDROID = "{http://schemas.android.com/apk/res/android}"
ET.register_namespace("android", "http://schemas.android.com/apk/res/android")
root = ET.parse(manifest).getroot()
app = root.find("application")
if app is None:
    raise SystemExit("Manifest application element missing")

# Find the existing launcher activity and remove only its launcher intent filter.
launcher = None
for activity in list(app):
    if activity.tag not in ("activity", "activity-alias"):
        continue
    for filt in list(activity.findall("intent-filter")):
        actions = [x.get(ANDROID + "name") for x in filt.findall("action")]
        cats = [x.get(ANDROID + "name") for x in filt.findall("category")]
        if "android.intent.action.MAIN" in actions and "android.intent.category.LAUNCHER" in cats:
            if activity.tag == "activity":
                launcher = activity.get(ANDROID + "name")
            activity.remove(filt)
if not launcher:
    # Most projects use MainActivity; verify it exists before aliasing.
    candidates = [a.get(ANDROID + "name") for a in app.findall("activity")]
    launcher = next((x for x in candidates if x and x.endswith("MainActivity")), None)
if not launcher:
    raise SystemExit("Could not identify MainActivity launcher target")

res = project / "app" / "src" / "main" / "res"
drawable = res / "drawable"
drawable.mkdir(parents=True, exist_ok=True)

def vector(bg, hair, accent, eyes="#24243A", logo=False):
    if logo:
        paths = f'''
        <path android:fillColor="#FFFFFF" android:pathData="M43,30 L76,54 L43,78 Z"/>
        <path android:fillColor="{accent}" android:pathData="M16,16 Q16,10 22,10 L86,10 Q92,10 92,16 L92,92 Q92,98 86,98 L22,98 Q16,98 16,92 Z" android:fillAlpha="0.10"/>
        <path android:fillColor="#FFFFFF" android:pathData="M22,18 L86,18 L86,90 L22,90 Z" android:fillAlpha="0.06"/>
        '''
    else:
        paths = f'''
        <path android:fillColor="{hair}" android:pathData="M18,48 C15,21 34,9 56,10 C83,9 96,28 91,57 L85,78 L22,78 Z"/>
        <path android:fillColor="#FFD9C8" android:pathData="M27,43 C27,23 39,18 55,18 C73,18 82,29 81,47 L78,71 C74,85 65,91 54,91 C41,91 31,82 28,69 Z"/>
        <path android:fillColor="{hair}" android:pathData="M20,49 C28,34 34,20 47,17 C37,32 48,36 58,29 C69,24 75,19 80,25 C91,37 87,48 88,54 C78,47 74,40 71,34 C59,47 44,49 31,47 L25,65 Z"/>
        <path android:fillColor="{eyes}" android:pathData="M35,57 Q42,49 49,57 Q42,65 35,57 M60,57 Q67,49 74,57 Q67,65 60,57"/>
        <path android:fillColor="#FFFFFF" android:pathData="M39,55 Q42,52 45,55 Q42,59 39,55 M64,55 Q67,52 70,55 Q67,59 64,55"/>
        <path android:fillColor="#D96F7C" android:pathData="M49,75 Q55,79 61,75 Q56,85 49,75"/>
        <path android:fillColor="{accent}" android:pathData="M23,42 L15,65 L26,61 Z M83,42 L94,65 L82,61 Z"/>
        '''
    return f'''<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="{bg}" android:pathData="M0,0 L108,0 L108,108 L0,108 Z"/>
    {paths}
    </vector>'''

icons = [
    ("ic_anix_launcher", "#241A3D", "#9B7BFF", "#C5B5FF", True),
    ("ic_anix_sakura", "#3B2038", "#F28BB5", "#FFD1E3", False),
    ("ic_anix_azure", "#142E4B", "#39A9E8", "#A9E5FF", False),
    ("ic_anix_emerald", "#153A35", "#39B58F", "#B8F0D9", False),
    ("ic_anix_night", "#20243D", "#7889C8", "#C8D0FF", False),
    ("ic_anix_amber", "#49301C", "#E6A24B", "#FFE0A3", False),
]
for name, bg, hair, accent, is_logo in icons:
    (drawable / f"{name}.xml").write_text(vector(bg, hair, accent, logo=is_logo), encoding="utf-8")

# Set the polished player logo as the manifest/application icon.
app.set(ANDROID + "icon", "@drawable/ic_anix_launcher")
names = ["AnixIconDefault", "AnixIconSakura", "AnixIconAzure", "AnixIconEmerald", "AnixIconNight", "AnixIconAmber"]
resources = ["ic_anix_launcher", "ic_anix_sakura", "ic_anix_azure", "ic_anix_emerald", "ic_anix_night", "ic_anix_amber"]
for alias, icon in zip(names, resources):
    el = ET.SubElement(app, "activity-alias", {
        ANDROID + "name": "." + alias,
        ANDROID + "targetActivity": launcher,
        ANDROID + "enabled": "true" if alias == names[0] else "false",
        ANDROID + "exported": "true",
        ANDROID + "icon": "@drawable/" + icon,
        ANDROID + "label": "AnixPlayer"
    })
    filt = ET.SubElement(el, "intent-filter")
    ET.SubElement(filt, "action", {ANDROID + "name": "android.intent.action.MAIN"})
    ET.SubElement(filt, "category", {ANDROID + "name": "android.intent.category.LAUNCHER"})
ET.indent(root, space="    ")
manifest.write_text('<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="unicode"), encoding="utf-8")
print("Added six switchable AnixPlayer launcher icons and anime-inspired vector mascots.")
