#!/usr/bin/env python3
# Removes Chrome copies from the "recent apps" area of the macOS Dock.
# Browser tests that drive Chrome (Google Chrome, Chrome for Testing, Chromium) leave a copy of
# the app in that area, next to the pinned icon. This script keeps the pinned apps as they are.
# It removes each recent-apps entry whose bundle ID contains "chrom", then restarts the Dock.
# It changes nothing when there is no such entry.
# Quit the test browser first: the Dock shows a running app even after this script.
# Usage: dock-recents-clean.py [--dry-run]

import plistlib
import subprocess
import sys

DOMAIN = "com.apple.dock"


def bundle_id(entry):
    return entry.get("tile-data", {}).get("bundle-identifier", "")


def is_chrome(entry):
    return "chrom" in bundle_id(entry).lower()


def clean(prefs):
    """Returns the prefs without Chrome recent apps, and the bundle IDs that it removed."""
    recents = prefs.get("recent-apps", [])
    removed = [bundle_id(e) for e in recents if is_chrome(e)]
    if removed:
        prefs = {**prefs, "recent-apps": [e for e in recents if not is_chrome(e)]}
    return prefs, removed


def main():
    dry_run = "--dry-run" in sys.argv[1:]
    exported = subprocess.run(["defaults", "export", DOMAIN, "-"], capture_output=True, check=True).stdout
    prefs, removed = clean(plistlib.loads(exported))
    if not removed:
        print("dock-recents-clean: no Chrome copies in the Dock.")
        return
    if not dry_run:
        subprocess.run(["defaults", "import", DOMAIN, "-"], input=plistlib.dumps(prefs), check=True)
        subprocess.run(["killall", "Dock"], check=True)
    verb = "Would remove" if dry_run else "Removed"
    print(f"dock-recents-clean: {verb} {', '.join(removed)} from the Dock's recent apps.")


if __name__ == "__main__":
    main()
