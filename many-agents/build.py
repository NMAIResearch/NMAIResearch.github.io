"""Build the page "A day with many AI agents" in English and Hungarian from day.json and texts.json.

    python3 build.py           write both pages
    python3 build.py --check   write nothing; exit 1 if a page differs from its data

day.json was counted once from the records of one day and does not change. Its times are minutes from the start of the picture, 0 to 1440.
No number is typed in texts.json. A row whose messages or compactions are null has them counted in the totals, but not drawn. Python standard library only.
"""
import html, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = "https://nmairesearch.com"
SLUG = "many-agents"
GROUPS = {"lead": ["manager", "readers"], "write": ["prices", "papers", "website", "water", "counting", "shelf", "law", "plans", "course"],
          "tools": ["checks", "tools", "repairs", "flash"], "games": ["racing", "sports", "keyboard", "small", "new_a", "new_b", "new_c"],
          "pictures": ["visuals", "moving", "video", "cutter"]}
NARROWEST = 0.25  # per cent of the width: shorter work is drawn this wide
NEAR = 10  # minutes: checks that said no closer together than this share one cross, with their number
e = html.escape


def number(value, lang):
    text = f"{value:,}"
    if lang == "en":
        return text
    whole, _, rest = text.partition(".")
    whole = whole.replace(",", "") if len(whole) <= 5 else whole.replace(",", "\u00a0")
    return whole + ("," + rest if rest else "")


def values(day, lang):
    n = dict(day["counts"])
    n.update(hours=day["minutes"] // 60, first=0, join=day["join"], card_hours=round(n["card_minutes"] / 60, 1))
    pair = day["paired_test"]  # from the README of checkpoint-compact-example, not from this day
    n.update(test_right=sum(pair["with_notes"]), test_right_without=sum(pair["without"]), test_questions=pair["questions"] * len(pair["with_notes"]))
    return {**{k: number(v, lang) for k, v in n.items()}, "feedback": "../feedback/"}


def pct(minutes, day):
    return f"{100 * minutes / day['minutes']:.2f}".rstrip("0").rstrip(".")


def bars(spans, kind, y, height, day):
    return "".join(f'<rect class="{kind}" x="{pct(a, day)}%" y="{y}" width="{max(float(pct(b - a, day)), NARROWEST):g}%" height="{height}"/>' for a, b in spans)


def crosses(stops, day):
    groups = []
    for m in stops:
        if groups and m - groups[-1][0] < NEAR:
            groups[-1][1] += 1
        else:
            groups.append([m, 1])
    return "".join(f'<svg x="{pct(m, day)}%" y="19" overflow="visible"><path class="halo" d="M-4-4 4 4M4-4-4 4"/><path class="no" d="M-4-4 4 4M4-4-4 4"/>'
                   + (f'<text y="17" text-anchor="middle">{n}</text>' if n > 1 else "") + "</svg>" for m, n in groups)


def size(row, k, t, p, lang):
    if row[k] is None:
        return t["not_drawn"].format_map(p) if k == "compactions" else t["not_shown"]
    return number(len(row[k]), lang)


GRID = "".join(f'<svg x="{x}%" overflow="visible"><path class="grid" d="M0 0V28"/></svg>' for x in (0, 25, 50, 75, 100))


COLUMNS = ("card", "jobs", "messages", "stops", "compactions")
COMPACTED = '<path class="compacted" d="M0-5 3 0 0 5-3 0Z"/>'  # a hollow diamond, in a line of its own above the messages


def lane(row, t, p, day, lang):
    name = t["lanes"][row["id"]]
    said = t["lane_label"].format(name=name, **{k: size(row, k, t, p, lang) for k in COLUMNS})
    dots = "".join(f'<circle cx="{pct(m, day)}%" cy="6" r="2"/>' for m in row["messages"] or [])
    marks = "".join(f'<svg x="{pct(m, day)}%" y="-7" overflow="visible">{COMPACTED}</svg>' for m in row["compactions"] or [])
    return (f'<li class="lane{" said-no" if row["stops"] else ""}{" has-compactions" if marks else ""}" id="lane-{row["id"]}"><span class="name">{e(name)}</span><svg role="img" aria-label="{e(said)}">{GRID}'
            f'{bars(row["jobs"], "jobs", 16, 6, day)}{bars(row["card"], "card", 13, 12, day)}{dots}{crosses(row["stops"], day)}{marks}</svg></li>')


def picture(t, p, day, lang):
    rows = {r["id"]: r for r in day["lanes"]}
    axis = f'<div class="axis" aria-hidden="true"><span class="name">{e(t["hour"])}</span><span class="hours">' + "".join(f'<i style="left:{h * 100 / 24:g}%">{h}</i>' for h in (0, 6, 12, 18, 24)) + "</span></div>"
    key = "".join(f'<li><svg width="26" height="28" aria-hidden="true">{shape}</svg>{e(t["legend"][k])}</li>' for k, shape in (
        ("card", '<rect class="card" x="2" y="8" width="22" height="12"/>'), ("jobs", '<rect class="jobs" x="2" y="11" width="22" height="6"/>'),
        ("messages", '<circle cx="13" cy="14" r="2.5"/>'), ("stops", '<svg x="13" y="14" overflow="visible"><path class="no" d="M-4-4 4 4M4-4-4 4"/></svg>'), ("compactions", f'<svg x="13" y="14" overflow="visible">{COMPACTED}</svg>')))
    top = max(n for _m, n in day["workers"])
    steps, last = "M0 {0}".format(top), 0
    for m, n in day["workers"]:
        steps += f"H{m:g}V{top - n}"
        last = n
    steps += f"H{day['minutes']}V{top}Z"
    head = (f'<ul class="lanes top"><li class="lane"><span class="name">{e(t["top"]["card"])}</span><svg role="img" aria-label="{e(t["top"]["card"])}">{GRID}{bars(day["card"], "card", 7, 14, day)}</svg></li>'
            f'<li class="lane"><span class="name">{e(t["top"]["workers"].format_map(p))}</span><svg class="steps" role="img" aria-label="{e(t["top"]["workers"].format_map(p))}">{GRID}'
            f'<svg viewBox="0 0 {day["minutes"]} {top}" preserveAspectRatio="none" x="0" y="2" width="100%" height="26"><path class="workers" d="{steps}"/></svg></svg></li></ul>')
    groups = "".join(f'<h3>{e(t["groups"][g])}</h3><ul class="lanes">' + "".join(lane(rows[i], t, p, day, lang) for i in ids) + "</ul>" for g, ids in GROUPS.items())
    table = ("<table><thead><tr>" + "".join(f'<th scope="col">{e(x)}</th>' for x in t["table_heads"]) + "</tr></thead><tbody>"
             + "".join(f'<tr><th scope="row">{e(t["lanes"][i])}</th>' + "".join(f"<td>{e(size(rows[i], k, t, p, lang))}</td>" for k in COLUMNS) + "</tr>"
                       for ids in GROUPS.values() for i in ids) + "</tbody></table>")
    return f'<ul class="key">{key}</ul>\n<div class="picture">{axis}{head}{groups}{axis}</div>\n<details><summary>{e(t["table"])}</summary><div class="wide">{table}</div></details>'


STYLE = """.day{display:block}.day h2{margin-bottom:18px}.day>p{max-width:76ch;margin:0 0 16px}
.key{list-style:none;margin:0 0 22px;padding:0;display:flex;flex-wrap:wrap;gap:4px 26px;font-size:.88rem;color:var(--muted)}.key li{display:flex;align-items:center;gap:8px}
.picture h3{font-size:.8rem;font-weight:650;letter-spacing:.04em;color:var(--muted);margin:16px 0 4px}
.lanes{list-style:none;margin:0;padding:0}.lane,.axis{display:grid;grid-template-columns:15rem minmax(0,1fr);gap:0 18px;align-items:center}.lane .name{font-size:.84rem;line-height:1.35;color:var(--text)}.axis .name{font-size:.78rem;color:var(--muted)}
.lane>svg{display:block;width:calc(100% - 16px);margin:0 8px;height:28px;overflow:visible}.said-no>svg{height:40px}.has-compactions>svg{margin-top:15px}.top{padding:6px 0 10px;border-bottom:1px solid var(--line)}
.hours{position:relative;display:block;margin:0 8px;height:1.5rem;font-size:.78rem;color:var(--muted)}.hours i{position:absolute;font-style:normal;transform:translateX(-50%);font-variant-numeric:tabular-nums}
.grid{stroke:var(--line);stroke-width:1}.card{fill:var(--accent)}.jobs,.workers{fill:var(--accent);opacity:.38}.picture circle,.key circle{fill:var(--heading);opacity:.62}
.no{stroke:#b3261e;stroke-width:2.4;fill:none}.compacted{fill:var(--bg);stroke:var(--heading);stroke-width:1.5}.halo{stroke:var(--bg);stroke-width:6;fill:none}.lane text{font-size:12px;font-weight:700;fill:#b3261e;stroke:var(--bg);stroke-width:3px;paint-order:stroke}
:root[data-theme="dark"] .no{stroke:#ff9b8f}:root[data-theme="dark"] .lane text{fill:#ff9b8f}@media(prefers-color-scheme:dark){:root:not([data-theme="light"]) .no{stroke:#ff9b8f}:root:not([data-theme="light"]) .lane text{fill:#ff9b8f}}
details{margin:22px 0 0}summary{cursor:pointer;color:var(--accent);padding:10px 0;min-height:44px}.wide{overflow-x:auto}table{border-collapse:collapse;font-size:.88rem;font-variant-numeric:tabular-nums}th,td{text-align:right;padding:6px 14px 6px 0;border-bottom:1px solid var(--line);font-weight:400}th:first-child{text-align:left}thead th{color:var(--muted);vertical-align:bottom}
.big{display:block;font-size:clamp(2rem,6vw,3rem);font-weight:660;letter-spacing:-.03em;line-height:1.2;color:var(--heading);font-variant-numeric:tabular-nums}.case-content .kind{font-size:1.1rem;color:var(--heading);margin:0 0 20px}
.case-content .story{padding:2px 0 2px 16px;border-left:3px solid var(--accent)}.case-content ol,.case-content ul{margin:0 0 20px;padding-left:1.4rem}.case-content li{margin:0 0 12px}
@media(max-width:850px){.lane,.axis{grid-template-columns:1fr}.lane{margin:0 0 6px}.axis .name{display:none}.lane .name{font-size:.8rem}}
@media(forced-colors:active){.card{fill:Highlight}.jobs,.workers{fill:CanvasText}.no,.lane text{stroke:CanvasText}.picture circle{fill:CanvasText}.compacted{fill:Canvas;stroke:CanvasText}}"""

NAV = {"en": ("Skip to content", "Independent AI research", "Main navigation", "Language", "Theme", " Vault",
              [("research.html", "Research"), ("software-vault/", "Software"), (SITE + "/game-vault/", "Game"), ("music-vault/", "Music"), ("video-vault/", "Video")]),
       "hu": ("Ugrás a tartalomhoz", "Független MI-kutatás", "Fő navigáció", "Nyelv", "Téma", " Széf",
              [("research.html", "Kutatás"), ("software-vault/", "Szoftver"), (SITE + "/game-vault/hu/", "Játék"), ("music-vault/", "Zene"), ("video-vault/", "Videó")])}


def sections(t, p, day, lang):
    say = lambda x: e(x.format_map(p), quote=False)
    rich = lambda x: x.format_map(p)  # texts with a link or a mark of their own
    yield "day", None, f"<p>{say(t['day_text'])}</p>\n{picture(t, p, day, lang)}"
    for k in ("queue", "board", "check", "notes"):
        b = t["tools"][k]
        yield k, None, (f'<p class="kind"><span class="big">{say(b["big"])}</span> {say(b["kind"])}</p>\n{"<p>" + say(b["what"]) + "</p>" + chr(10) if "what" in b else ""}<p>{say(b["without"])}</p>\n<p>{say(b["does"])}</p>\n<p class="story">{say(b["story"])}</p>{chr(10) + "<p>" + say(b["test"]) + "</p>" if "test" in b else ""}')
    yield "wrong", None, f"<p>{say(t['wrong_intro'])}</p>\n<ul>" + "".join(f"<li>{rich(x)}</li>" for x in t["wrong"]) + "</ul>"
    yield "start", None, (f"<p>{rich(t['start_text'][0])}</p>\n<ol>" + "".join(f"<li>{say(x)}</li>" for x in t["steps"]) + "</ol>\n<ul>"
                          + "".join(f'<li><a href="{u}"{" hreflang=" + chr(34) + "en" + chr(34) if lang == "hu" else ""}>{say(x)}</a></li>' for u, x in t["links"]) + f"</ul>\n<p>{say(t['start_text'][1])}</p>\n<p>{say(t['links_note'])}</p>")
    yield "how", None, "\n".join(f"<p>{say(x)}</p>" for x in t["how_text"]) + f"\n<p>{rich(t['feedback'])}</p>"


def page(lang, texts, day):
    t, p = texts[lang], values(day, lang)
    here, root = f"{SITE}/{'hu/' if lang == 'hu' else ''}{SLUG}/", "../../" if lang == "hu" else "../"
    title = f'{t["title"]} · NMAI Research'
    skip, sub, main, language, theme, vault, links = NAV[lang]
    nav = "".join(f'<a href="{u if u.startswith("http") else "../" + u}">{x}<span class="nav-vault">{vault}</span></a>' for u, x in links)
    switch = (f'<a href="./" hreflang="en" lang="en" aria-current="page">English</a><a href="../hu/{SLUG}/" hreflang="hu" lang="hu">Magyar</a>' if lang == "en"
              else f'<a href="../../{SLUG}/" hreflang="en" lang="en">English</a><a href="./" hreflang="hu" lang="hu" aria-current="page">Magyar</a>')
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": here,
          "isPartOf": {"@type": "WebSite", "name": "NMAI Research", "url": SITE + "/"}, "inLanguage": "en-GB" if lang == "en" else "hu"}
    body = "\n".join(f'<section class="case-section{" day" if k == "day" else ""}" id="{k}"><h2><span class="section-number">{i:02d}</span>{e(t["sections"][k])}</h2>'
                     + (inner if k == "day" else f'<div class="case-content">\n{inner}\n</div>') + "</section>" for i, (k, _x, inner) in enumerate(sections(t, p, day, lang), 1))
    translation = f'\n<div class="translation-note" lang="hu">{e(t["translation"])}</div>' if "translation" in t else ""
    return f"""<!doctype html>
<html lang="{'en-GB' if lang == 'en' else 'hu'}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(t['description'])}">
<link rel="canonical" href="{here}">
<link href="{SITE}/{SLUG}/" hreflang="en" rel="alternate"/>
<link href="{SITE}/hu/{SLUG}/" hreflang="hu" rel="alternate"/>
<link href="{SITE}/{SLUG}/" hreflang="x-default" rel="alternate"/>
<meta property="og:type" content="website">
<meta property="og:site_name" content="NMAI Research">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(t['description'])}">
<meta property="og:url" content="{here}">
<meta property="og:image" content="{SITE}/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="NMAI Research: Research you can inspect">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False, separators=(',', ':'))}</script>
<link rel="stylesheet" href="{root}portfolio.css"><script src="{root}portfolio-theme.js"></script><link rel="stylesheet" href="{root}site-header.css">
<style>
{STYLE}
</style>
</head><body>
<a class="skip-link" href="#main">{skip}</a><header class="site-header"><div><a class="brand" href="../index.html">NMAI Research</a>
<div class="brand-subtitle">{sub}</div></div>
<nav aria-label="{main}" class="site-nav">{nav}</nav>
<nav aria-label="{language}" class="lang-switch">{switch}</nav>
<button class="theme-toggle-btn" hidden id="themeToggle" type="button">{theme}</button></header>
<main class="page-shell" id="main"><div class="hero case-hero"><h1>{e(t['title'])}</h1>
{chr(10).join(f'<p>{e(x.format_map(p), quote=False)}</p>' for x in t['intro'])}</div>
{body}
</main>
<footer class="hub-footer"><div class="ai-disclaimer">{e(t['disclosure'])}</div>{translation}</footer>
</body></html>
"""


def pages(day=None, texts=None):
    day = day or json.loads((HERE / "day.json").read_text(encoding="utf-8"))
    texts = texts or json.loads((HERE / "texts.json").read_text(encoding="utf-8"))
    drawn = [i for ids in GROUPS.values() for i in ids]
    if sorted(drawn) != sorted(r["id"] for r in day["lanes"]):
        raise SystemExit("the rows of the picture are not the rows of day.json")
    return {HERE / "index.html": page("en", texts, day), HERE.parent / "hu" / SLUG / "index.html": page("hu", texts, day)}


def main():
    wrong = 0
    for path, text in pages().items():
        name = path.relative_to(HERE.parent)
        if "--check" not in sys.argv:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print(f"written {name}")
        elif not path.exists() or path.read_text(encoding="utf-8") != text:
            wrong = 1
            print(f"DIFFERS {name}: build it again and read it")
        else:
            print(f"same {name}")
    return wrong


if __name__ == "__main__":
    sys.exit(main())
