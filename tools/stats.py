"""Week-over-week numbers from two snapshots.

Usage: python3 tools/stats.py <YYYY-MM-DD>
<date> is the Monday the snapshot was taken. The week reported is the seven days
before it (Monday 00:00 to the next Monday 00:00, Vietnam time); the week before
that is read from the previous snapshot. Writes stats.json and titles.txt in the
working directory. A channel missing from either snapshot is listed under "missing".
"""
import datetime as dt
import json
import pathlib
import statistics
import sys

TZ = dt.timezone(dt.timedelta(hours=7))
ROOT = pathlib.Path(__file__).resolve().parent.parent
NAMES = {
    "QuizzlyTV-360": ("QuizzlyTV", "Tiếng Anh"),
    "QuizazoOficial": ("Quizazo", "Tiếng Tây Ban Nha"),
    "QuizfuchsDE": ("Quizfuchs", "Tiếng Đức"),
    "AtlasOwlQuiz": ("Atlas Owl", "Tiếng Anh"),
    "riddleroo_official": ("Riddleroo", "Tiếng Anh"),
    "KhamPhaQuiz": ("Khám Phá Quiz", "Tiếng Việt"),
}


def in_week(snapshot, start, end):
    """Videos published in [start, end) with age in days at the snapshot time and views per day (None under 1 day)."""
    taken = dt.datetime.fromisoformat(snapshot["taken_at"])
    out = []
    for video in snapshot["videos"]:
        published = dt.datetime.fromtimestamp(video["timestamp"], TZ)
        if start <= published < end:
            age = (taken - published).total_seconds() / 86400
            out.append({**video, "published": published, "age": age, "vpd": video["views"] / age if age >= 1 else None})
    return sorted(out, key=lambda v: v["published"])


def aggregate(week):
    rates = [v["vpd"] for v in week if v["vpd"] is not None]
    return {
        "n": len(week),
        "views": sum(v["views"] for v in week),
        "likes": sum(v["likes"] or 0 for v in week),
        "comments": sum(v["comments"] or 0 for v in week),
        "med": round(statistics.median(rates), 1) if rates else None,
        "best": round(max(rates), 1) if rates else None,
        "rates": [round(r, 1) for r in rates],
    }


def all_views(snapshot):
    """Views of every listed video on the channel at the snapshot, or None without a snapshot."""
    return sum(v["views"] for v in snapshot["videos"]) if snapshot else None


def week_views(new, old):
    """Views every video gained between two snapshots: the channel's views for that week."""
    a, b = all_views(old), all_views(new)
    return None if a is None or b is None else b - a


def channel_stats(new, old, start, older=None):
    this_week = in_week(new, start, start + dt.timedelta(days=7))
    last_week = in_week(old, start - dt.timedelta(days=7), start)
    old_ids = {v["id"] for v in old["videos"]}
    old_views = {v["id"]: v["views"] for v in old["videos"]}
    return {
        "this": aggregate(this_week),
        "last": aggregate(last_week),
        "subs_new": new["videos"][0].get("subscribers") if new["videos"] else None,
        "subs_old": old["videos"][0].get("subscribers") if old["videos"] else None,
        "total_views": new["page_views"],
        "week_views": week_views(new, old),
        "week_views_last": week_views(old, older),
        "all_views": all_views(new),
        "all_views_last": all_views(old),
        "videos": new["page_video_count"],
        "older_gain": sum(v["views"] for v in new["videos"] if v["id"] in old_ids) - sum(v["views"] for v in old["videos"]),
        "shorts": sum(1 for v in new["videos"] if v.get("short")),
        "older": sorted(({"title": " ".join(v["title"].split()), "date": v["published"].strftime("%d/%m"),
                          "before": old_views[v["id"]], "views": v["views"]}
                         for v in in_week(new, dt.datetime.min.replace(tzinfo=TZ), start) if v["id"] in old_views),
                        key=lambda v: v["before"] - v["views"]),
        "w1": [
            {
                "title": " ".join(v["title"].split()),
                "date": v["published"].strftime("%d/%m %H:%M"),
                "age": round(v["age"], 1),
                "views": v["views"],
                "likes": v["likes"],
                "comments": v["comments"],
                "vpd": None if v["vpd"] is None else round(v["vpd"], 1),
                "thumb": v.get("thumbnail"),
            }
            for v in this_week
        ],
    }


def previous_folder(data, date):
    earlier = sorted(p for p in data.iterdir() if p.is_dir() and p.name < date)
    if not earlier:
        sys.exit(f"no snapshot before {date} in {data}")
    return earlier[-1]


def main(date):
    data = ROOT / "data"
    new_dir, old_dir = data / date, previous_folder(data, date)
    older_dir = next(iter(sorted((p for p in data.iterdir() if p.is_dir() and p.name < old_dir.name), reverse=True)), None)
    measured = dt.datetime.fromisoformat(date).replace(tzinfo=TZ)
    start = measured - dt.timedelta(days=7)
    channels, missing, titles = {}, [], []
    for handle in NAMES:
        new_file, old_file = new_dir / f"{handle}.json", old_dir / f"{handle}.json"
        if not (new_file.exists() and old_file.exists()):
            missing.append(handle)
            continue
        new, old = json.loads(new_file.read_text()), json.loads(old_file.read_text())
        older_file = older_dir / f"{handle}.json" if older_dir else None
        older = json.loads(older_file.read_text()) if older_file and older_file.exists() else None
        channels[handle] = channel_stats(new, old, start, older)
        titles.append(f"## {NAMES[handle][0]} ({handle})")
        titles += [f"{v['views']} | {' '.join(v['title'].split())}" for v in sorted(new["videos"], key=lambda v: v["timestamp"])]
    meta = {
        "measured": date,
        "previous": old_dir.name,
        "start": start.strftime("%Y-%m-%d"),
        "end": (measured - dt.timedelta(days=1)).strftime("%Y-%m-%d"),
    }
    pathlib.Path("stats.json").write_text(json.dumps({"meta": meta, "missing": missing, "channels": channels}, ensure_ascii=False, indent=1))
    pathlib.Path("titles.txt").write_text("\n".join(titles) + "\n")
    print(json.dumps({"meta": meta, "missing": missing}, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
