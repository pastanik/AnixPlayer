import os
from pathlib import Path

project = Path(os.environ["PROJECT_DIR"])
kt = next(project.rglob("MainActivity.kt"))
source = kt.read_text(encoding="utf-8")

def add_import(value):
    global source
    if value not in source:
        package_end = source.find(chr(10), source.find("package "))
        source = source[:package_end + 1] + value + chr(10) + source[package_end + 1:]

add_import("import androidx.media3.common.MimeTypes")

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
        if source[i] == "{": depth += 1
        elif source[i] == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    if start < 0 or end is None:
        raise SystemExit("Could not locate composable body: " + name)
    source = source[:start] + replacement + source[end:]

video_screen = r'''@Composable private fun VideoScreen(video: VideoFile, nextVideo: VideoFile?, onPlayNext: (VideoFile) -> Unit, onBack: () -> Unit) {
    val context = LocalContext.current
    val prefs = remember { context.getSharedPreferences("anix_settings", Context.MODE_PRIVATE) }
    var subtitleUri by remember(video.uri) {
        mutableStateOf(prefs.getString("external_subtitle:" + video.uri.toString(), null)?.let { Uri.parse(it) })
    }
    val subtitlePicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            runCatching {
                context.contentResolver.takePersistableUriPermission(uri, android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION)
            }
            subtitleUri = uri
            prefs.edit().putString("external_subtitle:" + video.uri.toString(), uri.toString()).apply()
        }
    }
    var showInfo by remember(video.uri) { mutableStateOf(false) }
    var infoText by remember(video.uri) { mutableStateOf("Загрузка информации…") }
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
                        val rotation = retriever.extractMetadata(MediaMetadataRetriever.METADATA_KEY_VIDEO_ROTATION)
                        buildString {
                            append("Файл: ").append(video.name).append("\\n")
                            append("Папка: ").append(video.folder).append("\\n")
                            append("Длительность: ").append(duration?.let { formatDuration(it) } ?: formatDuration(video.duration)).append("\\n")
                            append("Разрешение: ").append(if (width != null && height != null) width + " × " + height else "не определено").append("\\n")
                            append("Формат: ").append(mime ?: "не определён").append("\\n")
                            append("Битрейт: ").append(bitrate?.let { "%.2f Мбит/с".format(it / 1_000_000.0) } ?: "не определён").append("\\n")
                            if (rotation != null && rotation != "0") append("Поворот: ").append(rotation).append("°\\n")
                            append("Размер файла: ").append(formatSize(video.size))
                        }
                    } finally { retriever.release() }
                }.getOrElse { "Не удалось прочитать метаданные этого файла." }
            }
        }
    }
    Column(Modifier.fillMaxSize().background(Color.Black)) {
        Row(Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
            IconButton(onClick = onBack) { Icon(Icons.Default.ArrowBack, null, tint = Color.White) }
            Text(video.name, color = Color.White, maxLines = 1, modifier = Modifier.weight(1f))
            IconButton(onClick = { showInfo = true }) { Icon(Icons.Default.Info, "Информация о видео", tint = Color.White) }
        }
        ExoVideo(video.uri.toString(), Modifier.fillMaxWidth().weight(1f), subtitleUri = subtitleUri, onPickSubtitle = { subtitlePicker.launch(arrayOf("application/x-subrip", "text/vtt", "text/plain", "application/octet-stream", "*/*")) }, onEnded = { if (nextVideo != null) onPlayNext(nextVideo) })
        if (nextVideo != null) TextButton(onClick = { onPlayNext(nextVideo) }, modifier = Modifier.align(Alignment.End)) { Text("Следующая серия: " + nextVideo.name) }
    }
    if (showInfo) {
        AlertDialog(onDismissRequest = { showInfo = false }, title = { Text("Информация о видео") },
            text = { Text(infoText) }, confirmButton = { TextButton(onClick = { showInfo = false }) { Text("Закрыть") } })
    }
}'''

replace_composable("VideoScreen", video_screen)

old_signature = '@Composable private fun ExoVideo(url: String, modifier: Modifier = Modifier, onEnded: () -> Unit = {}) {'
new_signature = '@Composable private fun ExoVideo(url: String, modifier: Modifier = Modifier, onEnded: () -> Unit = {}, subtitleUri: Uri? = null, onPickSubtitle: () -> Unit = {}) {'
if old_signature not in source:
    if "subtitleUri: Uri? = null, onPickSubtitle" not in source:
        raise SystemExit("Unexpected ExoVideo signature")
else:
    source = source.replace(old_signature, new_signature, 1)

player_anchor = '''    var speed by remember(url) { mutableFloatStateOf(prefs.getFloat("speed:" + url, 1f)) }'''
effect = r'''    LaunchedEffect(player, subtitleUri) {
        if (subtitleUri != null) {
            val position = player.currentPosition
            val wasPlaying = player.playWhenReady
            val path = subtitleUri.toString().substringBefore('?')
            val mime = if (path.endsWith(".vtt", true)) MimeTypes.TEXT_VTT else MimeTypes.APPLICATION_SUBRIP
            val configuration = MediaItem.SubtitleConfiguration.Builder(subtitleUri)
                .setMimeType(mime)
                .setLanguage("und")
                .setSelectionFlags(C.SELECTION_FLAG_DEFAULT)
                .build()
            val item = MediaItem.Builder()
                .setUri(Uri.parse(url))
                .setSubtitleConfigurations(listOf(configuration))
                .build()
            player.setMediaItem(item, position)
            player.prepare()
            player.playWhenReady = wasPlaying
        }
    }
'''
if "LaunchedEffect(player, subtitleUri)" not in source:
    if player_anchor not in source: raise SystemExit("Player state anchor missing")
    source = source.replace(player_anchor, effect + player_anchor, 1)

controls_anchor = '''        Column(Modifier.fillMaxWidth().background(Color(0xFF15171D)).padding(horizontal = 10.dp, vertical = 8.dp)) {'''
controls_add = controls_anchor + r'''
            OutlinedButton(onClick = onPickSubtitle, modifier = Modifier.fillMaxWidth().padding(bottom = 6.dp)) {
                Icon(Icons.Default.Subtitles, null)
                Spacer(Modifier.width(7.dp))
                Text(if (subtitleUri == null) "Загрузить внешние субтитры (SRT/VTT)" else "Заменить внешние субтитры")
            }'''
if "Загрузить внешние субтитры (SRT/VTT)" not in source:
    if controls_anchor not in source: raise SystemExit("Player controls anchor missing")
    source = source.replace(controls_anchor, controls_add, 1)

kt.write_text(source, encoding="utf-8")
print("Added external SRT/VTT subtitle picker with persisted URI permission and per-video selection.")
