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

add_import("import android.media.MediaMetadataRetriever")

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

video_screen = r'''@Composable private fun VideoScreen(video: VideoFile, nextVideo: VideoFile?, onPlayNext: (VideoFile) -> Unit, onBack: () -> Unit) {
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
                            append("Файл: ").append(video.name).append("\n")
                            append("Папка: ").append(video.folder).append("\n")
                            append("Длительность: ").append(duration?.let { formatDuration(it) } ?: formatDuration(video.duration)).append("\n")
                            append("Разрешение: ").append(if (width != null && height != null) width + " × " + height else "не определено").append("\n")
                            append("Формат: ").append(mime ?: "не определён").append("\n")
                            append("Битрейт: ").append(bitrate?.let { "%.2f Мбит/с".format(it / 1_000_000.0) } ?: "не определён").append("\n")
                            if (rotation != null && rotation != "0") append("Поворот: ").append(rotation).append("°\n")
                            append("Размер файла: ").append(formatSize(video.size))
                        }
                    } finally {
                        retriever.release()
                    }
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
        ExoVideo(video.uri.toString(), Modifier.fillMaxWidth().weight(1f), onEnded = { if (nextVideo != null) onPlayNext(nextVideo) })
        if (nextVideo != null) TextButton(onClick = { onPlayNext(nextVideo) }, modifier = Modifier.align(Alignment.End)) { Text("Следующая серия: " + nextVideo.name) }
    }
    if (showInfo) {
        AlertDialog(
            onDismissRequest = { showInfo = false },
            title = { Text("Информация о видео") },
            text = { Text(infoText) },
            confirmButton = { TextButton(onClick = { showInfo = false }) { Text("Закрыть") } }
        )
    }
}'''

replace_composable("VideoScreen", video_screen)
kt.write_text(source, encoding="utf-8")
print("Added video metadata panel: duration, resolution, MIME, bitrate, rotation and file size.")
