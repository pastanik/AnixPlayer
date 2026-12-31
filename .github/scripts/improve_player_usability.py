import os
import re
from pathlib import Path

project = Path(os.environ["PROJECT_DIR"])
matches = list(project.rglob("MainActivity.kt"))
if not matches:
    raise SystemExit("MainActivity.kt not found")
kt = matches[0]
source = kt.read_text(encoding="utf-8")

def add_import(value):
    global source
    if value not in source:
        package_end = source.find("\n", source.find("package "))
        if package_end < 0:
            raise SystemExit("Kotlin package declaration missing")
        source = source[:package_end + 1] + value + "\n" + source[package_end + 1:]

for imp in [
    "import android.content.pm.ActivityInfo",
    "import androidx.core.view.WindowInsetsCompat",
    "import androidx.core.view.WindowInsetsControllerCompat",
    "import androidx.compose.foundation.shape.CircleShape",
    "import androidx.compose.foundation.verticalScroll",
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

video_screen = r'''@Composable private fun VideoScreen(video: VideoFile, nextVideo: VideoFile?, queue: List<VideoFile>, onPlayNext: (VideoFile) -> Unit, onBack: () -> Unit) {
    val context = LocalContext.current
    val activity = context as? Activity
    var fullScreen by remember(video.uri) { mutableStateOf(false) }
    val prefs = remember { context.getSharedPreferences("anix_settings", Context.MODE_PRIVATE) }
    val posterPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            runCatching { context.contentResolver.takePersistableUriPermission(uri, android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION) }
            prefs.edit().putString("poster:" + video.uri.toString(), uri.toString()).apply()
        }
    }
    var externalSubtitleUri by remember(video.uri) {
        mutableStateOf(prefs.getString("external_subtitle:" + video.uri.toString(), null)?.let { Uri.parse(it) })
    }
    val externalSubtitlePicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            runCatching { context.contentResolver.takePersistableUriPermission(uri, android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION) }
            externalSubtitleUri = uri
            prefs.edit().putString("external_subtitle:" + video.uri.toString(), uri.toString()).apply()
        }
    }
    var showInfo by remember(video.uri) { mutableStateOf(false) }
    var infoText by remember(video.uri) { mutableStateOf("Загрузка информации…") }
    var showQueue by remember(video.uri) { mutableStateOf(false) }

    DisposableEffect(fullScreen, activity) {
        val oldOrientation = activity?.requestedOrientation
        val controller = activity?.let { WindowInsetsControllerCompat(it.window, it.window.decorView) }
        if (fullScreen && activity != null) {
            activity.requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
            controller?.systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
            controller?.hide(WindowInsetsCompat.Type.systemBars())
        } else {
            controller?.show(WindowInsetsCompat.Type.systemBars())
        }
        onDispose {
            if (activity != null) {
                activity.requestedOrientation = oldOrientation ?: ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED
                controller?.show(WindowInsetsCompat.Type.systemBars())
            }
        }
    }

    LaunchedEffect(showInfo, video.uri) {
        if (showInfo) {
            infoText = withContext(Dispatchers.IO) {
                runCatching {
                    val retriever = MediaMetadataRetriever()
                    try {
                        retriever.setDataSource(context, video.uri)
                        val duration = retriever.extractMetadata(MediaMetadataRetriever.METADATA_KEY_DURATION)?.toLongOrNull()
                        val width = retriever.extractMetadata(MediaMetadataRetriever.METADATA_KEY_VIDEO_WIDTH)
                        val height = retriever.extractMetadata(MediaMetadataRetriever.METADATA_KEY_VIDEO_HEIGHT)
                        val bitrate = retriever.extractMetadata(MediaMetadataRetriever.METADATA_KEY_BITRATE)?.toLongOrNull()
                        val mime = retriever.extractMetadata(MediaMetadataRetriever.METADATA_KEY_MIMETYPE)
                        buildString {
                            append("Файл: ").append(video.name).append("\n")
                            append("Папка: ").append(video.folder).append("\n")
                            append("Длительность: ").append(duration?.let { formatDuration(it) } ?: formatDuration(video.duration)).append("\n")
                            append("Разрешение: ").append(if (width != null && height != null) width + " × " + height else "не определено").append("\n")
                            append("Формат: ").append(mime ?: "не определён").append("\n")
                            append("Битрейт: ").append(bitrate?.let { "%.2f Мбит/с".format(it / 1_000_000.0) } ?: "не определён").append("\n")
                            append("Размер файла: ").append(formatSize(video.size))
                        }
                    } finally {
                        retriever.release()
                    }
                }.getOrElse { "Не удалось прочитать метаданные этого файла." }
            }
        }
    }

    Box(Modifier.fillMaxSize().background(Color.Black)) {
        Column(Modifier.fillMaxSize()) {
            if (!fullScreen) {
                Row(Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
                    IconButton(onClick = onBack) { Icon(Icons.Default.ArrowBack, null, tint = Color.White) }
                    Text(video.name, color = Color.White, maxLines = 1, modifier = Modifier.weight(1f))
                    IconButton(onClick = { posterPicker.launch(arrayOf("image/*")) }) { Icon(Icons.Default.Image, "Выбрать постер", tint = Color.White) }
                    IconButton(onClick = { showInfo = true }) { Icon(Icons.Default.Info, "Информация о видео", tint = Color.White) }
                    Box {
                        IconButton(onClick = { showQueue = true }) { Icon(Icons.Default.QueueMusic, "Очередь воспроизведения", tint = Color.White) }
                        DropdownMenu(expanded = showQueue, onDismissRequest = { showQueue = false }) {
                            Text("Очередь воспроизведения", modifier = Modifier.padding(horizontal = 16.dp, vertical = 8.dp), fontWeight = FontWeight.SemiBold)
                            queue.forEach { item ->
                                DropdownMenuItem(
                                    text = { Text(item.name, maxLines = 1) },
                                    onClick = { showQueue = false; if (item.uri != video.uri) onPlayNext(item) },
                                    leadingIcon = { Icon(if (item.uri == video.uri) Icons.Default.PlayArrow else Icons.Default.VideoLibrary, null) }
                                )
                            }
                        }
                    }
                    IconButton(onClick = { fullScreen = true }) { Icon(Icons.Default.Fullscreen, "На весь экран", tint = Color.White) }
                }
            }
            ExoVideo(video.uri.toString(), Modifier.fillMaxWidth().weight(1f), onEnded = { if (nextVideo != null) onPlayNext(nextVideo) }, subtitleUri = externalSubtitleUri, onPickSubtitle = { externalSubtitlePicker.launch(arrayOf("application/x-subrip", "text/vtt", "text/plain", "application/octet-stream", "*/*")) }, fullScreen = fullScreen)
            if (!fullScreen && nextVideo != null) {
                TextButton(onClick = { onPlayNext(nextVideo) }, modifier = Modifier.align(Alignment.End)) {
                    Text("Следующая серия: " + nextVideo.name)
                }
            }
        }
        if (fullScreen) {
            IconButton(
                onClick = { fullScreen = false },
                modifier = Modifier.align(Alignment.TopEnd).padding(10.dp).background(Color.Black.copy(alpha = .55f), CircleShape)
            ) { Icon(Icons.Default.FullscreenExit, "Выйти из полноэкранного режима", tint = Color.White) }
        }
        if (showInfo) {
            AlertDialog(
                onDismissRequest = { showInfo = false },
                title = { Text("Информация о видео") },
                text = { Text(infoText) },
                confirmButton = { TextButton(onClick = { showInfo = false }) { Text("Закрыть") } }
            )
        }
    }
}'''

replace_composable("VideoScreen", video_screen)

# Add the full-screen flag to the existing player; website playback keeps the default false.
match = re.search(r'private fun ExoVideo\([^\n]*\) \{', source)
if not match:
    raise SystemExit("ExoVideo declaration not found")
signature = match.group(0)
if "fullScreen: Boolean" not in signature:
    updated_signature = signature[:-2] + ", fullScreen: Boolean = false) {"
    source = source[:match.start()] + updated_signature + source[match.end():]


# In full-screen mode, give the video the entire available area and hide the extra tool rows.
anchor = '        Column(Modifier.fillMaxWidth().background(Color(0xFF15171D)).padding(horizontal = 10.dp, vertical = 8.dp)) {'
if anchor not in source:
    raise SystemExit("Player tools panel anchor missing")
start = source.index(anchor)
brace = source.index("{", start)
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
if end is None:
    raise SystemExit("Could not locate player tools panel")
source = source[:start] + '        if (!fullScreen) {\n' + source[start:end] + '\n        }' + source[end:]

# Settings had all the controls, but the page did not scroll, hiding wallpaper and icon choices below the fold.
settings_anchor = '@Composable private fun SettingsScreen'
pos = source.find(settings_anchor)
if pos < 0:
    raise SystemExit("SettingsScreen not found")
col = source.find('Column(Modifier.fillMaxSize().padding(18.dp))', pos)
if col < 0:
    raise SystemExit("SettingsScreen root column not found")
source = source[:col] + 'Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(18.dp))' + source[col + len('Column(Modifier.fillMaxSize().padding(18.dp))'):]

kt.write_text(source, encoding="utf-8")
print("Added landscape immersive full-screen playback with an exit control and made all settings, wallpaper and launcher icon choices scroll-accessible.")
