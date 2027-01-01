import os
from pathlib import Path

project = Path(os.environ["PROJECT_DIR"])
matches = list(project.rglob("MainActivity.kt"))
if not matches:
    raise SystemExit("MainActivity.kt not found")

source = matches[0].read_text(encoding="utf-8")

# The XPlayer redesign and player-feature scripts already create VideoThumbnail
# and wire it into both the grid and list cards. Verify that integration here
# instead of inserting a duplicate implementation that can break custom posters.
if "private fun VideoThumbnail(" not in source:
    raise SystemExit("XPlayer VideoThumbnail component was not added by add_player_features.py")
if "VideoThumbnail(video, Modifier.fillMaxSize())" not in source:
    raise SystemExit("XPlayer video cards are not using VideoThumbnail")

print("Verified: XPlayer-style video frame thumbnails are integrated.")
print("Custom per-video posters remain supported by the existing thumbnail component.")
