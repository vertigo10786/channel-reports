"""The Facebook tab of the weekly report, from data/<date>/fb-<handle>.json (tools/fb_import.py)."""
import datetime as dt
import html
import json
import statistics

esc = lambda s: html.escape(str(s), quote=True)


def num(n, digits=0):
    text = f"{n:,.{digits}f}"
    return text.replace(",", "\0").replace(".", ",").replace("\0", ".")


def in_week(posts, start, days=7):
    end = start + dt.timedelta(days=days)
    return [p for p in posts if start <= dt.date.fromisoformat(p["published"][:10]) < end]


def typical_watch(posts):
    """Median seconds watched and median share of the Reel watched, over Reels with views.
    A median, because one viewer looping a Reel nobody else saw can push its average past its length."""
    seen = [p for p in posts if p["views"] and p["duration"]]
    if not seen:
        return None, None
    return (statistics.median(p["avg_watch"] for p in seen),
            100 * statistics.median(p["avg_watch"] / p["duration"] for p in seen))


def summary_row(name, posts, start):
    this, last = in_week(posts, start), in_week(posts, start - dt.timedelta(days=7))
    avg, share = typical_watch(posts)
    cells = [len(last), sum(p["views"] for p in last), len(this), sum(p["views"] for p in this), sum(p["views"] for p in posts)]
    engage = [sum(p[k] for p in posts) for k in ("reactions", "comments", "shares", "follows")]
    return (f'<tr><td>{esc(name)}</td>' + "".join(f'<td class="num r">{num(c)}</td>' for c in cells)
            + f'<td class="num r">{"N/A" if avg is None else num(avg, 1) + " giây"}</td><td class="num r">{"N/A" if share is None else num(share, 1) + "%"}</td>'
            + "".join(f'<td class="num r">{num(c)}</td>' for c in engage) + "</tr>"), cells


def posts_table(posts):
    rows = "".join(
        f'<tr><td>{esc(p["title"])}</td><td class="num">{dt.datetime.fromisoformat(p["published"]).strftime("%d/%m %H:%M")}</td>'
        f'<td class="num r">{num(p["duration"])} giây</td><td class="num r">{num(p["views"])}</td>'
        f'<td class="num r">{num(p["avg_watch"], 1)} giây</td><td class="num r">{num(p["reactions"] + p["comments"] + p["shares"])}</td></tr>'
        for p in posts)
    total = sum(p["views"] for p in posts)
    rows += f'<tr><td><b>Tổng {len(posts)} Reel</b></td><td></td><td></td><td class="num r"><b>{num(total)}</b></td><td></td><td></td></tr>'
    return ('<div class="wrap"><table class="wow"><thead><tr><th>Reel</th><th>Đăng</th><th class="r">Dài</th><th class="r">Lượt xem</th>'
            f'<th class="r">Xem trung bình</th><th class="r">Cảm xúc + bình luận + chia sẻ</th></tr></thead><tbody>{rows}</tbody></table></div>')


def section(data_dir, names, start, label, prev_label, youtube):
    """The Facebook card, or "" when the week has no Facebook export. youtube: handle -> stats.json channel."""
    pages = {h: json.loads((data_dir / f"fb-{h}.json").read_text()) for h in names if (data_dir / f"fb-{h}.json").exists()}
    if not pages:
        return ""
    rows, per_page, totals = "", "", [0] * 5
    for h, snap in pages.items():
        row, cells = summary_row(names[h][0], snap["posts"], start)
        rows += row
        totals = [a + b for a, b in zip(totals, cells)]
        this = in_week(snap["posts"], start)
        yt = youtube.get(h, {}).get("this", {}).get("views")
        per_page += (f'<h3>{esc(names[h][0])}: Reel đăng {label}</h3>'
                     + (posts_table(this) if this else "<p>Không có Reel nào đăng trong tuần.</p>")
                     + (f'<p class="note">Cùng tuần, video mới trên YouTube có {num(yt)} lượt xem.</p>' if yt is not None else ""))
    rows += ('<tr><td><b>Tổng</b></td>' + "".join(f'<td class="num r"><b>{num(c)}</b></td>' for c in totals)
             + '<td></td><td></td><td></td><td></td><td></td><td></td></tr>')
    exported = dt.datetime.fromisoformat(next(iter(pages.values()))["exported"])
    head = ('<div class="wrap"><table class="wow"><thead><tr><th>Trang</th>'
            f'<th class="r">Reel {prev_label}</th><th class="r">Lượt xem Reel {prev_label}</th>'
            f'<th class="r">Reel {label}</th><th class="r">Lượt xem Reel {label}</th><th class="r">Lượt xem mọi Reel trong file</th>'
            '<th class="r">Thời gian xem (trung vị Reel)</th><th class="r">% thời lượng được xem (trung vị)</th>'
            '<th class="r">Cảm xúc</th><th class="r">Bình luận</th><th class="r">Chia sẻ</th><th class="r">Theo dõi mới</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>')
    return (f'<section class="card band-info" id="facebook"><h2>Facebook</h2>'
            f'<p class="note">Số liệu trọn đời của từng Reel, xuất từ Meta Business Suite ngày {exported.day}/{exported.month}/{exported.year}. '
            'Reel tuần trước có thêm 7 ngày để tích lượt xem, nên so hai tuần chỉ mang tính tham khảo. '
            'Từ tuần sau, mỗi tuần xuất một file thì tính được lượt xem tăng trong tuần như bên YouTube.</p>'
            f'{head}{per_page}</section>')
