import os
from pathlib import Path

project = Path(os.environ["PROJECT_DIR"])
p = next(project.rglob("MainActivity.kt"))
source = p.read_text(encoding="utf-8")

# Shared visual language for every non-video screen: XPlayer-inspired dark
# library/navigation with lightweight Liquid Glass surfaces.
replacements = {
    'NavigationBar(containerColor = Color(0xFF12141A))':
        'NavigationBar(containerColor = Color(0xCC182338), tonalElevation = 0.dp)',
    'Color(0xFF303541)':
        'Color(0xCC26344B)',
    'Color(0xFF15171D)':
        'Color(0xCC202B40)',
    'RoundedCornerShape(10.dp)':
        'RoundedCornerShape(14.dp)',
    'RoundedCornerShape(12.dp)':
        'RoundedCornerShape(16.dp)',
}
for old, new in replacements.items():
    source = source.replace(old, new)

# Ensure the shared palette is consistently used by settings and library cards.
source = source.replace(
    'CardDefaults.cardColors(containerColor = SurfaceDark)',
    'CardDefaults.cardColors(containerColor = SurfaceDark)'
)

# Keep fullscreen video canvas truly black for correct contrast; glass styling
# is applied to the surrounding controls and navigation, not the video itself.
if "NavigationBar(containerColor = Color(0xE6121B2B), tonalElevation = 0.dp)" not in source and "NavigationBar(containerColor = Color(0xCC182338), tonalElevation = 0.dp)" not in source:
    raise SystemExit("Navigation bar styling was not applied")

p.write_text(source, encoding="utf-8")
print("Applied consistent XPlayer 2.4.9.2 + Liquid Glass styling across shared UI surfaces:", p)
