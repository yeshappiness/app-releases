import json
import re
from pathlib import Path

PROJECTS = {
    "easytv": ("EasyTV", "Android", lambda v: f"EasyTV-{v}.apk"),
    "iptv-player": ("IPTV Player", "Windows x64", lambda v: f"IptvPlayer-v{v}-win-x64.zip"),
    "tvh-player": ("TVH Player", "Windows x64", lambda v: f"TvhPlayer-{v}-win-x64.zip"),
    "naver-stock-monitor": ("Naver Stock Monitor", "Windows x64", lambda v: f"NaverStockMonitor-v{v}-win-x64.zip"),
}

pages = json.loads(Path("release-pages.json").read_text(encoding="utf-8"))
releases = [release for page in pages for release in page]
output = Path("updates")
output.mkdir(exist_ok=True)
rows = []
for app, (name, platform, filename) in PROJECTS.items():
    by_version = []
    for r in releases:
        match = re.fullmatch(re.escape(app) + r"-v(\d+)\.(\d+)\.(\d+)", r["tag_name"])
        if not match or r["draft"] or r["prerelease"]:
            continue
        version = ".".join(match.groups())
        asset = next((a for a in r["assets"] if a["name"] == filename(version) and a["state"] == "uploaded" and re.fullmatch(r"sha256:[0-9a-f]{64}", a.get("digest") or "")), None)
        if asset:
            by_version.append((tuple(map(int, match.groups())), version, r, asset))
    manifest = {"project": app, "available": False, "version": None, "assets": []}
    if by_version:
        _, version, release, asset = max(by_version, key=lambda row: row[0])
        manifest.update({
            "available": True,
            "version": version,
            "tag": release["tag_name"],
            "prerelease": False,
            "releaseUrl": release["html_url"],
            "assets": [{
                "platform": "android" if app == "easytv" else "win-x64",
                "filename": asset["name"],
                "url": asset["browser_download_url"],
                "sha256": asset["digest"].split(":", 1)[1],
                "size": asset["size"],
            }],
        })
        rows.append(f"| [{name}](apps/{app}.md) | {platform} | {version} | [Download]({asset['browser_download_url']}) · [Notes]({release['html_url']}) |")
    else:
        rows.append(f"| [{name}](apps/{app}.md) | {platform} | — | Not published |")
    (output / f"{app}.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
readme = Path("README.md")
content = readme.read_text(encoding="utf-8")
start = "<!-- downloads:start -->"
end = "<!-- downloads:end -->"
table = "\n".join([start, "| Application | Platform | Latest version | Download |", "| --- | --- | --- | --- |", *rows, end])
prefix, _, tail = content.partition(start)
_, separator, suffix = tail.partition(end)
if not separator:
    raise SystemExit("README download markers missing")
readme.write_text(prefix + table + suffix, encoding="utf-8")
