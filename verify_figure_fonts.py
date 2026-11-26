import json
import re
from pathlib import Path

root = Path(__file__).resolve().parent
checks = []
for path in sorted((root / "results").rglob("*.pdf")):
    fonts = sorted(set(re.findall(rb"/BaseFont\s*/([A-Za-z0-9+_-]+)", path.read_bytes())))
    assert fonts, "No font resources found: " + str(path)
    font_names = []
    for font in fonts:
        name = font.decode("ascii")
        assert "TimesNewRoman" in name, "Unexpected PDF font: " + name
        font_names.append(name)
    checks.append({"file": path.relative_to(root).as_posix(), "embedded_fonts": font_names})
for path in sorted((root / "results").rglob("*.svg")):
    content = path.read_text(encoding="utf-8")
    assert "Times New Roman" in content
    assert "DejaVu" not in content
    checks.append({"file": path.relative_to(root).as_posix(), "font_family": "Times New Roman"})
pdf_count = len(list((root / "results").rglob("*.pdf")))
svg_count = len(list((root / "results").rglob("*.svg")))
assert pdf_count >= 5 and svg_count == pdf_count, "Expected paired PDF/SVG figure exports"
report = {"status": "passed", "figures_checked": len(checks), "checks": checks}
(root / "results/figure-font-check.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
