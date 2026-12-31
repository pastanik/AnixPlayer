import os
from pathlib import Path
project = Path(os.environ["PROJECT_DIR"])
print("=== PROJECT FILES ===")
for p in sorted(project.rglob("*")):
    if p.is_file() and (p.suffix in {".kt", ".gradle", ".kts", ".xml"}):
        print(p.relative_to(project))
print("=== MAIN ACTIVITY ===")
files = list(project.rglob("MainActivity.kt"))
if not files:
    raise SystemExit("MainActivity.kt not found")
p = files[0]
s = p.read_text(encoding="utf-8")
print(s[:50000])
print("=== GRADLE DEPENDENCIES ===")
for p in list(project.rglob("build.gradle")) + list(project.rglob("build.gradle.kts")):
    print("\\n---", p.relative_to(project), "---")
    print(p.read_text(encoding="utf-8")[:18000])
