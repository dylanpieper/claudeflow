import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "skills" / "viz" / "scripts"
SCRIPT = SCRIPTS / "style-preview.py"
PAGE = SCRIPTS / "style-preview.html"


def test_committed_page_matches_script(tmp_path):
    out = tmp_path / "preview.html"
    subprocess.run([sys.executable, str(SCRIPT), "--out", str(out)], check=True, capture_output=True)
    assert out.read_text() == PAGE.read_text(), (
        "style-preview.html is stale. Run: python3 skills/viz/scripts/style-preview.py "
        "--out skills/viz/scripts/style-preview.html"
    )


def test_page_lists_defaults_first():
    text = PAGE.read_text()
    assert text.index("1. Colorado") < text.index("2. Garden")
    assert text.index("1. Minimal black and white") < text.index("3. Natbrutalist")
