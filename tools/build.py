"""Build the public weekly report page from stats.json and notes.json.

Usage: python3 tools/build.py
Reads stats.json (tools/stats.py) and notes.json (written by the routine) from the
working directory, writes bao-cao-kenh-<days>-<month>.html in the repo root and adds
it to index.html. Every text from notes.json or a video title is HTML-escaped here.

notes.json:
{"leader": {"good": [str], "bad": [str], "next": [str]},
 "channels": {"<handle>": {"comments": [{"kind": "data"|"hypo", "text": str}],
                           "plan": [{"day": str, "title": str, "thumb": str}]}}}
"""
import datetime as dt
import html
import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from stats import NAMES  # noqa: E402
from fb_section import section as facebook_section  # noqa: E402

esc = lambda s: html.escape(str(s), quote=True)
CHIPS = {"data": ("c-data", "Có số liệu"), "hypo": ("c-hypo", "Giả thuyết")}


def num(n, digits=0):
    text = f"{n:,.{digits}f}"
    return text.replace(",", "\0").replace(".", ",").replace("\0", ".")


def pct(new, old):
    return None if not old else (new / old - 1) * 100


def trend(p):
    if p is None:
        return '<span class="trend neutral">N/A</span>'
    cls = "watch" if abs(p) < 10 else ("good" if p > 0 else "bad")
    arrow = "→" if abs(p) < 0.05 else ("▲" if p > 0 else "▼")
    return f'<span class="trend {cls}">{arrow} {p:+.1f}%</span>'.replace(".", ",")


def row(label, old, new, digits=0, sub=""):
    delta = None if old is None or new is None else new - old
    p = None if old is None or new is None else pct(new, old)
    cell = lambda v: "N/A" if v is None else num(v, digits)
    diff = "N/A" if delta is None else f"{delta:+,.{digits}f}".replace(",", "\0").replace(".", ",").replace("\0", ".")
    sub_html = f'<div class="sub">{esc(sub)}</div>' if sub else ""
    return (f'<tr><td>{esc(label)}{sub_html}</td><td class="num r">{cell(old)}</td><td class="num r">{cell(new)}</td>'
            f'<td class="num r">{diff}</td><td class="num r">{"N/A" if p is None else f"{p:+.1f}%".replace(".", ",")}</td><td>{trend(p)}</td></tr>')


def label_of(meta):
    start, end = dt.date.fromisoformat(meta["start"]), dt.date.fromisoformat(meta["end"])
    if start.month == end.month:
        return f"{start.day}–{end.day}/{end.month}", f"{start.day:02d}-{end.day:02d}-{end.month:02d}"
    return f"{start.day}/{start.month}–{end.day}/{end.month}", f"{start:%d-%m}-{end:%d-%m}"


def box(cls, title, items):
    lis = "".join(f"<li>{esc(i)}</li>" for i in items)
    return f'<div class="box {cls}"><h3>{title}</h3><ul>{lis}</ul></div>'


def network_table(channels, label, prev_label):
    this = lambda key: sum(c["this"][key] for c in channels.values())
    last = lambda key: sum(c["last"][key] for c in channels.values())
    med = lambda which: (round(statistics.median([r for c in channels.values() for r in c[which]["rates"]]), 1)
                         if any(c[which]["rates"] for c in channels.values()) else None)
    best = lambda which: max([c[which]["best"] for c in channels.values() if c[which]["best"] is not None], default=None)
    public = [c for c in channels.values() if c["subs_new"] and c["subs_old"]]
    total = lambda key: (None if any(c.get(key) is None for c in channels.values())
                        else sum(c[key] for c in channels.values()))
    rows = [
        row("Video đăng trong tuần", last("n"), this("n")),
        row("Tổng lượt xem trong tuần", total("week_views_last"), total("week_views"), 0,
            "Lượt xem cả tuần của mọi video, cũ và mới: tổng lượt xem các video lần đo này trừ lần đo trước."),
        row("Tổng lượt xem cả kênh", total("all_views_last"), total("all_views"), 0, "Tổng lượt xem tất cả video của 6 kênh lúc đo."),
        row("Trung vị lượt xem/ngày", med("last"), med("this"), 1, "Chỉ video đã đủ 1 ngày. Toàn mạng."),
        row("Video tốt nhất, lượt/ngày", best("last"), best("this"), 1),
        row("Lượt thích (video mới)", last("likes"), this("likes")),
        row("Bình luận (video mới)", last("comments"), this("comments")),
        row("Người đăng ký các kênh công khai", sum(c["subs_old"] for c in public), sum(c["subs_new"] for c in public), 0, "Chỉ kênh hiện số người đăng ký."),
    ]
    return (f'<div class="wrap"><table class="wow"><caption>Cả {len(channels)} kênh</caption><thead><tr><th>Chỉ số</th><th class="r">Tuần trước<br>{prev_label}</th>'
            f'<th class="r">Tuần này<br>{label}</th><th class="r">Chênh lệch</th><th class="r">% thay đổi</th><th>Đánh giá</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def channel_section(handle, stats, notes, label):
    name, lang = NAMES[handle]
    a, b = stats["this"], stats["last"]
    top = max((v["views"] for v in stats["w1"]), default=1) or 1
    videos = "".join(
        f'<tr><td>{esc(v["title"])}</td><td class="num">{esc(v["date"])}</td><td class="num r">{num(v["age"], 1)}</td>'
        f'<td><div class="vc"><span class="bar" style="width:{max(3, int(150 * v["views"] / top))}px"></span><span class="num">{v["views"]}</span></div></td>'
        f'<td class="num r">{"mới" if v["vpd"] is None else num(v["vpd"], 1)}</td></tr>'
        for v in stats["w1"])
    new_total = sum(v["views"] for v in stats["w1"])
    videos += f'<tr><td><b>Tổng {len(stats["w1"])} video mới</b></td><td></td><td></td><td class="num"><b>{num(new_total)}</b></td><td></td></tr>'
    older_total = stats["week_views"] - new_total if stats.get("week_views") is not None else None
    shown = stats["older"][:5]
    older = "".join(
        f'<tr><td>{esc(v["title"])}</td><td class="num">{esc(v["date"])}</td><td class="num r">{num(v["before"])}</td>'
        f'<td class="num r">{num(v["views"])}</td><td class="num r">+{num(v["views"] - v["before"])}</td></tr>' for v in shown)
    if older_total is not None:
        rest = older_total - sum(v["views"] - v["before"] for v in shown)
        if len(stats["older"]) > len(shown) or rest:
            older += (f'<tr><td>{len(stats["older"]) - len(shown)} video cũ khác</td><td></td><td></td><td></td>'
                      f'<td class="num r">{"+" if rest >= 0 else ""}{num(rest)}</td></tr>')
        older += f'<tr><td><b>Tổng video cũ</b></td><td></td><td></td><td></td><td class="num r"><b>+{num(older_total)}</b></td></tr>'
        older_html = (f'<h3>Video cũ tăng view trong tuần</h3><div class="wrap"><table class="wow"><thead><tr><th>Tiêu đề</th><th>Đăng</th>'
                      f'<th class="r">Lần đo trước</th><th class="r">Lần đo này</th><th class="r">Tăng</th></tr></thead><tbody>{older}</tbody></table></div>'
                      f'<p class="note">Tổng lượt xem trong tuần = video mới {num(new_total)} + video cũ {num(older_total)} = {num(stats["week_views"])}.</p>')
    else:
        older_html = ""
    compare = "".join([row("Video đăng", b["n"], a["n"]), row("Tổng lượt xem trong tuần", stats.get("week_views_last"), stats.get("week_views")),
                       row("Tổng lượt xem cả kênh", stats.get("all_views_last"), stats.get("all_views")),
                       row("Trung vị lượt xem/ngày", b["med"], a["med"], 1)])
    subs = lambda s: "ẩn" if not s else str(s)
    comments = "".join(
        f'<li><span class="chip {CHIPS[c["kind"]][0]}">{CHIPS[c["kind"]][1]}</span> {esc(c["text"])}</li>' for c in notes["comments"])
    plan = "".join(f'<tr><td>{esc(p["day"])}</td><td>{esc(p["title"])}</td><td>{esc(p["thumb"])}</td></tr>' for p in notes["plan"])
    return (f'<section class="card band-info"><h2>{name} <span class="chip c-new">{lang}</span></h2>'
            f'<p class="note">{esc(stats["videos"])} · tổng {num(stats["all_views"])} lượt xem · người đăng ký: {subs(stats["subs_old"])} → {subs(stats["subs_new"])} · '
            f'{stats["shorts"]} Short trên YouTube.</p>'
            f'<h3>So với tuần trước</h3><div class="wrap"><table class="wow"><thead><tr><th>Chỉ số</th><th class="r">Tuần trước</th><th class="r">Tuần này</th>'
            f'<th class="r">Chênh</th><th class="r">%</th><th>Đánh giá</th></tr></thead><tbody>{compare}</tbody></table></div>'
            f'<h3>Video đăng {label}</h3><div class="wrap"><table id="videos"><thead><tr><th>Tiêu đề</th><th>Đăng</th><th class="r">Ngày tuổi</th><th>Lượt xem</th><th class="r">Lượt/ngày</th></tr></thead><tbody>{videos}</tbody></table></div>{older_html}'
            f'<h3>Nhận xét</h3><ul>{comments}</ul>'
            f'<h3>Kế hoạch tuần tới</h3><div class="wrap"><table class="ideas"><thead><tr><th>Ngày đăng</th><th>Tiêu đề</th><th>Chữ trên thumbnail</th></tr></thead><tbody>{plan}</tbody></table></div></section>')


def add_to_index(index, filename, label):
    text = index.read_text()
    if filename in text:
        return
    index.write_text(text.replace("<ul>\n", f'<ul>\n<li><a href="{filename}">Tuần {label}/{dt.date.today().year}</a></li>\n', 1))


def main():
    data = json.loads(pathlib.Path("stats.json").read_text())
    notes = json.loads(pathlib.Path("notes.json").read_text())
    meta, channels = data["meta"], data["channels"]
    for handle in channels:
        if handle not in notes["channels"]:
            sys.exit(f"notes.json has no entry for {handle}")
    label, slug = label_of(meta)
    prev = dt.date.fromisoformat(meta["start"]) - dt.timedelta(days=7)
    prev_end = dt.date.fromisoformat(meta["start"]) - dt.timedelta(days=1)
    prev_label = f"{prev.day}–{prev_end.day}/{prev_end.month}" if prev.month == prev_end.month else f"{prev.day}/{prev.month}–{prev_end.day}/{prev_end.month}"
    year = meta["end"][:4]
    missing = "".join(f"<li>{esc(NAMES[h][0])}: không lấy được số liệu tuần này.</li>" for h in data["missing"])
    leader = "".join([box("good", "▲ Cải thiện so với tuần trước", notes["leader"]["good"]),
                      box("bad", "▼ Giảm sút, chưa đạt kỳ vọng", notes["leader"]["bad"]),
                      box("next", "➜ Định hướng tuần tới", notes["leader"]["next"])])
    sections = "".join(channel_section(h, s, notes["channels"][h], label) for h, s in channels.items())
    css = (ROOT / "tools" / "style.css").read_text()
    facebook = facebook_section(ROOT / "data" / meta["measured"], NAMES, dt.date.fromisoformat(meta["start"]), label, prev_label, channels)
    measured = dt.date.fromisoformat(meta["measured"])
    page = f'''<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Báo cáo kênh {label}</title>
<style>
{css}</style></head><body><main><header><h1>Báo cáo {len(channels)} kênh quiz, {label}/{year}</h1><p>Số liệu công khai lấy sáng {measured.day}/{measured.month}/{measured.year} (giờ Việt Nam), so với lần lấy sáng {dt.date.fromisoformat(meta["previous"]).day}/{dt.date.fromisoformat(meta["previous"]).month}. Video đăng từ thứ Hai đến Chủ nhật của tuần. Video chưa đủ 1 ngày ghi &quot;mới&quot; thay vì lượt/ngày. Chỉ tính video dài đăng lên YouTube.</p></header>
<section class="card band-info" id="leader"><h2>Weekly Summary cho Leader</h2><p class="note">So sánh tuần {label} với tuần {prev_label}. Mọi con số lấy từ số liệu công khai của YouTube; chỗ không có số liệu ghi N/A.</p>{f"<ul>{missing}</ul>" if missing else ""}<div class="leader">{leader}</div></section>
<section class="card band-info" id="wow"><h2>So sánh tuần trước và tuần này</h2><p class="note">% thay đổi = (tuần này − tuần trước) ÷ tuần trước. Xanh là tốt lên, đỏ là xấu đi, cam là thay đổi dưới 10%.</p>{network_table(channels, label, prev_label)}</section>
{sections}
{facebook}
<section class="card"><h2>Cách lấy số liệu và giới hạn</h2><ul><li>Số liệu công khai của YouTube, không cần đăng nhập kênh. Không thấy chia sẻ, CTR, thời gian xem, nguồn traffic.</li><li>Lượt/ngày = lượt xem ÷ số ngày từ lúc đăng đến lúc đo; chỉ tính video đủ 1 ngày.</li><li>Mẫu nhỏ: chênh vài chục lượt là nhiễu; nhận định ghi &quot;giả thuyết&quot; cần thêm tuần để xác nhận.</li></ul></section>
</main></body></html>
'''
    filename = f"bao-cao-kenh-{slug}.html"
    (ROOT / filename).write_text(page)
    add_to_index(ROOT / "index.html", filename, label)
    print(filename)


if __name__ == "__main__":
    main()
