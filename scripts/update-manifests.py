#!/usr/bin/env python3
"""Generate public per-platform feeds from stable, verified GitHub release assets."""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

REPO = "gabrielpedrocantor123-art/DG-Gestao-Updates"

def manifests(releases):
    if not isinstance(releases, list):
        raise ValueError("Expected a release list")
    if releases and isinstance(releases[0], list):
        releases = [r for page in releases for r in page]
    result = {}
    for platform, label, extension, maximum in [
        ("windows", "Windows", "exe", 1_073_741_824),
        ("android", "Android", "apk", 250 * 1024 * 1024),
    ]:
        best = None
        for release in releases:
            if not isinstance(release, dict) or release.get("draft") is not False or release.get("prerelease") is not False:
                continue
            for asset in release.get("assets", []):
                match = re.fullmatch(r"DG-Gestao-" + label + r"-(\d+\.\d+\.\d+)\." + extension, asset.get("name", ""))
                if not match:
                    continue
                version = match.group(1)
                tag = platform + "-" + version
                digest = asset.get("digest", "")
                size = asset.get("size", 0)
                url = asset.get("browser_download_url", "")
                expected = "https://github.com/" + REPO + "/releases/download/" + tag + "/" + asset["name"]
                if release.get("tag_name") != tag or url != expected or not isinstance(digest, str) or not re.fullmatch(r"sha256:[0-9a-fA-F]{64}", digest):
                    continue
                if not isinstance(size, int) or isinstance(size, bool) or not 0 < size <= maximum or asset.get("state", "uploaded") != "uploaded":
                    continue
                key = tuple(map(int, version.split(".")))
                if best is None or key > best[0]:
                    selected = {k: asset[k] for k in ("name", "size", "digest", "browser_download_url")}
                    best = (key, [{"tag_name": tag, "draft": False, "prerelease": False, "body": release.get("body") or "", "assets": [selected]}])
        if best is None:
            raise ValueError("No verified installer for " + platform + "; existing feeds must be preserved")
        result[platform] = best[1]
    return result

if __name__ == "__main__":
    import sys
    feeds = manifests(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    target = Path("updates")
    target.mkdir(exist_ok=True)
    for platform, release in feeds.items():
        (target / (platform + ".json")).write_text(json.dumps(release, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
