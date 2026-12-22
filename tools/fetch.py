"""Snapshot a YouTube channel's public numbers into one JSON file.

Usage: python3 -I fetch.py <channel-url> <out.json>
Reads only what YouTube shows logged-out visitors (yt-dlp + the About page);
shares, CTR and watch time are not public and are not fetched.
"""
import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import urllib.request

TZ = dt.timezone(dt.timedelta(hours=7))
CHANNEL_URL = re.compile(r"https://(www\.)?youtube\.com/(@[\w.-]+|channel/UC[\w-]+)/?")


def channel_url(arg):
    """The channel URL, or argparse's error: anything else would let urlopen reach other hosts or local files."""
    if not CHANNEL_URL.fullmatch(arg):
        raise argparse.ArgumentTypeError(f"not a YouTube channel URL like https://www.youtube.com/@Handle: {arg}")
    return arg.rstrip("/")


def yt_dlp(*args, timeout=300):
    """yt-dlp's result; a run past the timeout comes back as a failure rather than hanging the snapshot."""
    runner = ["uvx", "yt-dlp"] if shutil.which("uvx") else [sys.executable, "-m", "yt_dlp"]
    cmd = [*runner, "--no-warnings", *args]
    try:
        return subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=timeout)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(cmd, 124, "", f"yt-dlp timed out after {timeout}s")
    except OSError as err:
        return subprocess.CompletedProcess(cmd, 127, "", f"could not run uvx yt-dlp (is uv installed?): {err}")


def tab_ids(channel, tab):
    """Video ids on a channel tab; None when the channel has no such tab."""
    run = yt_dlp("--flat-playlist", "--print", "%(id)s", f"{channel}/{tab}")
    if "does not have a" in run.stderr:
        return None
    if run.returncode != 0:
        raise SystemExit(f"Could not list the {tab} tab: {run.stderr.strip()[:300]}")
    return [line for line in run.stdout.splitlines() if line.strip()]


def page_likes(video_id):
    """The like count the watch page shows. yt-dlp reports a video with 0 likes as unknown, the page says 0."""
    req = urllib.request.Request(f"https://www.youtube.com/watch?v={video_id}",
                                 headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en-US"})
    m = re.search(r'"likeCount":"(\d+)"', urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))
    return int(m.group(1)) if m else None


def video(video_id, is_short):
    """The video's public numbers, or None (with the reason on stderr) when it cannot be reported."""
    run = yt_dlp("--skip-download", "--ignore-no-formats-error", "--write-comments",
                 "--dump-json", "--", f"https://www.youtube.com/watch?v={video_id}")
    if run.returncode != 0 or not run.stdout.strip():
        print(f"skipped {video_id}: {run.stderr.strip()[:200]}", file=sys.stderr)
        return None
    try:
        v = json.loads(run.stdout)
    except ValueError:
        print(f"skipped {video_id}: yt-dlp printed something other than JSON", file=sys.stderr)
        return None
    if not isinstance(v, dict) or not v.get("id") or not v.get("title"):
        print(f"skipped {video_id}: yt-dlp gave no id or title", file=sys.stderr)
        return None
    if v.get("timestamp") is None:
        print(f"skipped {video_id}: no publish time (premiere or upcoming)", file=sys.stderr)
        return None
    return {
        "id": v["id"], "title": v["title"], "timestamp": v["timestamp"], "duration": v.get("duration") or 0,
        "short": is_short, "views": v.get("view_count") or 0, "likes": v["like_count"] if v.get("like_count") is not None else page_likes(v["id"]),
        "comments": v.get("comment_count"), "thumbnail": f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg",
        "subscribers": v.get("channel_follower_count"),
    }


def about(channel):
    req = urllib.request.Request(f"{channel}/about", headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en-US"})
    page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")

    def text(key):
        m = re.search(r'"%s":"([^"]*)"' % key, page)
        return m.group(1) if m else None

    def description():
        m = re.search(r'"description":("(?:[^"\\]|\\.)*")', page)
        try:
            return json.loads(m.group(1)) if m else None
        except ValueError:
            return None

    joined = re.search(r'"joinedDateText":\{"content":"Joined ([^"]+)"', page)
    return {
        "page_views": text("viewCountText"), "page_video_count": text("videoCountText"),
        "page_subscribers": text("subscriberCountText"),
        "joined": joined.group(1) if joined else None,
        "description": description(),
    }


NO_ABOUT = {"page_views": None, "page_video_count": None, "page_subscribers": None, "joined": None, "description": None}


def channel_facts(channel):
    """Playlists and About-page facts, read after the videos: a failure here leaves them unknown, not the run lost."""
    try:
        has_playlists = tab_ids(channel, "playlists") is not None
    except SystemExit as err:
        print(f"playlists unknown: {err}", file=sys.stderr)
        has_playlists = None
    try:
        facts = about(channel)
    except OSError as err:
        print(f"About page unread: {err}", file=sys.stderr)
        facts = NO_ABOUT
    return {"has_playlists": has_playlists, **facts}


def snapshot(channel):
    longs, shorts = tab_ids(channel, "videos") or [], tab_ids(channel, "shorts") or []
    # A Short can also appear on the videos tab; list each id once, as a Short if either tab says so.
    listed = list({**{i: False for i in longs}, **{i: True for i in shorts}}.items())
    fetched = [(i, video(i, short)) for i, short in listed]
    videos = [v for _, v in fetched if v]
    if not videos:
        raise SystemExit("No video could be read: check the channel URL or the network.")
    return {
        "channel": channel, "taken_at": dt.datetime.now(TZ).isoformat(timespec="minutes"),
        **channel_facts(channel), "videos": videos, "skipped": [i for i, v in fetched if v is None],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("channel", type=channel_url)
    parser.add_argument("out")
    args = parser.parse_args()
    snap = snapshot(args.channel)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, indent=1)
    videos = snap["videos"]
    print(f"{len(videos)} videos ({sum(v['short'] for v in videos)} Shorts), {len(snap['skipped'])} skipped, "
          f"{sum(v['views'] for v in videos)} views -> {args.out}")


if __name__ == "__main__":
    main()
