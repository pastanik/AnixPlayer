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

# Add a per-video image picker without replacing the existing playback screen.
if "val posterPicker = rememberLauncherForActivityResult" not in source:
    anchor = '    var showInfo by remember(video.uri) { mutableStateOf(false) }'
    if anchor not in source:
        raise SystemExit("VideoScreen info anchor missing")
    picker = r'''    val posterPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            runCatching {
                context.contentResolver.takePersistableUriPermission(uri, android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION)
            }
            prefs.edit().putString("poster:" + video.uri.toString(), uri.toString()).apply()
        }
    }
'''
    source = source.replace(anchor, picker + "\n" + anchor, 1)

# Add a visible poster-selection action to the existing video title row.
info_button = '            IconButton(onClick = { showInfo = true }) { Icon(Icons.Default.Info, "Информация о видео", tint = Color.White) }'
poster_button = '            IconButton(onClick = { posterPicker.launch(arrayOf("image/*")) }) { Icon(Icons.Default.Image, "Выбрать постер", tint = Color.White) }\n' + info_button
if 'posterPicker.launch(arrayOf("image/*"))' not in source:
    if info_button not in source:
        raise SystemExit("VideoScreen info button anchor missing")
    source = source.replace(info_button, poster_button, 1)

# Prefer a user-selected poster in the library; otherwise keep the generated video frame.
thumb_context = '    val context = LocalContext.current\n    var bitmap by remember(video.uri) { mutableStateOf<Bitmap?>(null) }'
thumb_context_new = '    val context = LocalContext.current\n    val prefs = remember { context.getSharedPreferences("anix_settings", Context.MODE_PRIVATE) }\n    val customPoster = remember(video.uri) { prefs.getString("poster:" + video.uri.toString(), null)?.let { Uri.parse(it) } }\n    var bitmap by remember(video.uri) { mutableStateOf<Bitmap?>(null) }'
if 'val customPoster = remember(video.uri)' not in source:
    if thumb_context not in source:
        raise SystemExit("VideoThumbnail context anchor missing")
    source = source.replace(thumb_context, thumb_context_new, 1)

old_if = '        if (bitmap != null) {\n            Image(bitmap!!.asImageBitmap(), contentDescription = video.name, modifier = Modifier.fillMaxSize(), contentScale = androidx.compose.ui.layout.ContentScale.Crop)\n        } else {'
new_if = '        if (customPoster != null) {\n            AsyncImage(model = customPoster, contentDescription = video.name, modifier = Modifier.fillMaxSize(), contentScale = androidx.compose.ui.layout.ContentScale.Crop)\n        } else if (bitmap != null) {\n            Image(bitmap!!.asImageBitmap(), contentDescription = video.name, modifier = Modifier.fillMaxSize(), contentScale = androidx.compose.ui.layout.ContentScale.Crop)\n        } else {'
if 'if (customPoster != null)' not in source:
    if old_if not in source:
        raise SystemExit("VideoThumbnail image branch anchor missing")
    source = source.replace(old_if, new_if, 1)

kt.write_text(source, encoding="utf-8")
print("Added manual per-video poster selection and custom poster display in the video library.")
