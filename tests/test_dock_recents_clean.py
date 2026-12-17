import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "hooks" / "dock-recents-clean.py"
spec = importlib.util.spec_from_file_location("dock_recents_clean", SCRIPT)
dock = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dock)


def app(bundle):
    return {"tile-data": {"bundle-identifier": bundle, "file-label": bundle}, "tile-type": "file-tile"}


def test_removes_chrome_copies_and_keeps_the_rest():
    prefs = {
        "persistent-apps": [app("com.google.Chrome")],
        "recent-apps": [
            app("com.google.Chrome"),
            app("com.google.chrome.for.testing"),
            app("org.chromium.Chromium"),
            app("com.apple.Safari"),
        ],
        "show-recents": True,
    }
    cleaned, removed = dock.clean(prefs)
    assert removed == ["com.google.Chrome", "com.google.chrome.for.testing", "org.chromium.Chromium"]
    assert cleaned["recent-apps"] == [app("com.apple.Safari")]
    assert cleaned["persistent-apps"] == [app("com.google.Chrome")]
    assert cleaned["show-recents"] is True
    assert len(prefs["recent-apps"]) == 4


def test_no_change_without_chrome():
    prefs = {"recent-apps": [app("com.apple.Safari")]}
    cleaned, removed = dock.clean(prefs)
    assert removed == []
    assert cleaned is prefs


def test_no_recent_apps_key():
    cleaned, removed = dock.clean({"persistent-apps": []})
    assert removed == []
    assert cleaned == {"persistent-apps": []}


def test_entry_without_tile_data():
    cleaned, removed = dock.clean({"recent-apps": [{"tile-type": "spacer-tile"}, app("com.google.Chrome")]})
    assert removed == ["com.google.Chrome"]
    assert cleaned["recent-apps"] == [{"tile-type": "spacer-tile"}]
