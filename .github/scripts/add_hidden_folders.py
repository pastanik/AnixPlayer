import os
from pathlib import Path

project = Path(os.environ["PROJECT_DIR"])
kt = next(project.rglob("MainActivity.kt"))
source = kt.read_text(encoding="utf-8")

# Persist hidden folder names in the same preferences file used by backup/restore.
state_anchor = '    var favorites by remember { mutableStateOf(prefs.getStringSet("favorites", emptySet())?.toSet() ?: emptySet()) }'
if state_anchor in source and 'var hiddenFolders by remember' not in source:
    source = source.replace(state_anchor, state_anchor + '\n    var hiddenFolders by remember { mutableStateOf(prefs.getStringSet("hidden_folders", emptySet())?.toSet() ?: emptySet()) }', 1)
elif 'var hiddenFolders by remember' not in source:
    raise SystemExit("Could not find favorites state")

# Add the hidden-folder state and callback to both library screens.
call_prefix = 'LibraryScreen(videos, videos.filter'
call_new = 'LibraryScreen(videos, hiddenFolders, { folder -> hiddenFolders = (if (folder in hiddenFolders) hiddenFolders - folder else hiddenFolders + folder).also { prefs.edit().putStringSet("hidden_folders", it).apply() } }, videos.filter'
if call_prefix in source:
    source = source.replace(call_prefix, call_new, 1)
else:
    raise SystemExit("Main library call anchor missing")

fav_prefix = 'LibraryScreen(videos.filter { it.uri.toString() in favorites }, videos.filter'
fav_new = 'LibraryScreen(videos.filter { it.uri.toString() in favorites }, hiddenFolders, { folder -> hiddenFolders = (if (folder in hiddenFolders) hiddenFolders - folder else hiddenFolders + folder).also { prefs.edit().putStringSet("hidden_folders", it).apply() } }, videos.filter'
if fav_prefix in source:
    source = source.replace(fav_prefix, fav_new, 1)
else:
    raise SystemExit("Favorites library call anchor missing")

# Extend the composable signature.
sig_old = '@Composable private fun LibraryScreen(videos: List<VideoFile>, continueWatching: Set<String>, grid: Boolean'
sig_new = '@Composable private fun LibraryScreen(videos: List<VideoFile>, hiddenFolders: Set<String>, onToggleHidden: (String) -> Unit, continueWatching: Set<String>, grid: Boolean'
if sig_old in source:
    source = source.replace(sig_old, sig_new, 1)
elif sig_new not in source:
    raise SystemExit("LibraryScreen signature anchor missing")

# Hide marked folders from normal browsing and search, while keeping them visible in the Folders tab so they can be restored.
filter_anchor = '    val filtered = videos.filter {'
if filter_anchor in source:
    source = source.replace(filter_anchor, '    val visibleVideos = videos.filter { it.folder !in hiddenFolders }\n    val filtered = visibleVideos.filter {', 1)
elif 'val visibleVideos = videos.filter { it.folder !in hiddenFolders }' not in source:
    raise SystemExit("Library filtered list anchor missing")

# Show a hide/show control on each folder row.
chevron = '                                Icon(Icons.Default.ChevronRight, null, tint = Muted)'
toggle = '                                TextButton(onClick = { onToggleHidden(folder) }) { Text(if (folder in hiddenFolders) "Показать" else "Скрыть") }'
if chevron in source:
    source = source.replace(chevron, toggle, 1)
elif 'onToggleHidden(folder)' not in source:
    raise SystemExit("Folder row action anchor missing")

# Correct the count in the library header to count only visible files.
source = source.replace('Text("\\${videos.size} файлов на устройстве"', 'Text("\\${visibleVideos.size} файлов на устройстве"', 1)

kt.write_text(source, encoding="utf-8")
print("Added persistent hide/show controls for folders. Hidden folders remain available in the Folders tab for restoring.")
