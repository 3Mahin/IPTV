"""Refresh Toffee stream tokens for selected channels in tv.m3u.

Pulls the latest links from srhady/toffee-bd and swaps in the fresh URL
only for the channels listed in CHANNELS. Everything else in tv.m3u is
left exactly as it is.
"""
import re
import sys
import urllib.request

UPSTREAM = "https://raw.githubusercontent.com/srhady/toffee-bd/main/toffee_playlist.m3u"
PLAYLIST = "tv.m3u"

# tvg-id in tv.m3u  ->  Toffee stream name (/cdn/live/<name>/playlist.m3u8)
CHANNELS = {
    "somoy_tv": "somoy_tv",
    "ekattor_tv": "ekattor_tv",
    "independenttv": "independent_tv",
    "jamuna_tv": "jamuna_tv",
    "ntv": "n_tv",
    "channel_i": "channel_i",
}

STREAM_RE = re.compile(r"toffeelive\.com/cdn/live/([^/]+)/playlist\.m3u8")
TVG_ID_RE = re.compile(r'tvg-id="([^"]*)"')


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

    changed, pending = 0, None
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("#EXTINF"):
            m = TVG_ID_RE.search(s)
            pending = CHANNELS.get(m.group(1)) if m else None
        elif s.startswith("http") and pending:
            new = fresh.get(pending)
            if new and new != s and expires(new) > expires(s):
                ending = line[len(line.rstrip("\r\n")):]
                lines[i] = new + ending
                changed += 1
                print(f"Updated {pending}")
            elif not new:
                print(f"Not found upstream: {pending}")
            pending = None

    if changed:
        with open(PLAYLIST, "w", encoding="utf-8", newline="") as f:
            f.write("".join(lines))
    print(f"Done. {changed} link(s) updated.")


if __name__ == "__main__":
    main()
