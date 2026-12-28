"""Walk a built site and fail if any internal link or asset points at a file that is not there."""
import re
import sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else "dist").resolve()
bad = checked = 0
for page in root.rglob("*.html"):
    if page.name == "404.html":
        continue
    html = page.read_text(encoding="utf-8")
    for ref in re.findall(r'(?:href|src)="([^"#]+)', html):
        if re.match(r"^(https?:|mailto:|tel:|data:)", ref):
            continue
        target = (page.parent / ref.split("?")[0]).resolve()
        if target.is_dir():
            target = target / "index.html"
        checked += 1
        if not target.exists():
            bad += 1
            print("missing:", page.relative_to(root), "->", ref)
print(f"{checked} internal references checked, {bad} missing")
sys.exit(1 if bad else 0)
