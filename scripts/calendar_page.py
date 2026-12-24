#!/usr/bin/env python3
"""Put everything that's scheduled on one calendar page.

  calendar_page.py FOLDER [--out calendar.html] [--from 2027-01-04] [--days 28]

FOLDER holds one .csv for each place you post, with these columns:
  date,time,title,status,link        (time, status and link are optional)
The file name is the name on the calendar: "Email.csv" shows up as Email.
Times are shown the way you wrote them, so keep every file in one time zone.
Plain Python 3.9+, nothing to install, nothing leaves the computer.
"""
import argparse
import csv
import datetime
import html
import io
import re
import sys
from pathlib import Path

COLORS = ("#1f5fbf", "#b3261e", "#1d7a46", "#8a5300", "#6b3fa0", "#00697a", "#a02c6d", "#4d5358")


def read_text(path):
    """a file saved by Excel, Google Sheets or anything else, or a plain message"""
    try:
        raw = Path(path).expanduser().read_bytes()
    except OSError:
        sys.exit(f"STOPPED: I can't open {path}. Check the name and the folder.")
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", "replace")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", "replace")


def table(path):
    """rows of a CSV with commas, semicolons or tabs, blank rows kept"""
    text = read_text(path)
    first = text.lstrip().split("\n")[0]
    csv.field_size_limit(10 ** 9)
    got = list(csv.reader(io.StringIO(text, newline=""), delimiter=max(",;\t", key=first.count)))
    if got and not any(x.strip() for x in got[0]):
        sys.exit(f"STOPPED: the first line of {path} is empty. The column names go there.")
    return got


DONE = {"scheduled", "sent", "posted", "published", "live", "queued", "approved", "active", "on"}


def clock(x):
    """'9:30 AM', '21:30' or '9am' -> minutes after midnight. Blank -> None."""
    if not x.strip():
        return None
    m = re.fullmatch(r"\s*(\d{1,2})(?::(\d{2}))?(?::\d{2})?\s*([ap])?\.?m?\.?\s*", x.lower())
    if not m or (not m[2] and not m[3]):
        raise ValueError
    h, minute = int(m[1]), int(m[2] or 0)
    if minute > 59 or h > 23 or (m[3] and not 1 <= h <= 12):
        raise ValueError
    if m[3]:
        h = h % 12 + (12 if m[3] == "p" else 0)
    return h * 60 + minute


def say(t):
    return "" if t is None else f"{(t // 60 - 1) % 12 + 1}:{t % 60:02d} {'AM' if t < 720 else 'PM'}"


def load(folder):
    items, bad, zones, files = [], [], set(), sorted(Path(folder).expanduser().glob("*.csv"))
    for f in files:
        rows = table(f)
        head = [h.strip().lower() for h in rows[0]] if rows else []
        if "date" not in head:
            bad.append(f"{f.name}: no date column, so nothing from it is on the calendar")
            continue
        for n, cells in enumerate(rows[1:], 2):
            r = dict(zip(head, (c.strip() for c in cells)))
            if not any(r.values()):
                continue
            try:
                date, time = r.get("date", ""), r.get("time", "")
                both = re.fullmatch(r"(\d{4}-\d\d-\d\d)[T ](\d\d:\d\d)(.*)", date)
                if both:                                         # 2027-01-10T09:00 keeps its own time
                    date, time = both[1], time or both[2]
                    if re.search(r"Z|[+-]\d\d:?\d\d", both[3]):
                        zones.add(f.name)
                items.append({"day": datetime.date.fromisoformat(date), "time": clock(time),
                              "title": r.get("title") or "(no title)", "place": f.stem,
                              "status": r.get("status") or "scheduled", "link": r.get("link", "")})
            except ValueError:
                bad.append(f'{f.name} row {n}: I can\'t read "{r.get("date", "")} {r.get("time", "")}"')
    bad += [f"{z}: these times have a time zone code in them, like Z for UTC. I showed them as written. Check one against the tool."
            for z in sorted(zones)]
    return items, bad, [f.stem for f in files]


def look_twice(items, places, start, days):
    out = []
    spots = {}
    for i in items:
        if i["time"] is not None:
            spots.setdefault((i["day"], i["time"]), []).append(i)
        elif i["status"].lower() in DONE:
            out.append(f'{i["day"]:%b} {i["day"].day}: {i["place"]}, "{i["title"]}" has no time')
        if i["status"].lower() not in DONE:
            out.append(f'{i["day"]:%b} {i["day"].day}: {i["place"]}, "{i["title"]}" is {i["status"]}, so it won\'t go out by itself')
    for (day, t), same in spots.items():
        names = [i["place"] for i in same]
        for p in sorted(set(names)):
            if names.count(p) > 1:
                out.append(f"{day:%b} {day.day} at {say(t)}: {names.count(p)} things on {p} at the same time")
    end = start + datetime.timedelta(days=days)
    for p in places:
        if not any(i["place"] == p and start <= i["day"] < end for i in items):
            out.append(f"{p}: nothing in these {days} days. Is that right, or did the file not load?")
    return out


def page(items, bad, places, start, days):
    e = html.escape
    color = {p: COLORS[n % len(COLORS)] for n, p in enumerate(places)}
    first = start - datetime.timedelta(days=(start.weekday() + 1) % 7)
    end = start + datetime.timedelta(days=days)
    shown = [i for i in items if start <= i["day"] < end]
    cells = []
    day = first
    while day < end or day.weekday() != 6:
        todays = sorted((i for i in shown if i["day"] == day), key=lambda i: (i["time"] is None, i["time"] or 0, i["place"]))
        rows = []
        for i in todays:
            link = i["link"] if i["link"].startswith(("http://", "https://")) else ""
            title = f'<a href="{e(link)}">{e(i["title"])}</a>' if link else e(i["title"])
            draft = "" if i["status"].lower() in DONE else f' <em>{e(i["status"])}</em>'
            rows.append(f'<li style="border-color:{color[i["place"]]}"><b>{say(i["time"]) or "No time"}</b> '
                        f'<span style="color:{color[i["place"]]}">{e(i["place"])}</span><br>{title}{draft}</li>')
        off = "" if start <= day < end else " off"
        cells.append(f'<section class="day{off}{"" if rows else " none"}"><h2>{day:%a} {day:%b} {day.day}</h2><ul>{"".join(rows)}</ul></section>')
        day += datetime.timedelta(days=1)
    checks = bad + look_twice(shown, places, start, days)
    box = f'<div class="check"><h2>Look at these</h2><ul>{"".join(f"<li>{e(c)}</li>" for c in checks)}</ul></div>' if checks else ""
    last = end - datetime.timedelta(days=1)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Everything going out</title><style>
*{{box-sizing:border-box}}body{{font:15px/1.4 system-ui,sans-serif;margin:0;padding:24px;color:#1b1b1b;background:#fff}}
h1{{margin:0 0 4px;font-size:28px}}p{{margin:0 0 16px;color:#555}}ul{{list-style:none;margin:0;padding:0}}
.check{{border:1px solid #d9a400;background:#fff9e5;padding:12px 16px;margin:0 0 16px;border-radius:8px}}.check h2{{margin:0 0 4px;font-size:16px}}
.grid{{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:1px;background:#ddd;border:1px solid #ddd}}
.day{{background:#fff;padding:8px;min-height:110px}}.day h2{{font-size:13px;margin:0 0 6px;color:#555}}.off{{background:#f5f5f5}}
.day li{{border-left:4px solid;padding:2px 0 2px 8px;margin:0 0 8px;font-size:13px;overflow-wrap:anywhere}}a{{color:inherit}}em{{color:#b3261e}}
@media(max-width:800px){{body{{padding:16px}}.grid{{display:block;border:0;background:none}}.day{{min-height:0;border-bottom:1px solid #ddd;padding:12px 0}}
.day.none{{display:none}}.day h2{{font-size:16px;color:#1b1b1b}}.day li{{font-size:16px}}}}
</style></head><body><h1>Everything going out</h1>
<p>{start:%b} {start.day} to {last:%b} {last.day}, {last.year}. {len(shown)} things in {len(places)} places. Made {datetime.datetime.now():%b} {datetime.datetime.now().day} at {say(datetime.datetime.now().hour * 60 + datetime.datetime.now().minute)}.</p>
{box}<div class="grid">{"".join(cells)}</div></body></html>""", len(shown), checks


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder")
    p.add_argument("--out", default="calendar.html")
    p.add_argument("--from", dest="start", default=datetime.date.today().isoformat())
    p.add_argument("--days", type=int, default=28)
    a = p.parse_args()
    items, bad, places = load(a.folder)
    if not places:
        sys.exit(f"STOPPED: no .csv files in {a.folder}.")
    try:
        start = datetime.date.fromisoformat(a.start)
    except ValueError:
        sys.exit("STOPPED: --from needs a date like 2027-01-04.")
    if not (1 <= a.days <= 366 and 2000 <= start.year <= 2100):
        sys.exit("STOPPED: pick 1 to 366 days, starting on a real date.")
    if Path(a.out).suffix.lower() not in (".html", ".htm"):
        sys.exit("STOPPED: --out has to end in .html, so it never replaces one of your lists.")
    text, n, checks = page(items, bad, places, start, a.days)
    try:
        Path(a.out).expanduser().write_text(text, encoding="utf-8")
    except OSError:
        sys.exit(f"STOPPED: I can't save to {a.out}. Check that the folder exists.")
    print(f"{n} things on the calendar, saved to {a.out}")
    for p_ in places:
        print(f"  {p_}: {sum(i['place'] == p_ for i in items)} in the file")
    for c in checks:
        print("LOOK  " + c)


if __name__ == "__main__":
    main()
