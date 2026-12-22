"""Turn Meta Business Suite post exports (CSV) into per-page snapshots.

Usage: python3 tools/fb_import.py <date> <handle>=<export.csv> [<handle>=<export.csv> ...]
Writes data/<date>/fb-<handle>.json, where <handle> is the page's YouTube handle in
stats.NAMES. The export holds lifetime numbers per post at export time; its times are
in Pacific time and are stored in Vietnam time.
"""
import csv
import datetime as dt
import json
import pathlib
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from stats import NAMES  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXPORT_TZ, VN = ZoneInfo("America/Los_Angeles"), ZoneInfo("Asia/Ho_Chi_Minh")
REQUIRED = ["ID bài viết", "Tên Trang", "Tiêu đề", "Thời lượng (giây)", "Thời gian đăng", "Loại bài viết", "Ngày",
            "Số Giây xem trung bình", "Bình luận", "Lượt hiển thị", "Số người theo dõi thực", "Cảm xúc",
            "Lượt lưu", "Lượt chia sẻ", "Số Giây xem", "Người xem", "Lượt xem"]


def number(text, row, column):
    try:
        return float(text) if "." in text else int(text or 0)
    except ValueError:
        sys.exit(f"post {row['ID bài viết']}: {column} is not a number: {text!r}")


def post(row):
    published = dt.datetime.strptime(row["Thời gian đăng"], "%m/%d/%Y %H:%M").replace(tzinfo=EXPORT_TZ).astimezone(VN)
    n = lambda column: number(row[column], row, column)
    return {
        "id": row["ID bài viết"], "title": row["Tiêu đề"].strip().splitlines()[0] if row["Tiêu đề"].strip() else "",
        "type": row["Loại bài viết"], "published": published.isoformat(timespec="minutes"),
        "duration": n("Thời lượng (giây)"), "views": n("Lượt xem"), "viewers": n("Người xem"),
        "impressions": n("Lượt hiển thị"), "watch_seconds": n("Số Giây xem"), "avg_watch": n("Số Giây xem trung bình"),
        "reactions": n("Cảm xúc"), "comments": n("Bình luận"), "shares": n("Lượt chia sẻ"), "saves": n("Lượt lưu"),
        "follows": n("Số người theo dõi thực"),
    }


def page(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    if not rows:
        sys.exit(f"{path}: no posts")
    missing = [c for c in REQUIRED if c not in rows[0]]
    if missing:
        sys.exit(f"{path}: missing columns {missing}")
    if {r["Ngày"] for r in rows} != {"Trọn đời"}:
        sys.exit(f"{path}: export the lifetime numbers (Ngày = Trọn đời)")
    names = {r["Tên Trang"] for r in rows}
    if len(names) != 1:
        sys.exit(f"{path}: more than one page: {names}")
    return names.pop(), sorted((post(r) for r in rows), key=lambda p: p["published"])


def main(date, pairs):
    out = ROOT / "data" / date
    out.mkdir(parents=True, exist_ok=True)
    for pair in pairs:
        handle, _, path = pair.partition("=")
        if handle not in NAMES or not path:
            sys.exit(f"expected <handle>=<csv> with a handle from {list(NAMES)}: {pair}")
        name, posts = page(path)
        snapshot = {"page": name, "exported": dt.datetime.fromtimestamp(pathlib.Path(path).stat().st_mtime, VN).isoformat(timespec="minutes"),
                    "posts": posts}
        (out / f"fb-{handle}.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=1))
        print(handle, name, len(posts), "posts")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])
