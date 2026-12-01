#!/usr/bin/env python3
"""Rebuild feed.xml from episodes.json. Run from the repository root:

    python3 tools/build_feed.py

To add an episode: put the MP3 in episodes/, add an entry to episodes.json, run this.
"""
import json, os, subprocess, sys
from datetime import datetime
from email.utils import format_datetime
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def duration_seconds(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", path],
        capture_output=True, text=True, check=True).stdout.strip()
    return int(round(float(out)))


def main():
    with open(os.path.join(ROOT, "episodes.json"), encoding="utf-8") as f:
        data = json.load(f)
    show, base = data["show"], data["show"]["base_url"]
    episodes = sorted(data["episodes"], key=lambda e: e["published"], reverse=True)
    guids = [e["guid"] for e in episodes]
    if len(guids) != len(set(guids)):
        sys.exit("Duplicate guid in episodes.json")

    items = []
    for e in episodes:
        path = os.path.join(ROOT, e["file"])
        if not os.path.exists(path):
            sys.exit(f"Missing audio file: {e['file']}")
        pub = format_datetime(datetime.fromisoformat(e["published"]))
        items.append(f"""    <item>
      <title>{escape(e['title'])}</title>
      <description>{escape(e['description'])}</description>
      <itunes:summary>{escape(e['description'])}</itunes:summary>
      <guid isPermaLink="false">{escape(e['guid'])}</guid>
      <pubDate>{pub}</pubDate>
      <enclosure url="{escape(base + e['file'])}" length="{os.path.getsize(path)}" type="audio/mpeg"/>
      <itunes:duration>{duration_seconds(path)}</itunes:duration>
      <itunes:explicit>false</itunes:explicit>
    </item>""")

    newest = format_datetime(datetime.fromisoformat(episodes[0]["published"]))
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{escape(show['title'])}</title>
    <link>{escape(base)}</link>
    <atom:link href="{escape(base)}feed.xml" rel="self" type="application/rss+xml"/>
    <description>{escape(show['description'])}</description>
    <language>{escape(show['language'])}</language>
    <lastBuildDate>{newest}</lastBuildDate>
    <itunes:author>{escape(show['author'])}</itunes:author>
    <itunes:image href="{escape(base)}cover.jpg"/>
    <itunes:category text="Business"/>
    <itunes:explicit>false</itunes:explicit>
    <itunes:block>yes</itunes:block>
{chr(10).join(items)}
  </channel>
</rss>
"""
    with open(os.path.join(ROOT, "feed.xml"), "w", encoding="utf-8") as f:
        f.write(feed)
    print(f"feed.xml written with {len(items)} episode(s)")


if __name__ == "__main__":
    main()
