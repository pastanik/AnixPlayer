import os
from pathlib import Path

project = Path(os.environ["PROJECT_DIR"])
kt = next(project.rglob("MainActivity.kt"))
source = kt.read_text(encoding="utf-8")

def add_import(value):
    global source
    if value not in source:
        package_end = source.find("\n", source.find("package "))
        if package_end < 0:
            raise SystemExit("Kotlin package declaration missing")
        source = source[:package_end + 1] + value + "\n" + source[package_end + 1:]

add_import("import androidx.media3.common.MimeTypes")

# Keep the existing VideoScreen (including metadata/info UI) and add only the
# document picker state plus its arguments to the existing player call.
if "var externalSubtitleUri by remember(video.uri)" not in source:
    anchor = '    var showInfo by remember(video.uri) { mutableStateOf(false) }'
    if anchor not in source:
        raise SystemExit("VideoScreen info-state anchor missing; refusing to overwrite unknown player UI")
    picker_state = r'''    val context = LocalContext.current
    val prefs = remember { context.getSharedPreferences("anix_settings", Context.MODE_PRIVATE) }
    var externalSubtitleUri by remember(video.uri) {
        mutableStateOf(prefs.getString("external_subtitle:" + video.uri.toString(), null)?.let { Uri.parse(it) })
    }
    val externalSubtitlePicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            runCatching {
                context.contentResolver.takePersistableUriPermission(uri, android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION)
            }
            externalSubtitleUri = uri
            prefs.edit().putString("external_subtitle:" + video.uri.toString(), uri.toString()).apply()
        }
    }
'''
    source = source.replace(anchor, picker_state + "\n" + anchor, 1)

call_anchor = 'onEnded = { if (nextVideo != null) onPlayNext(nextVideo) })'
call_replacement = 'onEnded = { if (nextVideo != null) onPlayNext(nextVideo) }, subtitleUri = externalSubtitleUri, onPickSubtitle = { externalSubtitlePicker.launch(arrayOf("application/x-subrip", "text/vtt", "text/plain", "application/octet-stream", "*/*")) })'
if "subtitleUri = externalSubtitleUri" not in source:
    if call_anchor not in source:
        raise SystemExit("VideoScreen ExoVideo call anchor missing")
    source = source.replace(call_anchor, call_replacement, 1)

# Extend, rather than replace, the existing ExoVideo implementation.
old_signature = '@Composable private fun ExoVideo(url: String, modifier: Modifier = Modifier, onEnded: () -> Unit = {}) {'
new_signature = '@Composable private fun ExoVideo(url: String, modifier: Modifier = Modifier, onEnded: () -> Unit = {}, subtitleUri: Uri? = null, onPickSubtitle: () -> Unit = {}) {'
if old_signature in source:
    source = source.replace(old_signature, new_signature, 1)
elif "subtitleUri: Uri? = null, onPickSubtitle: () -> Unit = {}" not in source:
    raise SystemExit("Unexpected ExoVideo signature; refusing to replace player")

effect_anchor = '    var speed by remember(url) { mutableFloatStateOf(prefs.getFloat("speed:" + url, 1f)) }'
subtitle_effect = r'''    LaunchedEffect(player, subtitleUri) {
        if (subtitleUri != null) {
            val position = player.currentPosition
            val wasPlaying = player.playWhenReady
            val extension = subtitleUri.lastPathSegment.orEmpty().substringAfterLast('.', "").lowercase()
            val mime = when (extension) {
                "vtt" -> MimeTypes.TEXT_VTT
                "srt" -> MimeTypes.APPLICATION_SUBRIP
                else -> MimeTypes.APPLICATION_SUBRIP
            }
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
    if effect_anchor not in source:
        raise SystemExit("ExoVideo preference anchor missing; refusing to inject into unknown player")
    source = source.replace(effect_anchor, subtitle_effect + "\n" + effect_anchor, 1)

controls_anchor = '        Column(Modifier.fillMaxWidth().background(Color(0xFF15171D)).padding(horizontal = 10.dp, vertical = 8.dp)) {'
subtitle_button = r'''        Column(Modifier.fillMaxWidth().background(Color(0xFF15171D)).padding(horizontal = 10.dp, vertical = 8.dp)) {
            OutlinedButton(
                onClick = onPickSubtitle,
                modifier = Modifier.fillMaxWidth().padding(bottom = 6.dp)
            ) {
                Icon(Icons.Default.Subtitles, null)
                Spacer(Modifier.width(7.dp))
                Text(if (subtitleUri == null) "Загрузить внешние субтитры (SRT/VTT)" else "Заменить внешние субтитры")
            }'''
if "Загрузить внешние субтитры (SRT/VTT)" not in source:
    if controls_anchor not in source:
        raise SystemExit("Player controls container anchor missing")
    source = source.replace(controls_anchor, subtitle_button, 1)

kt.write_text(source, encoding="utf-8")
print("Integrated external SRT/VTT subtitles without replacing VideoScreen or ExoVideo; existing player controls were preserved.")
