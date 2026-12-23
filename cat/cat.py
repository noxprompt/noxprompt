"""Runs the profile cat: reads activity, handles feed/pet issues, redraws the banners.

  python cat/cat.py update   process open "cat: feed" / "cat: pet" issues and redraw
  python cat/cat.py reply    thank the visitors and close their issues (run after the push)
"""
import datetime as dt
import json
import os
import random
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "cat" / "state.json"
DONE = Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "cat-done.json"
REPO = os.environ.get("GITHUB_REPOSITORY", "thanhtrungnguyen/thanhtrungnguyen")
OWNER = REPO.split("/")[0]
API = "https://api.github.com"
ACTIONS = {"cat: feed": "feed", "cat: pet": "pet"}
NOW = dt.datetime.now(dt.timezone.utc)


# ---------- GitHub ----------
def api(path, data=None, method=None):
    req = urllib.request.Request(
        API + path,
        data=json.dumps(data).encode() if data is not None else None,
        method=method,
        headers={
            "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def activity():
    """Return the number of days since the last contribution."""
    query = """query($login:String!){user(login:$login){
      contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    res = api("/graphql", {"query": query, "variables": {"login": OWNER}})
    if res.get("errors"):
        raise RuntimeError(res["errors"])
    user = res["data"]["user"]
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    days = [(dt.date.fromisoformat(d["date"]), d["contributionCount"]) for d in days]
    active = [d for d, n in days if n]
    today = NOW.date()
    return max(0, (today - max(active)).days) if active else 365


def visits():
    """Every open cat issue, oldest first. Titles are matched exactly, bodies are ignored."""
    issues = api(f"/repos/{REPO}/issues?state=open&per_page=100&sort=created&direction=asc")
    found = []
    for i in issues:
        action = ACTIONS.get(i["title"].strip().lower())
        login = i["user"]["login"]
        if action and "pull_request" not in i and re.fullmatch(r"[A-Za-z0-9-]{1,39}", login):
            found.append({"number": i["number"], "login": login, "action": action})
    return found


# ---------- Drawing ----------
CAT = ["............o..o", "o...........oooo", "o...........okok", "oo..........oowp",
       ".ooooooooooooooo", "..odoodoodooooo.", "..ooooooooooooo.", "..ooooooooowwo.."]
LEGS = (["..oo.......oo...", ".oo.........oo.."], ["...oo.....oo....", "....oo...oo....."])
ASLEEP = ["..........o..o..", "....ooooo.oooo..", "..oodoodooooooo.", ".oodoodoodokkokk",
          ".oooooooooooowpo", "oooooooooooooooo", "oddooooooooowwo.", ".oooooooooooooo."]
BUG = ([".g....g.", "..gggg..", ".gGggGg.", "ggggggkg", ".gGggGg.", "g..g..g."],
       [".g....g.", "..gggg..", ".gGggGg.", "ggggggkg", ".gGggGg.", ".g..g..g"])
BUDDY = ["gg........gg", "ggg......ggg", "gggggggggggg", "gggggggggggg", "ggKKgggggggg", "gggKKggggggg",
         "ggKKggKKKKgg", "gggggggggggg", ".gggggggggg."]
BUDDY_OPEN = [r if i not in (4, 5, 6) else ["ggKKggggKKgg", "gggKKggKKggg", "ggKKggggKKgg"][i - 4] for i, r in enumerate(BUDDY)]
BUDDY_LEGS = (["..gg.gg.gg..", ".gg..gg..gg."], ["..gg.gg.gg..", "..gg.gg.gg.."])
DUCK = ["...yyy..", "..yykyqq", "...yyyq.", "y..yyy..", "yyyyyyy.", "yyYYyyy.", ".yyyyy.."]
# Outfits: (rows above the head, pixel rows). Column 0 lines up with the left ear.
OUTFITS = {
    "santa": (3, ["......RRR.WW", "....RRRRRRWW", "...RRRRRR...", "...RRRRRR...", "..WWWWWWWW.."]),
    "tet": (2, ["....RRRR....", "..RRRRRRRR..", "..BBBBBBBB..", "..RRRRRRRR.."]),
    "halloween": (3, [".....GG.....", "......G.....", "..OOOOOOOO..", "..OdOOOOdO..", "..OOOOOOOO.."]),
}
ENVELOPE = ["RRRR", "RBBR", "RBBR", "RRRR", "RRRR"]
# First day of Tet in Vietnam. Add more years here.
TET = ["2027-02-06", "2028-01-26", "2029-02-13", "2030-02-02", "2031-01-23"]
FLY = (["bb...bb", "bBb.bBb", "bbbkbbb", ".bbkbb.", ".bB.Bb."],
       ["..b.b..", "..bkb..", "..bkb..", "..bkb..", "..b.b.."])
HEART = [".r.r.", "rrrrr", "rrrrr", ".rrr.", "..r.."]
FISH = [".ff...f", "ffffff.", "fkffff.", ".ff...f"]
INK = {"o": "#f4a259", "d": "#c9743a", "k": "#1a1530", "w": "#fff3e0", "p": "#ff7aa2",
       "g": "#7ee787", "K": "#0d1117", "y": "#ffd84d", "Y": "#e8b820", "q": "#ff8c2b",
       "R": "#d62839", "W": "#d5dce8", "O": "#ff8c2b", "G": "#3fa65a", "b": "#b565d9", "B": "#ffd166", "r": "#ff5c8a", "f": "#5db7de"}

THEMES = {
    "dark": dict(sky=("#15102b", "#43286b"), term="#0d0a1c", edge="#6b4fa0", cmd="#7ee787", text="#e6e1ff",
                 joke="#ff7aa2", think="#ffd166", ground="#0d0a1c", line="#7a55b8", note="#cdbdf0", web="#d8cff0"),
    "light": dict(sky=("#8fd3ff", "#e8f7ff"), term="#fffdf5", edge="#9cc7de", cmd="#1a7f37", text="#2b2440",
                  joke="#c2255c", think="#9a6700", ground="#6fbf5b", line="#4f9a41", note="#24523a", web="#7d8a99"),
}
MOODS = {
    "zoomies": ("zoomies. trung has been committing.", 8),
    "strolling": ("strolling. it has been quiet for a day or two.", 18),
    "napping": ("napping. wake me when there is a commit.", 0),
    "dusty": ("covered in cobwebs. has anyone seen trung?", 0),
}


def mood_for(idle):
    return "zoomies" if idle <= 1 else "strolling" if idle <= 3 else "napping" if idle < 30 else "dusty"


def season(day=None):
    day = day or (NOW + dt.timedelta(hours=7)).date()  # Vietnam time
    if any(-7 <= (day - dt.date.fromisoformat(t)).days <= 7 for t in TET):
        return "tet"
    if day.month == 12:
        return "santa"
    if day.month == 10 and day.day >= 15:
        return "halloween"
    return None


def px(rows, s):
    return '<g shape-rendering="crispEdges">' + "".join(
        f'<rect x="{x*s}" y="{y*s}" width="{s+.3:g}" height="{s+.3:g}" fill="{INK[c]}"/>'
        for y, r in enumerate(rows) for x, c in enumerate(r) if c in INK) + "</g>"


def flip(a, b, d):
    t = '<animate attributeName="opacity" values="{}" calcMode="discrete" dur="{}s" repeatCount="indefinite"/>'
    return f'<g>{a}{t.format("1;0", d)}</g><g opacity="0">{b}{t.format("0;1", d)}</g>'


def across(content, x, y, start, end, dur):
    return (f'<g transform="translate({x} {y})">{content}<animateTransform attributeName="transform" type="translate" '
            f'values="{start} {y};{end} {y}" dur="{dur}s" repeatCount="indefinite"/></g>')


def scenery(theme):
    rnd = random.Random(7)
    if theme == "dark":
        stars = "".join(
            f'<circle cx="{rnd.randint(10, 850)}" cy="{rnd.randint(8, 245)}" r="{rnd.choice([.8, 1.1, 1.6])}" fill="#fff" opacity=".6">'
            f'<animate attributeName="opacity" values=".7;.1;.7" dur="{rnd.uniform(2, 5):.1f}s" repeatCount="indefinite"/></circle>'
            for _ in range(60))
        return stars + ('<circle cx="765" cy="70" r="32" fill="#ffe9b8"/><circle cx="753" cy="62" r="6" fill="#f0d394"/>'
                        '<circle cx="775" cy="82" r="4" fill="#f0d394"/>')
    cloud = '<g fill="#fff"><rect y="12" width="84" height="18" rx="9"/><circle cx="28" cy="13" r="13"/><circle cx="50" cy="10" r="17"/></g>'
    flowers = "".join(
        f'<g transform="translate({rnd.randint(10, 845)} 306)"><rect x="1.5" width="1.5" height="7" fill="#4f9a41"/>'
        f'<circle cx="2" r="3" fill="{rnd.choice(["#ff7aa2", "#ffd166", "#ffffff"])}"/></g>' for _ in range(22))
    return ('<circle cx="765" cy="70" r="46" fill="#ffd166" opacity=".3"/><circle cx="765" cy="70" r="32" fill="#ffd166"/>'
            + across(cloud, 690, 120, -100, 880, 70) + across(cloud, 300, 4, -100, 880, 95) + flowers)


def animals(theme, mood, c):
    dur = MOODS[mood][1]
    prey = flip(px(BUG[0], 3), px(BUG[1], 3), .16 if dur == 8 else .4) if theme == "dark" else flip(px(FLY[0], 3), px(FLY[1], 3), .3)
    prey_y = 294 if theme == "dark" else 268
    if dur:
        cat = px(CAT, 4) + f'<g transform="translate(0 32)">{flip(px(LEGS[0], 4), px(LEGS[1], 4), .3 if dur == 8 else .7)}</g>'
        return across(prey, 560, prey_y, 150, 1000, dur) + across(cat, 440, 270, -80, 880, dur)
    zzz = "".join(
        f'<text x="{506+i*13}" y="{272-i*11}" font-family="monospace" font-weight="bold" font-size="{13+i*4}" fill="{c["note"]}">z'
        f'<animate attributeName="opacity" values="0;1;0" dur="3s" begin="{i*.6}s" repeatCount="indefinite"/></text>' for i in range(3))
    out = f'<g transform="translate(430 278)">{px(ASLEEP, 4)}</g>{zzz}' + across(prey, 640, prey_y, -60, 900, 30)
    if mood == "dusty":
        web = ('<g fill="none" stroke="{}" stroke-width="1.2" opacity=".8"><path d="M0 0L95 20M0 0L70 65M0 0L20 92"/>'
               '<path d="M32 7Q30 20 24 22Q18 28 7 31M62 13Q58 36 46 43Q34 54 13 61M88 19Q82 52 65 60Q48 78 18 85"/></g>').format(c["web"])
        out += web + f'<g transform="translate(860 0) scale(-1 1)">{web}</g><g transform="translate(428 276) scale(.42)">{web}</g>'
    return out


def banner(theme, mood, state, outfit=None):
    c = THEMES[theme]
    lines = [('$ claude "fix the bug"', "cmd", 0), ("* reading bug.js", "text", .9), ("* asking the duck", "text", .9),
             ("duck: quack", "think", 1.1), ("* great point. renaming bug to feature", "text", .9),
             ("done. 0 tests failed. there are 0 tests.", "cmd", .9), ("> how is the cat?", "cmd", .8),
             (MOODS[mood][0], "text", .6)]
    defs = text = ""
    now = .4
    for i, (s, kind, wait) in enumerate(lines):
        typed = s[0] in "$>"
        now += wait
        y, d, w = 76 + i * 20, .05 * len(s) if typed else .15, len(s) * 10 + 20
        # The full width is the default, so the text still shows where animation is off.
        defs += (f'<clipPath id="c{i}"><rect x="194" y="{y-15}" width="{w}" height="20"><animate attributeName="width" '
                 f'values="0;0;{w}" keyTimes="0;{now/(now+d):.4f};1" dur="{now+d:.2f}s"/></rect></clipPath>')
        text += f'<text x="198" y="{y}" fill="{c[kind]}" clip-path="url(#c{i})">{s.replace(">", "&gt;")}</text>'
        now += d
    # Thinking words take turns on the last row.
    words = ["purring", "chasing cursor", "knocking mug off desk", "napping on keyboard"]
    for i, word in enumerate(words):
        v = ";".join("1" if j == i else "0" for j in range(len(words)))
        text += (f'<text x="198" y="236" fill="{c["think"]}" opacity="{int(i == 0)}">~ {word}...'
                 f'<animate attributeName="opacity" values="{v}" calcMode="discrete" dur="10s" repeatCount="indefinite"/></text>')
    blink = ('<g>{}<animate attributeName="opacity" values="1;0" keyTimes="0;.8" calcMode="discrete" dur="4s" repeatCount="indefinite"/></g>'
             '<g opacity="0">{}<animate attributeName="opacity" values="0;1" keyTimes="0;.8" calcMode="discrete" dur="4s" repeatCount="indefinite"/></g>')
    text += (f'<g transform="translate(72 100)">{blink.format(px(BUDDY, 8), px(BUDDY_OPEN, 8))}'
             f'<g transform="translate(0 72)">{flip(px(BUDDY_LEGS[0], 8), px(BUDDY_LEGS[1], 8), .8)}</g>')
    if outfit:
        up, rows = OUTFITS[outfit]
        text += f'<g transform="translate(0 {-8 * up})">{px(rows, 8)}</g>'
        if outfit == "tet":
            text += f'<g transform="translate(88 52)">{px(ENVELOPE, 6)}</g>'
    text += (f'</g><g transform="translate(78 205)">{px(DUCK, 5)}</g>'
             f'<text x="126" y="222" font-size="13" fill="{c["think"]}">quack<animate attributeName="opacity" '
             'values="1;0" keyTimes="0;.5" calcMode="discrete" dur="4s" repeatCount="indefinite"/></text>')
    fed = state["last_fed"] and NOW - dt.datetime.fromisoformat(state["last_fed"]) < dt.timedelta(days=1)
    hearts = "".join(
        f'<g transform="translate({700+i*48} 205)" opacity="0">{px(HEART, 3)}<animate attributeName="opacity" values="0;1;0" dur="3s" '
        f'begin="{i*.8}s" repeatCount="indefinite"/></g>' for i in range(3)) if fed else ""
    stats = (f'<g transform="translate(696 150)">{px(FISH, 3)}</g><text x="726" y="161">fed {state["feeds"]}</text>'
             f'<g transform="translate(699 173)">{px(HEART, 3)}</g><text x="726" y="185">petted {state["pets"]}</text>')
    label = f"A coding session in a terminal, run by a small green creature and a rubber duck. His pixel cat is {mood}."
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 330" width="860" height="330" role="img" aria-label="{label}">
<defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c["sky"][0]}"/><stop offset="1" stop-color="{c["sky"][1]}"/></linearGradient><clipPath id="f"><rect width="860" height="330" rx="16"/></clipPath>{defs}</defs>
<g clip-path="url(#f)"><rect width="860" height="330" fill="url(#s)"/>{scenery(theme)}
<rect x="50" y="24" width="620" height="230" rx="10" fill="{c["term"]}" fill-opacity=".92" stroke="{c["edge"]}"/>
<circle cx="70" cy="42" r="5" fill="#ff7aa2"/><circle cx="87" cy="42" r="5" fill="#ffd166"/><circle cx="104" cy="42" r="5" fill="#7ee787"/>
<g font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="15">{text}<g fill="{c["note"]}">{stats}</g></g>{hearts}
<rect y="312" width="860" height="18" fill="{c["ground"]}"/><rect y="310" width="860" height="3" fill="{c["line"]}"/>
{animals(theme, mood, c)}
</g></svg>
'''


# ---------- Commands ----------
def visitors(state):
    if not state["recent"]:
        return "Nobody has visited the cat yet. You could be the first."
    verb = {"feed": "fed", "pet": "petted"}
    return "**Recent visitors:** " + " · ".join(
        f'[{v["login"]}](https://github.com/{v["login"]}) {verb[v["action"]]} the cat' for v in state["recent"])


def draw(state, idle):
    mood = mood_for(idle)
    (ROOT / "banner.svg").write_text(banner("dark", mood, state, season()), encoding="utf-8")
    (ROOT / "banner-light.svg").write_text(banner("light", mood, state, season()), encoding="utf-8")
    readme = ROOT / "README.md"
    old = readme.read_text(encoding="utf-8")
    new = re.sub(r"(<!-- cat:start -->\n).*?(\n<!-- cat:end -->)",
                 lambda m: m[1] + visitors(state) + m[2], old, flags=re.S)
    readme.write_text(new, encoding="utf-8")


def update():
    state = json.loads(STATE.read_text(encoding="utf-8"))
    done = visits()
    for v in done:
        state["feeds" if v["action"] == "feed" else "pets"] += 1
        if v["action"] == "feed":
            state["last_fed"] = NOW.isoformat(timespec="seconds")
        entry = {"login": v["login"], "action": v["action"]}
        state["recent"] = ([entry] + [r for r in state["recent"] if r["login"] != v["login"]])[:5]
    draw(state, activity())
    STATE.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    DONE.write_text(json.dumps(done), encoding="utf-8")


def reply():
    thanks = {"feed": "🐟 The cat ate it in one bite. Thank you!", "pet": "💜 Purring detected. Thank you!"}
    for v in json.loads(DONE.read_text(encoding="utf-8")):
        path = f"/repos/{REPO}/issues/{v['number']}"
        api(path + "/comments", {"body": thanks[v["action"]] + f"\n\nSee the cat at https://github.com/{OWNER} (it can take a few minutes to update)."})
        api(path, {"state": "closed"}, "PATCH")


if __name__ == "__main__":
    {"update": update, "reply": reply}[sys.argv[1]]()
