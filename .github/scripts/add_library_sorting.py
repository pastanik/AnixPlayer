import os
from pathlib import Path

project = Path(os.environ["PROJECT_DIR"])
kt = next(project.rglob("MainActivity.kt"))
source = kt.read_text(encoding="utf-8")

signature = "@Composable private fun LibraryScreen("
start = source.find(signature)
if start < 0:
    raise SystemExit("LibraryScreen not found")

state_anchor = '    var libraryTab by remember { mutableStateOf("Все видео") }'
state_add = state_anchor + '\n    var sortMode by remember { mutableStateOf("Имя") }\n    var showSortMenu by remember { mutableStateOf(false) }'
if "var sortMode by remember" not in source:
    if state_anchor not in source:
        raise SystemExit("Library tab state anchor missing")
    source = source.replace(state_anchor, state_add, 1)

old_header = '''                Spacer(Modifier.weight(1f))
                Text("\\${shown.size}", color = Muted, style = MaterialTheme.typography.labelMedium)'''
new_header = '''                Spacer(Modifier.weight(1f))
                Box {
                    TextButton(onClick = { showSortMenu = true }, contentPadding = PaddingValues(horizontal = 5.dp)) {
                        Icon(Icons.Default.Sort, null, modifier = Modifier.size(17.dp))
                        Spacer(Modifier.width(4.dp))
                        Text(sortMode, maxLines = 1)
                    }
                    DropdownMenu(expanded = showSortMenu, onDismissRequest = { showSortMenu = false }) {
                        listOf("Имя", "Размер", "Длительность").forEach { mode ->
                            DropdownMenuItem(text = { Text(mode) }, onClick = { sortMode = mode; showSortMenu = false })
                        }
                    }
                }
                Text("\\${shown.size}", color = Muted, style = MaterialTheme.typography.labelMedium)'''
if old_header in source:
    source = source.replace(old_header, new_header, 1)
elif "TextButton(onClick = { showSortMenu = true }" not in source:
    raise SystemExit("Library list header anchor missing")

old_shown = '            val shown = when (libraryTab) { "Недавние" -> filtered.take(20); "Продолжить" -> filtered.filter { it.uri.toString() in continueWatching }; else -> filtered }'
new_shown = '''            val sortedVideos = when (sortMode) {
                "Размер" -> filtered.sortedByDescending { it.size }
                "Длительность" -> filtered.sortedByDescending { it.duration }
                else -> filtered.sortedBy { it.name.lowercase() }
            }
            val shown = when (libraryTab) { "Недавние" -> sortedVideos.take(20); "Продолжить" -> sortedVideos.filter { it.uri.toString() in continueWatching }; else -> sortedVideos }'''
old_shown_redesign = '            val shown = if (libraryTab == "Недавние") filtered.take(20) else filtered'
if old_shown in source:
    source = source.replace(old_shown, new_shown, 1)
elif old_shown_redesign in source:
    source = source.replace(old_shown_redesign, new_shown, 1)
elif "val sortedVideos = when (sortMode)" not in source:
    raise SystemExit("Video sort anchor missing")


kt.write_text(source, encoding="utf-8")
print("Added library sorting by name, file size and duration.")
