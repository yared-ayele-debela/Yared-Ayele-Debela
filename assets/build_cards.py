#!/usr/bin/env python3
"""Draws the profile README cards as SVG files in ./assets (standard library only).

Real data:  GH_TOKEN=<token> PROFILE_USER=<login> python scripts/build_cards.py
Preview:    python scripts/build_cards.py --mock   (fake data, works offline)
"""
import argparse, json, math, os, random, sys, urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

USER = os.environ.get("PROFILE_USER", "yared-ayele-debela")
NAME = "Yared Debela"
ROLE = "Software engineer"
TAGLINE = ["I build backend systems and cloud-native apps,", "and the AI features that sit on top of them."]
CHIPS = ["Laravel + Spring Boot", "React + Next.js", "AWS + Docker"]
OUT = Path(__file__).resolve().parent.parent / "assets"
W = 880

# Aubergine and orange, the Ubuntu pairing.
C = dict(card="#1d1224", border="#3d2749", text="#f6eefb", muted="#a995b8", grid="#33223e",
         accent="#E95420", soft="#ff9a6b", bar="#4b2f59")
HEAT = ["#2d1c38", "#4e2d58", "#8d3b4d", "#E95420", "#ffb48b"]
LANG = {"PHP": "#9aa6e6", "JavaScript": "#f1e05a", "TypeScript": "#4c9aff", "Python": "#5fb0e0",
        "Java": "#f0a54b", "Blade": "#f7634a", "HTML": "#ff7b54", "CSS": "#b47cf0",
        "Shell": "#7ee787", "Dart": "#35d3d3", "Other": "#8c7f99"}
EXTRA = ["#e86fb0", "#6fe3b0", "#d6b3ff", "#ffd36f"]
FONT = "'Segoe UI','Ubuntu','Helvetica Neue',Arial,sans-serif"
DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
TODAY = datetime.now(timezone.utc).date()


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def t(x, y, s, size=13, fill=None, weight=400, anchor="start", spacing=None):
    sp = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill or C["text"]}" text-anchor="{anchor}"{sp}>{esc(s)}</text>')


def svg(w, h, body, title, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{esc(title)}"><title>{esc(title)}</title><defs>{defs}</defs>'
            f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="16" fill="{C["card"]}" stroke="{C["border"]}"/>'
            f'<g font-family="{FONT}">{body}</g></svg>')


def n(v):
    return f"{int(v):,}"


def lang_color(name, seen={}):
    if name in LANG:
        return LANG[name]
    if name not in seen:
        seen[name] = EXTRA[len(seen) % len(EXTRA)]
    return seen[name]


def smooth(pts, lo, hi):
    """Catmull-Rom spline as an SVG path, control points clamped to [lo, hi]."""
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, min(max(p1[1] + (p2[1] - p0[1]) / 6, lo), hi))
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, min(max(p2[1] - (p3[1] - p1[1]) / 6, lo), hi))
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d


# ---------------------------------------------------------------- data

def http(url, token=None, payload=None):
    headers = {"User-Agent": "profile-cards", "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"bearer {token}"
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=60) as r:
        return json.load(r)


def fetch_repos(user, token):
    out, page = [], 1
    while True:
        batch = http(f"https://api.github.com/users/{user}/repos?per_page=100&type=owner&page={page}", token)
        out += batch
        if len(batch) < 100:
            break
        page += 1
    return [dict(name=r["name"], created=datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")).date(),
                 stars=r["stargazers_count"], lang=r["language"] or "Other")
            for r in out if not r["fork"]]


CAL = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){createdAt
 contributionsCollection(from:$from,to:$to){totalCommitContributions totalPullRequestContributions
 totalRepositoryContributions restrictedContributionsCount
 contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""


def fetch_contributions(user, token):
    def q(a, b):
        d = http("https://api.github.com/graphql", token,
                 {"query": CAL, "variables": {"login": user, "from": a.isoformat() + "T00:00:00Z",
                                              "to": b.isoformat() + "T23:59:59Z"}})
        if d.get("errors"):
            raise RuntimeError(d["errors"])
        return d["data"]["user"]

    created = datetime.fromisoformat(q(TODAY - timedelta(days=1), TODAY)["createdAt"].replace("Z", "+00:00")).date()
    days, start = {}, created
    while start <= TODAY:  # the API allows at most one year per request
        end = min(start + timedelta(days=364), TODAY)
        coll = q(start, end)["contributionsCollection"]
        for w in coll["contributionCalendar"]["weeks"]:
            for dd in w["contributionDays"]:
                days[date.fromisoformat(dd["date"])] = dd["contributionCount"]
        start = end + timedelta(days=1)
    last = q(TODAY - timedelta(days=364), TODAY)["contributionsCollection"]
    kinds = [("Commits", last["totalCommitContributions"]), ("Pull requests", last["totalPullRequestContributions"]),
             ("New repos", last["totalRepositoryContributions"]), ("Private work", last["restrictedContributionsCount"])]
    return dict(days=days, created=created, kinds=kinds)


def mock_contributions():
    random.seed(7)
    days, d = {}, date(2022, 1, 1)
    while d <= TODAY:
        base = 0.04 if d.year < 2024 else 0.35 if d.year < 2026 else 0.55
        if d >= TODAY - timedelta(days=75):
            base = 0.9
        days[d] = int(random.expovariate(1 / (3 if base < .5 else 9))) if random.random() < base else 0
        d += timedelta(days=1)
    return dict(days=days, created=date(2022, 1, 1),
                kinds=[("Commits", 190), ("Pull requests", 29), ("New repos", 38), ("Private work", 2328)])


def mock_repos():
    random.seed(3)
    langs = ["PHP"] * 14 + ["JavaScript"] * 8 + ["TypeScript"] * 9 + ["Python"] * 6 + ["Java"] * 4 + ["Blade"] * 3 + ["Other"] * 6
    out = []
    for i, l in enumerate(langs):
        yr = random.choices([2022, 2023, 2024, 2025, 2026], [1, 4, 3, 5, 9])[0]
        d = date(yr, random.randint(1, 12), random.randint(1, 28))
        out.append(dict(name=f"repo-{i}", created=min(d, TODAY), stars=random.choice([0] * 6 + [1, 2, 5]), lang=l))
    return out


# ---------------------------------------------------------------- stats

def streaks(days):
    lo, hi = min(days), max(days)
    longest, run, run_start, d = (0, None, None), 0, None, lo
    while d <= hi:
        if days.get(d, 0) > 0:
            run += 1
            run_start = run_start or d
            if run > longest[0]:
                longest = (run, run_start, d)
        else:
            run, run_start = 0, None
        d += timedelta(days=1)
    d = TODAY if days.get(TODAY, 0) > 0 else TODAY - timedelta(days=1)  # today may still be empty
    cur = 0
    while days.get(d, 0) > 0:
        cur += 1
        d -= timedelta(days=1)
    return cur, longest


def short(d):
    return f"{d:%b} {d.day}, {d.year}"


# ---------------------------------------------------------------- cards

def hero(repos):
    h, body = 250, ""
    body += t(40, 66, ROLE, 15, C["soft"], 600)
    body += t(40, 124, NAME, 54, C["text"], 700, spacing=-1)
    body += t(40, 160, TAGLINE[0], 16, C["muted"]) + t(40, 183, TAGLINE[1], 16, C["muted"])
    x = 40
    for chip in CHIPS:
        cw = len(chip) * 7.6 + 28
        body += (f'<rect x="{x}" y="200" width="{cw:.0f}" height="28" rx="14" fill="none" stroke="{C["border"]}"/>'
                 + t(x + cw / 2, 218.5, chip, 12.5, C["text"], 500, "middle"))
        x += cw + 10
    rs = sorted(repos, key=lambda r: r["created"])
    if rs:
        x0, x1, yb, yt = 560, 838, 190, 70
        t0, t1 = rs[0]["created"].toordinal(), TODAY.toordinal()
        px = lambda dd: x0 + (dd.toordinal() - t0) / max(1, t1 - t0) * (x1 - x0)
        py = lambda c: yb - c / len(rs) * (yb - yt)
        path, c = f"M{x0},{yb}", 0
        for r in rs:
            path += f" L{px(r['created']):.1f},{py(c):.1f}"
            c += 1
            path += f" L{px(r['created']):.1f},{py(c):.1f}"
        path += f" L{x1},{py(c):.1f}"
        body += f'<path d="{path} L{x1},{yb} L{x0},{yb} Z" fill="url(#fade)"/>'
        body += f'<path d="{path}" fill="none" stroke="{C["accent"]}" stroke-width="2.2" stroke-linejoin="round"/>'
        body += f'<circle cx="{x1}" cy="{py(c):.1f}" r="5" fill="{C["soft"]}"/>'
        body += t(x1, py(c) - 14, f"{c} public repos", 13, C["text"], 700, "end")
        first = rs[0]["created"].year
        body += t(x0, 216, str(first), 11, C["muted"], 400, "start")
        for yr in range(first + 1, TODAY.year + 1):
            gx = px(date(yr, 1, 1))
            if gx - x0 > 26:
                body += t(gx, 216, str(yr), 11, C["muted"], 400, "middle")
    defs = (f'<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{C["accent"]}" '
            f'stop-opacity=".35"/><stop offset="1" stop-color="{C["accent"]}" stop-opacity="0"/></linearGradient>')
    return svg(W, h, body, f"{NAME}, {ROLE}. {len(rs)} public repositories.", defs)


def stats(days):
    last = {d: c for d, c in days.items() if d > TODAY - timedelta(days=365)}
    total = sum(last.values())
    cur, (lng, ls, le) = streaks(days)
    best_d = max(last, key=last.get)
    active = sum(1 for c in last.values() if c)
    body = t(40, 52, f"{n(total)} contributions in the last year", 22, weight=700)
    tiles = [("Current streak", f"{cur} days", "in a row"),
             ("Longest streak", f"{lng} days", f"{short(ls)} to {short(le)}" if ls else "none yet"),
             ("Best day", n(last[best_d]), short(best_d)),
             ("Active days", f"{active} of 365", f"{round(active / 365 * 100)}% of the last year")]
    tw = (W - 80 - 3 * 14) / 4
    for i, (a, b, c_) in enumerate(tiles):
        x = 40 + i * (tw + 14)
        body += (f'<rect x="{x:.1f}" y="74" width="{tw:.1f}" height="84" rx="12" fill="{C["grid"]}" opacity=".55"/>'
                 + t(x + 16, 98, a, 12.5, C["muted"]) + t(x + 16, 128, b, 25, weight=700)
                 + t(x + 16, 147, c_, 11.5, C["muted"]))
    nz = sorted(c for c in last.values() if c)
    q = [nz[int(len(nz) * p)] for p in (.25, .5, .75)] if nz else [1, 2, 3]
    lvl = lambda c: 0 if c == 0 else 1 + sum(c > v for v in q)
    start = TODAY - timedelta(days=364)
    start -= timedelta(days=(start.weekday() + 1) % 7)  # back to Sunday
    gx, gy, pitch = 74, 204, 14
    for i, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        body += t(gx - 10, gy + i * pitch + 9.5, name, 10.5, C["muted"], 400, "end")
    d, col, lastm = start, 0, None
    while d <= TODAY:
        if d.weekday() == 6 and (lastm != d.month) and d.day <= 7:
            body += t(gx + col * pitch, gy - 10, d.strftime("%b"), 10.5, C["muted"])
            lastm = d.month
        row = (d.weekday() + 1) % 7
        if d > TODAY - timedelta(days=365):
            body += (f'<rect x="{gx + col * pitch}" y="{gy + row * pitch}" width="11" height="11" rx="2.5" '
                     f'fill="{HEAT[lvl(last.get(d, 0))]}"/>')
        if row == 6:
            col += 1
        d += timedelta(days=1)
    lx = W - 40 - 5 * 14 - 62
    body += t(lx, 321, "Less", 10.5, C["muted"], 400, "end")
    for i, c_ in enumerate(HEAT):
        body += f'<rect x="{lx + 8 + i * 14}" y="312" width="11" height="11" rx="2.5" fill="{c_}"/>'
    body += t(lx + 8 + 5 * 14 + 4, 321, "More", 10.5, C["muted"])
    return svg(W, 340, body, f"{total} contributions in the last year; current streak {cur} days")


def monthly(days, created):
    months, d = [], date(created.year, created.month, 1)
    while d <= TODAY:
        months.append(d)
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    tot = Counter()
    for dd, c in days.items():
        tot[(dd.year, dd.month)] += c
    vals = [tot[(m.year, m.month)] for m in months]
    top = max(vals + [1])
    step = next(s * 10 ** e for e in range(0, 6) for s in (1, 2, 2.5, 5) if s * 10 ** e * 4 >= top)
    ymax = step * 4
    x0, x1, yt, yb = 78, W - 40, 112, 262
    px = lambda i: x0 + i / max(1, len(months) - 1) * (x1 - x0)
    py = lambda v: yb - v / ymax * (yb - yt)
    body = t(40, 50, "Contributions per month", 22, weight=700)
    body += t(40, 72, f"{n(sum(vals))} contributions since {months[0]:%B %Y}. Yearly totals sit under each year.", 12.5, C["muted"])
    for k in range(5):
        v = k * step
        body += (f'<line x1="{x0}" x2="{x1}" y1="{py(v):.1f}" y2="{py(v):.1f}" stroke="{C["grid"]}"/>'
                 + t(x0 - 10, py(v) + 4, n(v), 11, C["muted"], 400, "end"))
    pts = [(px(i), py(v)) for i, v in enumerate(vals)]
    curve = smooth(pts, yt - 6, yb)
    body += f'<path d="{curve} L{pts[-1][0]:.1f},{yb} L{pts[0][0]:.1f},{yb} Z" fill="url(#mfade)"/>'
    body += f'<path d="{curve}" fill="none" stroke="{C["accent"]}" stroke-width="2.4"/>'
    pi = vals.index(top)
    body += f'<circle cx="{pts[pi][0]:.1f}" cy="{pts[pi][1]:.1f}" r="4.5" fill="{C["soft"]}"/>'
    anchor = "end" if pts[pi][0] > W - 160 else "middle"
    body += t(pts[pi][0] + (6 if anchor == "end" else 0), pts[pi][1] - 12, f"{n(top)} in {months[pi]:%b %Y}", 12, C["text"], 700, anchor)
    for yr in sorted({m.year for m in months}):
        i = next(i for i, m in enumerate(months) if m.year == yr)
        total = sum(v for m, v in zip(months, vals) if m.year == yr)
        body += (f'<line x1="{px(i):.1f}" x2="{px(i):.1f}" y1="{yb}" y2="{yb + 5}" stroke="{C["muted"]}"/>'
                 + t(px(i) + 6, yb + 20, str(yr), 12, C["muted"]) + t(px(i) + 6, yb + 38, n(total), 12.5, C["text"], 700))
    defs = (f'<linearGradient id="mfade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{C["accent"]}" '
            f'stop-opacity=".35"/><stop offset="1" stop-color="{C["accent"]}" stop-opacity="0"/></linearGradient>')
    return svg(W, 324, body, f"Contributions per month, peak {n(top)} in {months[pi]:%B %Y}", defs)


def rhythm(days, kinds):
    last = {d: c for d, c in days.items() if d > TODAY - timedelta(days=365)}
    wk = [0] * 7
    for d, c in last.items():
        wk[(d.weekday() + 1) % 7] += c
    best = wk.index(max(wk))
    body = t(40, 50, f"Busiest on {DAYS[best]}s", 22, weight=700) + t(40, 72, "Contributions by weekday, last year", 12.5, C["muted"])
    bw, gap, base, hmax = 38, 14, 236, 122
    for i, v in enumerate(wk):
        x, hh = 46 + i * (bw + gap), max(4, v / max(wk) * hmax)
        body += (f'<rect x="{x}" y="{base - hh:.1f}" width="{bw}" height="{hh:.1f}" rx="6" '
                 f'fill="{C["accent"] if i == best else C["bar"]}"/>'
                 + t(x + bw / 2, base - hh - 8, n(v), 11.5, C["text"], 700, "middle")
                 + t(x + bw / 2, base + 20, DAYS[i][:3], 11.5, C["muted"], 400, "middle"))
    body += t(520, 50, "What the year was made of", 22, weight=700) + t(520, 72, "Contributions by type, last year", 12.5, C["muted"])
    mx = max(v for _, v in kinds) or 1
    for i, (label, v) in enumerate(kinds):
        y = 122 + i * 40
        bwid = max(5, v / mx * 150)
        body += (t(628, y + 4, label, 12.5, C["muted"], 400, "end")
                 + f'<rect x="642" y="{y - 11}" width="{bwid:.1f}" height="22" rx="6" fill="{C["accent"] if v == mx else C["bar"]}"/>'
                 + t(642 + bwid + 10, y + 4, n(v), 12.5, C["text"], 700))
    return svg(W, 280, body, f"Busiest weekday: {DAYS[best]}. Contributions by type in the last year.")


def swarm(items, x0, x1, t0, t1, ymid):
    placed = []
    for it in sorted(items, key=lambda i: i["date"]):
        x = x0 + (it["date"].toordinal() - t0) / max(1, t1 - t0) * (x1 - x0)
        r, k = it["r"], 0
        while True:
            dy = 0 if k == 0 else (k + 1) // 2 * 1.5 * (1 if k % 2 else -1)
            if all((x - px) ** 2 + (ymid + dy - py) ** 2 >= (r + pr + 1.2) ** 2 for px, py, pr in placed):
                break
            k += 1
        placed.append((x, ymid + dy, r))
        it["x"], it["y"] = x, ymid + dy
    return items


def shape(repos):
    x0, x1, ymid, ybase = 56, W - 56, 178, 262
    rs = sorted(repos, key=lambda r: r["created"])
    t0, t1 = date(rs[0]["created"].year, 1, 1).toordinal(), date(TODAY.year + 1, 1, 1).toordinal()
    items = swarm([dict(r, date=r["created"], r=3.6 + min(6, math.sqrt(r["stars"]) * 2.2)) for r in rs], x0, x1, t0, t1, ymid)
    body = t(40, 50, "Every public repo, by the day it started", 20, weight=700)
    body += t(40, 71, "One dot per repository. Colour is its main language; bigger dots have more stars.", 12.5, C["muted"])
    top = [l for l, _ in Counter(r["lang"] for r in rs).most_common(5)]
    lx = 40
    for l in top + (["Other"] if "Other" not in top else []):
        body += f'<circle cx="{lx + 5}" cy="96" r="5" fill="{lang_color(l)}"/>' + t(lx + 16, 100, l, 12, C["muted"])
        lx += 34 + len(l) * 7
    for yr in range(rs[0]["created"].year, TODAY.year + 2):
        gx = x0 + (date(yr, 1, 1).toordinal() - t0) / (t1 - t0) * (x1 - x0)
        body += (f'<line x1="{gx:.1f}" x2="{gx:.1f}" y1="118" y2="{ybase}" stroke="{C["grid"]}"/>'
                 + t(gx, ybase + 20, str(yr), 11.5, C["muted"], 400, "middle"))
    body += f'<line x1="{x0}" x2="{x1}" y1="{ybase}" y2="{ybase}" stroke="{C["border"]}"/>'
    for it in items:
        c = lang_color(it["lang"] if it["lang"] in top else "Other")
        body += f'<circle cx="{it["x"]:.1f}" cy="{it["y"]:.1f}" r="{it["r"]:.1f}" fill="{c}" fill-opacity=".92"/>'
    mo = Counter((r["created"].year, r["created"].month) for r in rs)
    (py_, pm), cnt = mo.most_common(1)[0]
    pxs = [i["x"] for i in items if (i["date"].year, i["date"].month) == (py_, pm)]
    cx = sum(pxs) / len(pxs)
    a = "end" if cx > W - 150 else "middle"
    body += t(cx + (14 if a == "end" else 0), 122, f"{cnt} repos in {date(py_, pm, 1):%B %Y}", 12, C["text"], 700, a)
    star = max(items, key=lambda i: i["stars"])
    if star["stars"] > 0:
        lx_, ly_ = star["x"] - 70, ybase - 14
        body += (f'<line x1="{star["x"]:.1f}" y1="{star["y"] + star["r"]:.1f}" x2="{lx_ + 56:.1f}" y2="{ly_ - 10}" stroke="{C["muted"]}" stroke-width=".8"/>'
                 + t(lx_ + 56, ly_ + 2, f'{star["name"]} · {star["stars"]} star' + ("s" if star["stars"] != 1 else ""), 11.5, C["text"], 400, "end"))
    return svg(W, 300, body, f"{len(rs)} public repositories by creation date and language")


def numbers(repos, created):
    stars = sum(r["stars"] for r in repos)
    first = min([created.year] + [r["created"].year for r in repos])
    tiles = [(n(len(repos)), "public repos"), (n(sum(r["created"].year == TODAY.year for r in repos)), f"started in {TODAY.year}"),
             (n(stars), "stars"), (str(max(1, TODAY.year - first)), f"years, since {first}")]
    body = t(40, 50, "By the numbers", 20, weight=700)
    for i, (v, lab) in enumerate(tiles):
        x, y = 40 + (i % 2) * 168, 74 + (i // 2) * 96
        body += (f'<rect x="{x}" y="{y}" width="156" height="84" rx="12" fill="{C["grid"]}" opacity=".55"/>'
                 + t(x + 16, y + 40, v, 32, weight=700) + t(x + 16, y + 64, lab, 12.5, C["muted"]))
    cnt = Counter(r["lang"] for r in repos)
    named = [(l, v) for l, v in cnt.most_common() if l != "Other"]
    rows = named[:5]
    rest = sum(v for _, v in named[5:]) + cnt.get("Other", 0)
    if rest:
        rows.append(("Other", rest))
    mx = max(v for _, v in rows)
    body += t(440, 50, "Main language per repo", 20, weight=700)
    for i, (l, v) in enumerate(rows):
        y = 92 + i * 33
        bwid = max(5, v / mx * 280)
        body += (t(528, y + 4, l, 12.5, C["muted"], 400, "end")
                 + f'<rect x="542" y="{y - 11}" width="{bwid:.1f}" height="22" rx="6" fill="{lang_color(l)}"/>'
                 + t(542 + bwid + 10, y + 4, n(v), 12.5, C["text"], 700))
    return svg(W, 300, body, f"{len(repos)} public repos, {stars} stars")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true", help="fake data, no network, for a preview")
    a = ap.parse_args()
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not a.mock and not token:
        sys.exit("Set GH_TOKEN to a token that can read your profile (see README for setup).")
    repos = mock_repos() if a.mock else fetch_repos(USER, token)
    data = mock_contributions() if a.mock else fetch_contributions(USER, token)
    OUT.mkdir(exist_ok=True)
    cards = dict(hero=hero(repos), stats=stats(data["days"]), monthly=monthly(data["days"], data["created"]),
                 rhythm=rhythm(data["days"], data["kinds"]), shape=shape(repos), numbers=numbers(repos, data["created"]))
    for name, s in cards.items():
        (OUT / f"{name}.svg").write_text(s, encoding="utf-8")
    print("wrote", ", ".join(f"{k}.svg" for k in cards))


if __name__ == "__main__":
    main()
