import os
from pathlib import Path

project = Path(os.environ["PROJECT_DIR"])
matches = list(project.rglob("MainActivity.kt"))
if not matches:
    raise SystemExit("MainActivity.kt not found")
p = matches[0]
s = p.read_text(encoding="utf-8")

def add_import(value):
    global s
    if value not in s:
        package_end = s.find("\n", s.find("package "))
        if package_end < 0:
            raise SystemExit("Kotlin package declaration missing")
        s = s[:package_end + 1] + value + "\n" + s[package_end + 1:]

for imp in [
    "import android.graphics.Bitmap",
    "import androidx.compose.runtime.produceState",
    "import kotlinx.coroutines.Dispatchers",
    "import kotlinx.coroutines.withContext",
]:
    add_import(imp)

needle = '    Column(Modifier.clip(RoundedCornerShape(16.dp)).background(SurfaceDark).clickable(onClick = onClick).padding(9.dp)) {'
if needle not in s:
    raise SystemExit("XPlayer video tile root not found")

tile_pos = s.find("private fun VideoTile")
body_pos = s.find(needle, tile_pos)
if body_pos < 0:
    raise SystemExit("VideoTile body not found")
context_line = '    val context = LocalContext.current\n'
if context_line not in s[tile_pos:s.find("private fun VideoRow", tile_pos)]:
    s = s[:body_pos] + context_line + s[body_pos:]
    body_pos = s.find(needle, tile_pos)

thumb_state = '''    val thumbnail by produceState<Bitmap?>(initialValue = null, key1 = video.uri) {
        value = withContext(Dispatchers.IO) {
            runCatching {
                val retriever = android.media.MediaMetadataRetriever()
                try {
                    retriever.setDataSource(context, video.uri)
                    retriever.getFrameAtTime(1_000_000L, android.media.MediaMetadataRetriever.OPTION_CLOSEST_SYNC)
                } finally {
                    retriever.release()
                }
            }.getOrNull()
        }
    }
'''
if "val thumbnail by produceState<Bitmap?>" not in s:
    s = s[:body_pos] + thumb_state + s[body_pos:]

old = '            Icon(Icons.Default.PlayCircle, null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(43.dp))'
new = '''            if (thumbnail != null) {
                AsyncImage(model = thumbnail, contentDescription = video.name,
                    modifier = Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
                Box(Modifier.align(Alignment.Center).size(42.dp).clip(CircleShape).background(Color.Black.copy(alpha = .48f)),
                    contentAlignment = Alignment.Center) {
                    Icon(Icons.Default.PlayArrow, null, tint = Color.White, modifier = Modifier.size(28.dp))
                }
            } else {
                Icon(Icons.Default.PlayCircle, null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(43.dp))
            }'''
if old not in s:
    raise SystemExit("Video tile placeholder icon not found")
s = s.replace(old, new, 1)

p.write_text(s, encoding="utf-8")
print("Added asynchronous video frame thumbnails to the XPlayer-style grid.")
