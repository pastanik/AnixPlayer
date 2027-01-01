import os
from pathlib import Path

project = Path(os.environ["PROJECT_DIR"])
p = next(project.rglob("MainActivity.kt"))
source = p.read_text(encoding="utf-8")

# Lightweight Liquid Glass visual pass: translucent navy surfaces, cool highlights,
# and restrained contrast so the wallpaper remains visible without expensive blur.
source = source.replace('private val Bg = Color(0xFF17191F)', 'private val Bg = Color(0xFF0B1020)')
source = source.replace('private val SurfaceDark = Color(0xFF222630)', 'private val SurfaceDark = Color(0xCC202B40)')
source = source.replace('private val Muted = Color(0xFF9AA0AD)', 'private val Muted = Color(0xFFADB9CC)')
source = source.replace('RoundedCornerShape(16.dp)', 'RoundedCornerShape(20.dp)')
source = source.replace('RoundedCornerShape(18.dp)', 'RoundedCornerShape(22.dp)')
source = source.replace('RoundedCornerShape(14.dp)', 'RoundedCornerShape(18.dp)')

def replace_function(name, replacement):
    global source
    pos = source.find(f"private fun {name}(")
    if pos < 0: raise SystemExit(f"Function {name} not found")
    start = source.rfind("@Composable", 0, pos)
    brace = source.find("{", pos)
    depth = 0
    end = None
    for i in range(brace, len(source)):
        if source[i] == "{": depth += 1
        elif source[i] == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    if start < 0 or end is None: raise SystemExit(f"Could not locate {name}")
    source = source[:start] + replacement + source[end:]

library = r'''@Composable private fun LibraryScreen(videos: List<VideoFile>, grid: Boolean, onGrid: (Boolean) -> Unit, query: String, onQuery: (String) -> Unit, favorites: Set<String>, onFavorite: (String) -> Unit, onPlay: (VideoFile) -> Unit, onOnline: () -> Unit) {
    var selectedFolder by remember { mutableStateOf<String?>(null) }
    var libraryTab by remember { mutableStateOf("Все видео") }
    val folders = remember(videos) { videos.map { it.folder }.distinct().sorted() }
    val folderContext = LocalContext.current
    val folderPrefs = remember(folderContext) { folderContext.getSharedPreferences("anix_settings", Context.MODE_PRIVATE) }
    var editingFolder by remember { mutableStateOf<String?>(null) }
    val folderIcons = listOf(Icons.Default.Folder, Icons.Default.FolderOpen, Icons.Default.Movie, Icons.Default.Favorite, Icons.Default.Star, Icons.Default.Collections)

    val filtered = videos.filter { (selectedFolder == null || it.folder == selectedFolder) && (it.name.contains(query, true) || it.folder.contains(query, true)) }
    Column(Modifier.fillMaxSize().padding(horizontal = 16.dp)) {
        if (editingFolder != null) {
            AlertDialog(onDismissRequest = { editingFolder = null }, title = { Text("Значок папки") },
                text = { Column {
                    Text(editingFolder ?: "", color = Muted, style = MaterialTheme.typography.bodySmall)
                    Row(Modifier.fillMaxWidth().padding(top = 14.dp), horizontalArrangement = Arrangement.SpaceEvenly) {
                        folderIcons.forEachIndexed { index, icon ->
                            IconButton(onClick = {
                                folderPrefs.edit().putInt("folder_icon:" + editingFolder, index).apply()
                                editingFolder = null
                            }) { Icon(icon, "Вариант", tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(27.dp)) }
                        }
                    }
                } }, confirmButton = { TextButton(onClick = { editingFolder = null }) { Text("Закрыть") } })
        }

        Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(top = 4.dp, bottom = 10.dp)) {
            Column(Modifier.weight(1f)) {
                Text("Видео", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold, color = Color.White)
                Text("\${videos.size} файлов на устройстве", color = Muted, style = MaterialTheme.typography.bodySmall)
            }
            IconButton(onClick = { onGrid(true) }) { Icon(Icons.Default.GridView, "Плитки", tint = if (grid) MaterialTheme.colorScheme.primary else Muted) }
            IconButton(onClick = { onGrid(false) }) { Icon(Icons.Default.ViewList, "Список", tint = if (!grid) MaterialTheme.colorScheme.primary else Muted) }
        }
        OutlinedTextField(
            value = query, onValueChange = onQuery, modifier = Modifier.fillMaxWidth(),
            placeholder = { Text("Поиск видео") }, leadingIcon = { Icon(Icons.Default.Search, null) },
            singleLine = true, shape = RoundedCornerShape(16.dp),
            colors = OutlinedTextFieldDefaults.colors(unfocusedBorderColor = SurfaceDark, focusedBorderColor = MaterialTheme.colorScheme.primary)
        )
        Spacer(Modifier.height(12.dp))
        Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            listOf("Все видео", "Папки", "Недавние", "Продолжить").forEach { tab ->
                FilterChip(selected = libraryTab == tab, onClick = { libraryTab = tab; if (tab == "Папки") selectedFolder = null }, label = { Text(tab) },
                    leadingIcon = { Icon(when (tab) { "Папки" -> Icons.Default.Folder; "Недавние" -> Icons.Default.History; else -> Icons.Default.VideoLibrary }, null, modifier = Modifier.size(18.dp)) })
            }
        }
        if (selectedFolder != null && libraryTab != "Папки") {
            TextButton(onClick = { selectedFolder = null }) {
                Icon(Icons.Default.FolderOpen, null, modifier = Modifier.size(16.dp))
                Spacer(Modifier.width(6.dp))
                Text("Папка: $selectedFolder  ×")
            }
        }
        if (videos.isEmpty()) {
            EmptyLibrary(onOnline)
        } else if (libraryTab == "Папки") {
            if (folders.isEmpty()) {
                Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { Text("Папки не найдены", color = Muted) }
            } else {
                LazyColumn(contentPadding = PaddingValues(top = 8.dp, bottom = 18.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                    items(folders, key = { it }) { folder ->
                        val count = videos.count { it.folder == folder }
                        Card(modifier = Modifier.fillMaxWidth().clickable { selectedFolder = folder; libraryTab = "Все видео" },
                            colors = CardDefaults.cardColors(containerColor = SurfaceDark), shape = RoundedCornerShape(16.dp)) {
                            Row(Modifier.fillMaxWidth().padding(15.dp), verticalAlignment = Alignment.CenterVertically) {
                                val folderIconIndex = folderPrefs.getInt("folder_icon:" + folder, 0).coerceIn(0, folderIcons.lastIndex)
                                Box(Modifier.size(48.dp).clip(RoundedCornerShape(13.dp)).background(MaterialTheme.colorScheme.primary.copy(alpha = .16f)), contentAlignment = Alignment.Center) {
                                    Icon(folderIcons[folderIconIndex], null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(27.dp))
                                }
                                Spacer(Modifier.width(13.dp))
                                Column(Modifier.weight(1f)) {
                                    Text(folder, color = Color.White, fontWeight = FontWeight.SemiBold, maxLines = 1)
                                    Text("$count видео", color = Muted, style = MaterialTheme.typography.bodySmall)
                                }
                                IconButton(onClick = { editingFolder = folder }) { Icon(Icons.Default.Edit, "Изменить значок папки", tint = Muted) }
                                Icon(Icons.Default.ChevronRight, null, tint = Muted)
                            }
                        }
                    }
                }
            }
        } else {
            val shown = if (libraryTab == "Недавние") filtered.take(20) else filtered
            Row(Modifier.fillMaxWidth().padding(top = 12.dp, bottom = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                Text(if (libraryTab == "Недавние") "Недавно добавленные" else "Все файлы", color = Color.White, fontWeight = FontWeight.SemiBold)
                Spacer(Modifier.weight(1f))
                Text("\${shown.size}", color = Muted, style = MaterialTheme.typography.labelMedium)
            }
            if (shown.isEmpty()) {
                Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { Text("Ничего не найдено", color = Muted) }
            } else if (grid) {
                LazyVerticalGrid(columns = GridCells.Adaptive(150.dp), contentPadding = PaddingValues(bottom = 16.dp, top = 4.dp),
                    horizontalArrangement = Arrangement.spacedBy(10.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    items(shown, key = { it.uri.toString() }) { video -> VideoTile(video, video.uri.toString() in favorites, { onFavorite(video.uri.toString()) }) { onPlay(video) } }
                }
            } else {
                LazyColumn(contentPadding = PaddingValues(bottom = 16.dp, top = 4.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(shown, key = { it.uri.toString() }) { video -> VideoRow(video, video.uri.toString() in favorites, { onFavorite(video.uri.toString()) }) { onPlay(video) } }
                }
            }
        }
    }
}'''

tile = r'''@Composable private fun VideoTile(video: VideoFile, favorite: Boolean, onFavorite: () -> Unit, onClick: () -> Unit) {
    Column(Modifier.clip(RoundedCornerShape(16.dp)).background(SurfaceDark).clickable(onClick = onClick).padding(9.dp)) {
        Box(Modifier.fillMaxWidth().height(104.dp).clip(RoundedCornerShape(11.dp)).background(Color(0xFF303541)), contentAlignment = Alignment.Center) {
            Icon(Icons.Default.PlayCircle, null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(43.dp))
            Box(Modifier.align(Alignment.BottomStart).padding(6.dp).clip(RoundedCornerShape(5.dp)).background(Color.Black.copy(alpha = .72f)).padding(horizontal = 6.dp, vertical = 3.dp)) {
                Text(formatDuration(video.duration), color = Color.White, style = MaterialTheme.typography.labelSmall)
            }
            IconButton(onClick = onFavorite, modifier = Modifier.align(Alignment.TopEnd).size(34.dp)) {
                Icon(if (favorite) Icons.Default.Favorite else Icons.Default.FavoriteBorder, "Избранное", tint = if (favorite) MaterialTheme.colorScheme.primary else Color.White)
            }
        }
        Spacer(Modifier.height(8.dp))
        Text(video.name, color = Color.White, fontWeight = FontWeight.Medium, maxLines = 2, style = MaterialTheme.typography.bodyMedium)
        Text("\${video.folder} • \${formatSize(video.size)}", color = Muted, maxLines = 1, style = MaterialTheme.typography.labelSmall)
    }
}'''

row = r'''@Composable private fun VideoRow(video: VideoFile, favorite: Boolean, onFavorite: () -> Unit, onClick: () -> Unit) {
    Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(SurfaceDark).clickable(onClick = onClick).padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.size(66.dp).clip(RoundedCornerShape(10.dp)).background(Color(0xFF303541)), contentAlignment = Alignment.Center) {
            Icon(Icons.Default.PlayArrow, null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(32.dp))
            Text(formatDuration(video.duration), color = Color.White, style = MaterialTheme.typography.labelSmall, modifier = Modifier.align(Alignment.BottomCenter).padding(bottom = 3.dp))
        }
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            Text(video.name, color = Color.White, maxLines = 2, fontWeight = FontWeight.Medium)
            Text(video.folder, color = Muted, style = MaterialTheme.typography.labelSmall, maxLines = 1)
            Text("\${formatSize(video.size)} • \${formatDuration(video.duration)}", color = Muted, style = MaterialTheme.typography.labelSmall)
        }
        IconButton(onClick = onFavorite) {
            Icon(if (favorite) Icons.Default.Favorite else Icons.Default.FavoriteBorder, null, tint = if (favorite) MaterialTheme.colorScheme.primary else Muted)
        }
    }
}'''

replace_function("LibraryScreen", library)
replace_function("VideoTile", tile)
replace_function("VideoRow", row)

helper = r'''
private fun formatDuration(milliseconds: Long): String {
    val total = (milliseconds / 1000L).coerceAtLeast(0L)
    val hours = total / 3600L
    val minutes = (total % 3600L) / 60L
    val seconds = total % 60L
    return if (hours > 0L) "%d:%02d:%02d".format(hours, minutes, seconds) else "%d:%02d".format(minutes, seconds)
}

private fun formatSize(bytes: Long): String {
    val value = bytes.coerceAtLeast(0L).toDouble()
    return when {
        value >= 1024.0 * 1024.0 * 1024.0 -> "%.1f ГБ".format(value / (1024.0 * 1024.0 * 1024.0))
        value >= 1024.0 * 1024.0 -> "%.1f МБ".format(value / (1024.0 * 1024.0))
        value >= 1024.0 -> "%.0f КБ".format(value / 1024.0)
        else -> "$bytes Б"
    }
}
'''
if "private fun formatDuration(" not in source:
    marker = "private fun loadVideos(context: Context): List<VideoFile> {"
    if marker not in source: raise SystemExit("loadVideos insertion point missing")
    source = source.replace(marker, helper + "\n" + marker, 1)

p.write_text(source, encoding="utf-8")
print("XPlayer-style library redesign applied:", p)


# Full app chrome redesign: XPlayer-inspired header and five-section navigation.
source = p.read_text(encoding="utf-8")
def replace_composable(name, replacement):
    global source
    pos = source.find(f"private fun {name}(")
    if pos < 0: raise SystemExit(f"Composable {name} not found")
    start = source.rfind("@Composable", 0, pos)
    brace = source.find("{", pos)
    depth = 0
    end = None
    for i in range(brace, len(source)):
        if source[i] == "{": depth += 1
        elif source[i] == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    if start < 0 or end is None: raise SystemExit(f"Could not locate {name}")
    source = source[:start] + replacement + source[end:]

top_bar = r'''@Composable private fun TopBar() {
    Row(Modifier.fillMaxWidth().padding(start = 16.dp, end = 12.dp, top = 12.dp, bottom = 10.dp), verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.size(42.dp).clip(RoundedCornerShape(14.dp)).background(MaterialTheme.colorScheme.primary.copy(alpha = .20f)), contentAlignment = Alignment.Center) {
            Icon(Icons.Default.PlayCircleFilled, null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(29.dp))
        }
        Spacer(Modifier.width(11.dp))
        Column(Modifier.weight(1f)) {
            Text("AnixPlayer", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold, color = Color.White)
            Text("ВИДЕО • МУЗЫКА • МЕДИА", style = MaterialTheme.typography.labelSmall, color = Muted)
        }
        Row(Modifier.clip(RoundedCornerShape(50)).background(SurfaceDark).padding(horizontal = 11.dp, vertical = 7.dp), verticalAlignment = Alignment.CenterVertically) {
            Icon(Icons.Default.FolderOpen, null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(16.dp))
            Spacer(Modifier.width(5.dp))
            Text("Медиатека", color = Color.White, style = MaterialTheme.typography.labelMedium)
        }
    }
}'''
nav_bar = r'''@Composable private fun NavigationBar(page: Page, onSelect: (Page) -> Unit) {
    NavigationBar(containerColor = Color(0xE6121B2B), tonalElevation = 0.dp) {
        listOf(
            Triple(Page.Library, "Видео", Icons.Default.VideoLibrary),
            Triple(Page.Music, "Музыка", Icons.Default.MusicNote),
            Triple(Page.Online, "Онлайн", Icons.Default.Language),
            Triple(Page.Favorites, "Избранное", Icons.Default.Favorite),
            Triple(Page.Settings, "Настройки", Icons.Default.Settings)
        ).forEach { (p, label, icon) ->
            NavigationBarItem(selected = page == p, onClick = { onSelect(p) },
                icon = { Icon(icon, null) }, label = { Text(label, maxLines = 1) },
                colors = NavigationBarItemDefaults.colors(
                    selectedIconColor = MaterialTheme.colorScheme.primary,
                    selectedTextColor = MaterialTheme.colorScheme.primary,
                    indicatorColor = MaterialTheme.colorScheme.primary.copy(alpha = .16f),
                    unselectedIconColor = Muted, unselectedTextColor = Muted
                ))
        }
    }
}'''
replace_composable("TopBar", top_bar)
replace_composable("NavigationBar", nav_bar)
p.write_text(source, encoding="utf-8")
print("Redesigned app header and five-tab navigation:", p)
