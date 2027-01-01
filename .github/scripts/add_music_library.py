import os
from pathlib import Path

project = Path(os.environ["PROJECT_DIR"])
kt = next(project.rglob("MainActivity.kt"))
s = kt.read_text(encoding="utf-8")

def add_import(v):
    global s
    if v not in s:
        i = s.find("\n", s.find("package "))
        s = s[:i + 1] + v + "\n" + s[i + 1:]

for imp in [
    "import androidx.compose.ui.layout.ContentScale",
    "import kotlinx.coroutines.delay",
]:
    add_import(imp)

s = s.replace(
    "private data class VideoFile(val uri: Uri, val name: String, val folder: String, val duration: Long, val size: Long)",
    "private data class VideoFile(val uri: Uri, val name: String, val folder: String, val duration: Long, val size: Long)\nprivate data class AudioTrack(val uri: Uri, val title: String, val artist: String, val album: String, val duration: Long, val artUri: Uri?)",
    1
)
s = s.replace("private enum class Page { Library, Online, Favorites, Settings }",
              "private enum class Page { Library, Music, Online, Favorites, Settings }", 1)

anchor = '    var videos by remember { mutableStateOf(emptyList<VideoFile>()) }'
if anchor not in s: raise SystemExit("Video state not found")
if "var audioTracks by remember" not in s:
    s = s.replace(anchor, anchor + '\n    var audioTracks by remember { mutableStateOf(emptyList<AudioTrack>()) }\n    var selectedAudio by remember { mutableStateOf<AudioTrack?>(null) }', 1)

old = '''    val permissionLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) videos = loadVideos(context)
    }'''
new = '''    val audioPermission = if (android.os.Build.VERSION.SDK_INT >= 33) Manifest.permission.READ_MEDIA_AUDIO else Manifest.permission.READ_EXTERNAL_STORAGE
    val audioPermissionLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) audioTracks = loadAudio(context)
    }
    val permissionLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) {
            videos = loadVideos(context)
            if (android.os.Build.VERSION.SDK_INT < 33) audioTracks = loadAudio(context)
            else if (ContextCompat.checkSelfPermission(context, audioPermission) != PackageManager.PERMISSION_GRANTED) audioPermissionLauncher.launch(audioPermission)
        }
    }'''
if old not in s: raise SystemExit("Permission launcher not found")
s = s.replace(old, new, 1)

old = '''    LaunchedEffect(Unit) {
        if (ContextCompat.checkSelfPermission(context, permission) == PackageManager.PERMISSION_GRANTED) {
            videos = withContext(Dispatchers.IO) { loadVideos(context) }
        } else permissionLauncher.launch(permission)
    }'''
new = '''    LaunchedEffect(Unit) {
        if (ContextCompat.checkSelfPermission(context, permission) == PackageManager.PERMISSION_GRANTED) {
            videos = withContext(Dispatchers.IO) { loadVideos(context) }
            if (android.os.Build.VERSION.SDK_INT < 33) audioTracks = withContext(Dispatchers.IO) { loadAudio(context) }
            else if (ContextCompat.checkSelfPermission(context, audioPermission) == PackageManager.PERMISSION_GRANTED) audioTracks = withContext(Dispatchers.IO) { loadAudio(context) }
            else audioPermissionLauncher.launch(audioPermission)
        } else permissionLauncher.launch(permission)
    }'''
if old not in s: raise SystemExit("Initial permission effect not found")
s = s.replace(old, new, 1)

branch = "                if (selected != null) {\n                    VideoScreen"
if branch not in s: raise SystemExit("Video screen branch not found")
s = s.replace(branch, '''                if (selectedAudio != null) {
                    AudioPlayerScreen(selectedAudio!!, onBack = { selectedAudio = null })
                } else if (selected != null) {
                    VideoScreen''', 1)

anchor = "                        Page.Library -> LibraryScreen("
if anchor not in s: raise SystemExit("Library page branch not found")
s = s.replace(anchor, "                        Page.Music -> AudioLibraryScreen(audioTracks, query, { query = it }, { selectedAudio = it })\n" + anchor, 1)

old_nav = 'Triple(Page.Library, "Видео", Icons.Default.VideoLibrary), Triple(Page.Online, "Онлайн", Icons.Default.Language)'
if old_nav in s:
    s = s.replace(old_nav, 'Triple(Page.Library, "Видео", Icons.Default.VideoLibrary), Triple(Page.Music, "Музыка", Icons.Default.MusicNote), Triple(Page.Online, "Онлайн", Icons.Default.Language)', 1)
elif 'Triple(Page.Music, "Музыка", Icons.Default.MusicNote)' not in s:
    raise SystemExit("Navigation items not found")

marker = "private fun loadVideos(context: Context): List<VideoFile> {"
if marker not in s: raise SystemExit("loadVideos marker not found")

ui = r'''
@Composable
private fun AudioLibraryScreen(tracks: List<AudioTrack>, query: String, onQuery: (String) -> Unit, onPlay: (AudioTrack) -> Unit) {
    val filtered = remember(tracks, query) {
        tracks.filter { it.title.contains(query, true) || it.artist.contains(query, true) || it.album.contains(query, true) }
    }
    Column(Modifier.fillMaxSize().padding(horizontal = 16.dp)) {
        Row(Modifier.fillMaxWidth().padding(top = 4.dp, bottom = 10.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("Музыка", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold, color = Color.White)
                Text(tracks.size.toString() + " аудиозаписей", color = Muted, style = MaterialTheme.typography.bodySmall)
            }
            Icon(Icons.Default.Headphones, null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(28.dp))
        }
        OutlinedTextField(value = query, onValueChange = onQuery, modifier = Modifier.fillMaxWidth(),
            placeholder = { Text("Поиск по песням и исполнителям") },
            leadingIcon = { Icon(Icons.Default.Search, null) }, singleLine = true, shape = RoundedCornerShape(16.dp))
        if (filtered.isEmpty()) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Icon(Icons.Default.LibraryMusic, null, tint = Muted, modifier = Modifier.size(48.dp))
                    Spacer(Modifier.height(10.dp))
                    Text(if (tracks.isEmpty()) "Музыка не найдена" else "Ничего не найдено", color = Color.White, fontWeight = FontWeight.SemiBold)
                    Text(if (tracks.isEmpty()) "Разреши доступ к аудиофайлам, чтобы увидеть библиотеку." else "Попробуй изменить запрос.", color = Muted, style = MaterialTheme.typography.bodySmall)
                }
            }
        } else {
            LazyColumn(contentPadding = PaddingValues(top = 12.dp, bottom = 20.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(filtered, key = { it.uri.toString() }) { track ->
                    Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(15.dp)).background(SurfaceDark)
                        .clickable { onPlay(track) }.padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
                        if (track.artUri != null) {
                            AsyncImage(model = track.artUri, contentDescription = "Обложка " + track.album,
                                modifier = Modifier.size(58.dp).clip(RoundedCornerShape(10.dp)), contentScale = ContentScale.Crop)
                        } else {
                            Box(Modifier.size(58.dp).clip(RoundedCornerShape(10.dp)).background(MaterialTheme.colorScheme.primary.copy(alpha = .16f)), contentAlignment = Alignment.Center) {
                                Icon(Icons.Default.Album, null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(29.dp))
                            }
                        }
                        Spacer(Modifier.width(12.dp))
                        Column(Modifier.weight(1f)) {
                            Text(track.title, color = Color.White, fontWeight = FontWeight.SemiBold, maxLines = 1)
                            Text(track.artist, color = Muted, maxLines = 1, style = MaterialTheme.typography.bodySmall)
                            Text(track.album, color = Muted.copy(alpha = .8f), maxLines = 1, style = MaterialTheme.typography.labelSmall)
                        }
                        Text(formatDuration(track.duration), color = Muted, style = MaterialTheme.typography.labelSmall)
                    }
                }
            }
        }
    }
}

@Composable
private fun AudioPlayerScreen(track: AudioTrack, onBack: () -> Unit) {
    val context = LocalContext.current
    val player = remember(track.uri) {
        androidx.media3.exoplayer.ExoPlayer.Builder(context).build().apply {
            setMediaItem(androidx.media3.common.MediaItem.fromUri(track.uri))
            prepare()
            playWhenReady = true
        }
    }
    var position by remember(track.uri) { mutableFloatStateOf(0f) }
    var duration by remember(track.uri) { mutableFloatStateOf(track.duration.coerceAtLeast(1L).toFloat()) }
    var playing by remember(track.uri) { mutableStateOf(true) }
    LaunchedEffect(player) {
        while (true) {
            position = player.currentPosition.toFloat().coerceAtLeast(0f)
            duration = player.duration.takeIf { it > 0L }?.toFloat() ?: track.duration.coerceAtLeast(1L).toFloat()
            playing = player.isPlaying
            delay(500)
        }
    }
    DisposableEffect(player) { onDispose { player.release() } }
    Column(Modifier.fillMaxSize().background(Color(0xFF0B1020)).padding(20.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            IconButton(onClick = onBack) { Icon(Icons.Default.ArrowBack, "Назад", tint = Color.White) }
            Text("Сейчас играет", color = Color.White, fontWeight = FontWeight.SemiBold)
        }
        Spacer(Modifier.weight(1f))
        if (track.artUri != null) {
            AsyncImage(model = track.artUri, contentDescription = "Обложка " + track.album,
                modifier = Modifier.fillMaxWidth().aspectRatio(1f).clip(RoundedCornerShape(24.dp)), contentScale = ContentScale.Crop)
        } else {
            Box(Modifier.fillMaxWidth().aspectRatio(1f).clip(RoundedCornerShape(24.dp)).background(SurfaceDark), contentAlignment = Alignment.Center) {
                Icon(Icons.Default.Album, null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(100.dp))
            }
        }
        Spacer(Modifier.height(26.dp))
        Text(track.title, color = Color.White, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold, maxLines = 2)
        Text(track.artist, color = Muted, style = MaterialTheme.typography.bodyLarge, maxLines = 1)
        Spacer(Modifier.height(22.dp))
        Slider(value = position.coerceIn(0f, duration.coerceAtLeast(1f)),
            onValueChange = { position = it }, onValueChangeFinished = { player.seekTo(position.toLong()) },
            valueRange = 0f..duration.coerceAtLeast(1f))
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text(formatDuration(position.toLong()), color = Muted, style = MaterialTheme.typography.labelSmall)
            Text(formatDuration(duration.toLong()), color = Muted, style = MaterialTheme.typography.labelSmall)
        }
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(34.dp)) {
            IconButton(onClick = { player.seekTo((player.currentPosition - 10000L).coerceAtLeast(0L)) }) {
                Icon(Icons.Default.Replay10, "Назад на 10 секунд", tint = Color.White, modifier = Modifier.size(30.dp))
            }
            IconButton(onClick = { if (player.isPlaying) player.pause() else player.play(); playing = player.isPlaying }, modifier = Modifier.size(68.dp)) {
                Icon(if (playing) Icons.Default.PauseCircleFilled else Icons.Default.PlayCircleFilled, "Воспроизведение", tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(64.dp))
            }
            IconButton(onClick = { player.seekTo((player.currentPosition + 10000L).coerceAtMost(player.duration.coerceAtLeast(0L))) }) {
                Icon(Icons.Default.Forward10, "Вперёд на 10 секунд", tint = Color.White, modifier = Modifier.size(30.dp))
            }
        }
        Spacer(Modifier.weight(1f))
    }
}

private fun loadAudio(context: Context): List<AudioTrack> {
    val result = mutableListOf<AudioTrack>()
    val collection = MediaStore.Audio.Media.EXTERNAL_CONTENT_URI
    val projection = arrayOf(MediaStore.Audio.Media._ID, MediaStore.Audio.Media.TITLE, MediaStore.Audio.Media.ARTIST,
        MediaStore.Audio.Media.ALBUM, MediaStore.Audio.Media.DURATION, MediaStore.Audio.Media.ALBUM_ID, MediaStore.Audio.Media.IS_MUSIC)
    runCatching {
        context.contentResolver.query(collection, projection, MediaStore.Audio.Media.IS_MUSIC + " != 0", null,
            MediaStore.Audio.Media.TITLE + " COLLATE NOCASE ASC")?.use { cursor ->
            val idCol = cursor.getColumnIndexOrThrow(MediaStore.Audio.Media._ID)
            val titleCol = cursor.getColumnIndexOrThrow(MediaStore.Audio.Media.TITLE)
            val artistCol = cursor.getColumnIndexOrThrow(MediaStore.Audio.Media.ARTIST)
            val albumCol = cursor.getColumnIndexOrThrow(MediaStore.Audio.Media.ALBUM)
            val durationCol = cursor.getColumnIndexOrThrow(MediaStore.Audio.Media.DURATION)
            val albumIdCol = cursor.getColumnIndexOrThrow(MediaStore.Audio.Media.ALBUM_ID)
            while (cursor.moveToNext()) {
                val id = cursor.getLong(idCol)
                val albumId = cursor.getLong(albumIdCol)
                val art = if (albumId > 0L) ContentUris.withAppendedId(MediaStore.Audio.Albums.EXTERNAL_CONTENT_URI, albumId) else null
                result += AudioTrack(ContentUris.withAppendedId(collection, id),
                    cursor.getString(titleCol) ?: "Без названия",
                    cursor.getString(artistCol)?.takeUnless { it == "<unknown>" } ?: "Неизвестный исполнитель",
                    cursor.getString(albumCol) ?: "Без альбома", cursor.getLong(durationCol), art)
            }
        }
    }
    return result
}

'''
s = s.replace(marker, ui + marker, 1)
kt.write_text(s, encoding="utf-8")

manifest = next(project.rglob("AndroidManifest.xml"))
m = manifest.read_text(encoding="utf-8")
if "android.permission.READ_MEDIA_AUDIO" not in m:
    i = m.find("<application")
    if i < 0: raise SystemExit("Manifest application tag not found")
    m = m[:i] + '    <uses-permission android:name="android.permission.READ_MEDIA_AUDIO" />\n    ' + m[i:]
    manifest.write_text(m, encoding="utf-8")

print("Music library, album art, audio playback and permission integrated.")
