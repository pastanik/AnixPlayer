import os
from pathlib import Path
p = next(Path(os.environ["PROJECT_DIR"]).rglob("MainActivity.kt"))
lines = p.read_text(encoding="utf-8").splitlines()
print("===== MAINACTIVITY SOURCE START =====")
for i, line in enumerate(lines, 1):
    print(f"{i:04}: {line}")
print("===== MAINACTIVITY SOURCE END =====")
