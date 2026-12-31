import os
from pathlib import Path

project = Path(os.environ["PROJECT_DIR"])
kt = next(project.rglob("MainActivity.kt"))
source = kt.read_text(encoding="utf-8")

def add_import(value):
    global source
    if value not in source:
        package = source.find("package ")
        if package < 0:
            raise SystemExit("Kotlin package declaration missing")
        end = source.find("\\n", package)
        if end < 0:
            raise SystemExit("Kotlin package line is malformed")
        source = source[:end + 1] + value + "\\n" + source[end + 1:]

add_import("import android.media.MediaMetadataRetriever")

# Add metadata UI to the existing player screen. Never replace VideoScreen:
# that screen owns playback controls, resume, PiP, bookmarks and episode flow.
signature = "@Composable private fun VideoScreen(video: VideoFile, nextVideo: VideoFile?, onPlayNext: (VideoFile) -> Unit, onBack: () -> Unit) {"
if signature not in source:
    raise SystemExit("Expected feature-rich VideoScreen signature not found; refusing to overwrite it")

if "var showInfo by remember(video.uri)" not in source:
    state = r"""
    val context = LocalContext.current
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
                    } finally {
                        retriever.release()
                    }
                }.getOrElse { "Не удалось прочитать метаданные этого файла." }
            }
        }
    }
"""
    source = source.replace(signature, signature + state, 1)

title_anchor = '            Text(video.name, color = Color.White, maxLines = 1, modifier = Modifier.weight(1f))'
if 'IconButton(onClick = { showInfo = true })' not in source:
    if title_anchor not in source:
        raise SystemExit("VideoScreen title anchor missing; refusing unsafe edit")
    source = source.replace(title_anchor, title_anchor + '\\n            IconButton(onClick = { showInfo = true }) { Icon(Icons.Default.Info, "Информация о видео", tint = Color.White) }', 1)

tail_anchor = '        if (nextVideo != null) TextButton(onClick = { onPlayNext(nextVideo) }, modifier = Modifier.align(Alignment.End)) { Text("Следующая серия: " + nextVideo.name) }\\n    }\\n}'
dialog = r"""
    if (showInfo) {
        AlertDialog(
            onDismissRequest = { showInfo = false },
            title = { Text("Информация о видео") },
            text = { Text(infoText) },
            confirmButton = { TextButton(onClick = { showInfo = false }) { Text("Закрыть") } }
        )
    }
"""
if 'title = { Text("Информация о видео") }' not in source:
    if tail_anchor not in source:
        raise SystemExit("VideoScreen ending anchor missing; refusing unsafe edit")
    source = source.replace(tail_anchor, tail_anchor[:-1] + dialog + "\\n}", 1)

kt.write_text(source, encoding="utf-8")
print("Added video metadata dialog without replacing the existing player screen.")
