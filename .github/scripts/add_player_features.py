import os
import re
import xml.etree.ElementTree as ET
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
    "import android.app.Activity",
    "import android.app.PictureInPictureParams",
    "import android.graphics.Bitmap",
    "import android.os.Build",
    "import android.util.Rational",
    "import android.util.Size",
    "import androidx.compose.foundation.Image",
    "import androidx.compose.ui.graphics.asImageBitmap",
    "import androidx.media3.common.C",
    "import kotlinx.coroutines.delay",
]:
    add_import(imp)

def replace_composable(name, replacement):
    global source
    pos = source.find("private fun " + name + "(")
    if pos < 0:
        raise SystemExit("Composable not found: " + name)
    start = source.rfind("@Composable", 0, pos)
    brace = source.find("{", pos)
    depth = 0
    end = None
    for i in range(brace, len(source)):
        if source[i] == "{":
            depth += 1
        elif source[i] == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    if start < 0 or end is None:
        raise SystemExit("Could not locate composable body: " + name)
    source = source[:start] + replacement + source[end:]

video_screen = r'''@Composable private fun VideoScreen(video: VideoFile, onBack: () -> Unit) {
    Column(Modifier.fillMaxSize().background(Color.Black)) {
        Row(Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
            IconButton(onClick = onBack) { Icon(Icons.Default.ArrowBack, null, tint = Color.White) }
            Text(video.name, color = Color.White, maxLines = 1, modifier = Modifier.weight(1f))
        }
        ExoVideo(video.uri.toString(), Modifier.fillMaxWidth().weight(1f))
    }
}'''

exo_video = r'''@Composable private fun ExoVideo(url: String, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val prefs = remember { context.getSharedPreferences("anix_settings", Context.MODE_PRIVATE) }
    val player = remember(url) {
        ExoPlayer.Builder(context).build().apply {
            setMediaItem(MediaItem.fromUri(Uri.parse(url)))
            val savedPosition = prefs.getLong("position:" + url, 0L)
            if (savedPosition > 0L) seekTo(savedPosition)
            prepare()
            playWhenReady = true
        }
    }
    var speed by remember { mutableFloatStateOf(1f) }
    var sleepMinutes by remember { mutableIntStateOf(0) }
    var showSleepMenu by remember { mutableStateOf(false) }
    var subtitlesOff by remember { mutableStateOf(false) }
    var audioLanguageIndex by remember { mutableIntStateOf(0) }
    var showAudioMenu by remember { mutableStateOf(false) }
    var aspectIndex by remember { mutableIntStateOf(0) }
    var bookmark by remember { mutableLongStateOf(prefs.getLong("bookmark:" + url, -1L)) }
    val aspectModes = listOf(PlayerView.RESIZE_MODE_FIT, PlayerView.RESIZE_MODE_ZOOM, PlayerView.RESIZE_MODE_FILL)
    val aspectNames = listOf("Вписать", "Заполнить", "Растянуть")
    val audioLanguages = listOf("jpn", "eng", "rus")
    val audioNames = listOf("Японский", "Английский", "Русский")
    val activity = context as? Activity

    LaunchedEffect(sleepMinutes) {
        if (sleepMinutes > 0) {
            delay(sleepMinutes * 60_000L)
            player.pause()
            sleepMinutes = 0
        }
    }

    DisposableEffect(player, url) {
        onDispose {
            if (player.currentPosition > 0L) {
                prefs.edit().putLong("position:" + url, player.currentPosition).apply()
            }
            player.release()
        }
    }

    Column(modifier.background(Color.Black)) {
        AndroidView(
            factory = { ctx -> PlayerView(ctx).apply {
                this.player = player
                useController = true
                resizeMode = aspectModes[aspectIndex]
            } },
            update = {
                it.player = player
                it.resizeMode = aspectModes[aspectIndex]
            },
            modifier = Modifier.fillMaxWidth().weight(1f)
        )
        Column(Modifier.fillMaxWidth().background(Color(0xFF15171D)).padding(horizontal = 10.dp, vertical = 8.dp)) {
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
                OutlinedButton(onClick = {
                    speed = when (speed) { 0.75f -> 1f; 1f -> 1.25f; 1.25f -> 1.5f; 1.5f -> 2f; else -> 0.75f }
                    player.setPlaybackSpeed(speed)
                }, modifier = Modifier.weight(1f), contentPadding = PaddingValues(horizontal = 5.dp, vertical = 7.dp)) {
                    Text(speed.toString() + "×", maxLines = 1)
                }
                OutlinedButton(onClick = {
                    aspectIndex = (aspectIndex + 1) % aspectModes.size
                }, modifier = Modifier.weight(1f), contentPadding = PaddingValues(horizontal = 5.dp, vertical = 7.dp)) {
                    Text(aspectNames[aspectIndex], maxLines = 1)
                }
                OutlinedButton(onClick = {
                    subtitlesOff = !subtitlesOff
                    player.trackSelectionParameters = player.trackSelectionParameters.buildUpon()
                        .setTrackTypeDisabled(C.TRACK_TYPE_TEXT, subtitlesOff).build()
                }, modifier = Modifier.weight(1f), contentPadding = PaddingValues(horizontal = 5.dp, vertical = 7.dp)) {
                    Text(if (subtitlesOff) "Субтитры выкл." else "Субтитры", maxLines = 1)
                }
            }
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.weight(1f)) {
                    OutlinedButton(onClick = { showSleepMenu = true }, modifier = Modifier.fillMaxWidth(), contentPadding = PaddingValues(horizontal = 5.dp, vertical = 7.dp)) {
                        Text(if (sleepMinutes == 0) "Таймер сна" else "Сон: " + sleepMinutes + " мин", maxLines = 1)
                    }
                    DropdownMenu(expanded = showSleepMenu, onDismissRequest = { showSleepMenu = false }) {
                        listOf(0, 15, 30, 45, 60).forEach { minutes ->
                            DropdownMenuItem(text = { Text(if (minutes == 0) "Выключить таймер" else minutes.toString() + " минут") }, onClick = {
                                sleepMinutes = minutes
                                showSleepMenu = false
                            })
                        }
                    }
                }
                OutlinedButton(onClick = {
                    bookmark = player.currentPosition
                    prefs.edit().putLong("bookmark:" + url, bookmark).apply()
                }, modifier = Modifier.weight(1f), contentPadding = PaddingValues(horizontal = 5.dp, vertical = 7.dp)) {
                    Text("Закладка", maxLines = 1)
                }
                OutlinedButton(onClick = {
                    if (bookmark >= 0L) player.seekTo(bookmark)
                }, modifier = Modifier.weight(1f), enabled = bookmark >= 0L, contentPadding = PaddingValues(horizontal = 5.dp, vertical = 7.dp)) {
                    Text("К закладке", maxLines = 1)
                }
            }
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.weight(1f)) {
                    OutlinedButton(onClick = { showAudioMenu = true }, modifier = Modifier.fillMaxWidth(), contentPadding = PaddingValues(horizontal = 5.dp, vertical = 7.dp)) {
                        Text("Аудио: " + audioNames[audioLanguageIndex], maxLines = 1)
                    }
                    DropdownMenu(expanded = showAudioMenu, onDismissRequest = { showAudioMenu = false }) {
                        audioLanguages.forEachIndexed { index, language ->
                            DropdownMenuItem(text = { Text(audioNames[index]) }, onClick = {
                                audioLanguageIndex = index
                                player.trackSelectionParameters = player.trackSelectionParameters.buildUpon()
                                    .setPreferredAudioLanguage(language).build()
                                showAudioMenu = false
                            })
                        }
                    }
                }
                OutlinedButton(onClick = {
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && activity != null) {
                        activity.enterPictureInPictureMode(
                            PictureInPictureParams.Builder().setAspectRatio(Rational(16, 9)).build()
                        )
                    }
                }, modifier = Modifier.weight(1f), contentPadding = PaddingValues(horizontal = 5.dp, vertical = 7.dp)) {
                    Text("PiP", maxLines = 1)
                }
            }
            Text("Позиция сохраняется автоматически. Закладка запоминает отдельный момент.", color = Muted, style = MaterialTheme.typography.labelSmall, modifier = Modifier.padding(top = 5.dp))
        }
    }
}'''

replace_composable("VideoScreen", video_screen)
replace_composable("ExoVideo", exo_video)

# Add actual video-frame thumbnails to the XPlayer-style library cards.
thumbnail = r'''@Composable private fun VideoThumbnail(video: VideoFile, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    var bitmap by remember(video.uri) { mutableStateOf<Bitmap?>(null) }
    LaunchedEffect(video.uri) {
        bitmap = withContext(Dispatchers.IO) {
            runCatching { context.contentResolver.loadThumbnail(video.uri, Size(480, 270), null) }.getOrNull()
        }
    }
    Box(modifier.background(Color(0xFF303541)), contentAlignment = Alignment.Center) {
        if (bitmap != null) {
            Image(bitmap!!.asImageBitmap(), contentDescription = video.name, modifier = Modifier.fillMaxSize(), contentScale = androidx.compose.ui.layout.ContentScale.Crop)
        } else {
            Icon(Icons.Default.PlayCircle, null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(43.dp))
        }
    }
}'''

if "private fun VideoThumbnail(" not in source:
    marker = "@Composable private fun VideoTile("
    if marker not in source:
        raise SystemExit("VideoTile insertion point missing")
    source = source.replace(marker, thumbnail + "\n\n" + marker, 1)

source = source.replace(
    'Icon(Icons.Default.PlayCircle, null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(43.dp))',
    'VideoThumbnail(video, Modifier.fillMaxSize())',
    1
)
source = source.replace(
    'Icon(Icons.Default.PlayArrow, null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(32.dp))',
    'VideoThumbnail(video, Modifier.fillMaxSize())',
    1
)

# Continue watching is derived from saved playback positions.
source = source.replace(
    'private fun LibraryScreen(videos: List<VideoFile>, grid: Boolean,',
    'private fun LibraryScreen(videos: List<VideoFile>, continueWatching: Set<String>, grid: Boolean,',
    1
)
source = source.replace(
    'Page.Library -> LibraryScreen(videos, isGrid,',
    'Page.Library -> LibraryScreen(videos, videos.filter { val p = prefs.getLong("position:" + it.uri.toString(), 0L); p > 0L && p < it.duration - 30000L }.map { it.uri.toString() }.toSet(), isGrid,',
    1
)
source = source.replace(
    'Page.Favorites -> LibraryScreen(videos.filter { it.uri.toString() in favorites }, isGrid,',
    'Page.Favorites -> LibraryScreen(videos.filter { it.uri.toString() in favorites }, videos.filter { val p = prefs.getLong("position:" + it.uri.toString(), 0L); p > 0L && p < it.duration - 30000L }.map { it.uri.toString() }.toSet(), isGrid,',
    1
)

source = source.replace(
    '    var libraryTab by remember { mutableStateOf("Все видео") }\n',
    '    var libraryTab by remember { mutableStateOf("Все видео") }\n    var libraryProfile by remember { mutableStateOf("Все") }\n',
    1
)
source = source.replace(
    '    val filtered = videos.filter { (selectedFolder == null || it.folder == selectedFolder) && (it.name.contains(query, true) || it.folder.contains(query, true)) }\n',
    '''    val filtered = videos.filter {
        val nameMatch = it.name.contains(query, true) || it.folder.contains(query, true)
        val episode = Regex("(?i)(s[0-9]{1,2}e[0-9]{1,2}|episode[ ._-]*[0-9]+|серия[ ._-]*[0-9]+)").containsMatchIn(it.name)
        val anime = episode || it.folder.contains("anime", true) || it.folder.contains("аниме", true)
        val profileMatch = libraryProfile == "Все" || (libraryProfile == "Аниме" && anime) || (libraryProfile == "Фильмы" && !anime)
        (selectedFolder == null || it.folder == selectedFolder) && nameMatch && profileMatch
    }
''',
    1
)
source = source.replace(
    'listOf("Все видео", "Папки", "Недавние").forEach { tab ->',
    'listOf("Все видео", "Папки", "Недавние", "Продолжить").forEach { tab ->',
    1
)
source = source.replace(
    '        if (selectedFolder != null && libraryTab != "Папки") {',
    '''        Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(top = 6.dp), horizontalArrangement = Arrangement.spacedBy(7.dp)) {
            listOf("Все", "Аниме", "Фильмы").forEach { profile ->
                FilterChip(selected = libraryProfile == profile, onClick = { libraryProfile = profile }, label = { Text(profile) })
            }
        }
        if (selectedFolder != null && libraryTab != "Папки") {''',
    1
)
source = source.replace(
    '            val shown = if (libraryTab == "Недавние") filtered.take(20) else filtered\n',
    '            val shown = when (libraryTab) { "Недавние" -> filtered.take(20); "Продолжить" -> filtered.filter { it.uri.toString() in continueWatching }; else -> filtered }\n',
    1
)
source = source.replace(
    'Text(if (libraryTab == "Недавние") "Недавно добавленные" else "Все файлы"',
    'Text(when (libraryTab) { "Недавние" -> "Недавно добавленные"; "Продолжить" -> "Продолжить просмотр"; else -> "Все файлы" }',
    1
)

kt.write_text(source, encoding="utf-8")

# Enable Android picture-in-picture for the main activity.
manifest = next(project.rglob("AndroidManifest.xml"))
android = "{http://schemas.android.com/apk/res/android}"
ET.register_namespace("android", "http://schemas.android.com/apk/res/android")
root = ET.parse(manifest).getroot()
app = root.find("application")
if app is None:
    raise SystemExit("Manifest application missing")
for activity in app.findall("activity"):
    name = activity.get(android + "name", "")
    if name.endswith("MainActivity"):
        activity.set(android + "supportsPictureInPicture", "true")
        current = activity.get(android + "configChanges", "")
        flags = set(current.split("|")) if current else set()
        flags.update(["screenSize", "smallestScreenSize", "screenLayout", "orientation"])
        activity.set(android + "configChanges", "|".join(sorted(flags)))
ET.indent(root, space="    ")
manifest.write_text('<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="unicode"), encoding="utf-8")

print("Added player speed, sleep timer, bookmarks, subtitle/audio preferences, aspect modes, PiP, resume list, anime/film filters and video-frame thumbnails.")
