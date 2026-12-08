"""Refresh Toffee stream tokens in tv.m3u.

Pulls the latest links from srhady/toffee-bd and, for every Toffee link
already in tv.m3u, swaps in the fresh URL for the same stream. Links
from other providers are left exactly as they are.
"""
import re
import sys
import urllib.request

UPSTREAM = "https://raw.githubusercontent.com/srhady/toffee-bd/main/toffee_playlist.m3u"
PLAYLIST = "tv.m3u"

STREAM_RE = re.compile(r"toffeelive\.com/cdn/live/([^/]+)/playlist\.m3u8")


def expires(url):
    m = re.search(r"Expires=(\d+)", url)
    return int(m.group(1)) if m else 0


def load_upstream(source):
    if source.startswith("http"):
        with urllib.request.urlopen(source, timeout=30) as r:
            return r.read().decode("utf-8")
    with open(source, encoding="utf-8") as f:
        return f.read()


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else UPSTREAM
    try:
        text = load_upstream(source)
    except Exception as e:  # upstream down: skip this run quietly
        print(f"Could not fetch upstream ({e}); nothing changed.")
        return

    fresh = {}
    for line in text.splitlines():
        s = line.strip()
        m = STREAM_RE.search(s)
        if s.startswith("http") and m and "Expires=" in s:
            fresh[m.group(1)] = s

    with open(PLAYLIST, encoding="utf-8", newline="") as f:
        lines = f.read().splitlines(keepends=True)

    changed, missing = 0, []
    for i, line in enumerate(lines):
        s = line.strip()
        m = STREAM_RE.search(s)
        if not (s.startswith("http") and m):
            continue
        new = fresh.get(m.group(1))
        if not new:
            missing.append(m.group(1))
        elif new != s and expires(new) > expires(s):
            ending = line[len(line.rstrip("\r\n")):]
            lines[i] = new + ending
            changed += 1

    if changed:
        with open(PLAYLIST, "w", encoding="utf-8", newline="") as f:
            f.write("".join(lines))
    if missing:
        print("Not found upstream:", ", ".join(missing))
    print(f"Done. {changed} link(s) updated.")


if __name__ == "__main__":
    main()
