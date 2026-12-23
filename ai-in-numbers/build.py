"""Build the page "AI in six numbers" in English and Hungarian.

Numbers come from two places only: the public data files of the tools of NMAI Research, and numbers.json, which holds facts read at the
first source. The words are in texts.json. No number is typed there.

    python3 build.py --tools DIR           write both pages; DIR holds clones of cost-watch, forecast-scorecard and ai-water-tracker
    python3 build.py --tools DIR --check   write nothing; exit 1 if a page differs from its data
    python3 build.py --live --check        the same against the public files on GitHub (reads only)

After a number changes, read the sentences again in both languages: Hungarian endings follow the number.
Python standard library only.
"""
import argparse, csv, html, io, json, re, sys, urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = "https://nmairesearch.com"
SLUG = "ai-in-numbers"
FILES = {"cost-watch": "costwatch.json", "forecast-scorecard": "v0.5/FORECASTS.csv", "ai-water-tracker": "per_question_figures.csv"}
RAW = "https://raw.githubusercontent.com/NMAIResearch/{repo}/HEAD/{path}"
MORE = {"models": "https://nmairesearch.com/cost-watch/", "spending": "https://nmairesearch.com/cost-watch/",
        "world": "https://nmairesearch.com/forecast-scorecard/", "future": "https://nmairesearch.com/forecast-scorecard/",
        "question": "https://nmairesearch.com/ai-water-tracker/#question-title", "water": "https://nmairesearch.com/ai-water-tracker/#question-title"}
SECTIONS = {"price": ["models", "spending"], "power": ["world", "future", "question"], "water": ["water"]}
COMPANIES = ["meta", "microsoft", "alphabet", "amazon"]
ISSUE = 7  # the issue of AI Cost Watch whose prices and plans this page was read against
MONTHS = {"en": "January February March April May June July August September October November December".split(),
          "hu": "január február március április május június július augusztus szeptember október november december".split()}


# "On the 23rd" in Hungarian: the ending follows the sound of the number.
ON_DAY = ["jén" if d == 1 else "án" if d in (2, 3, 6, 8, 13, 16, 18, 20, 23, 26, 28, 30) else "én" for d in range(1, 32)]


class Stop(Exception):
    """The data no longer has the shape or the state that the page was written for."""


def need(condition, message):
    if not condition:
        raise Stop(message)


def read_tools(folder=None):
    texts = {}
    for repo, path in FILES.items():
        if folder is None:
            with urllib.request.urlopen(RAW.format(repo=repo, path=path), timeout=30) as answer:
                texts[repo] = answer.read().decode("utf-8-sig")
        else:
            texts[repo] = (Path(folder) / repo / path).read_text(encoding="utf-8-sig")
    return texts


def number(value, lang, places=None):
    text = f"{value:,.{places}f}" if places is not None else f"{value:,}"
    if lang == "en":
        return text
    whole, _, rest = text.partition(".")
    whole = whole.replace(",", "") if len(whole) <= 5 else whole.replace(",", "\u00a0")
    return whole + ("," + rest if rest else "")


def money(value, lang):
    return number(int(value), lang) if value == int(value) else number(value, lang, 2)


def day(iso, lang):
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTHS['en'][d.month - 1]} {d.year}" if lang == "en" else f"{d.year}. {MONTHS['hu'][d.month - 1]} {d.day}."


def on_day(iso, lang):
    return day(iso, lang) if lang == "en" else f"{day(iso, lang)[:-1]}-{ON_DAY[date.fromisoformat(iso).day - 1]}"


def one(found, what):
    need(len(found) == 1, f"{what}: expected one row, found {len(found)}")
    return found[0]


def collect(tools, facts):
    """Every value the page shows, as numbers and dates, not yet as text."""
    v = {"read": facts["read"]}
    models = facts["flagship_prices"]["models"]
    need(len(models) == 4, "the page says four flagship models")
    dear, cheap = max(models, key=lambda m: m["out"]), min(models, key=lambda m: m["out"])
    ratio = {round(dear[k] / cheap[k], 6) for k in ("in", "out")}
    need(len(ratio) == 1 and ratio == {round(max(ratio))}, "the price gap differs between text in and text out, or is not a whole number")
    v.update(dear=dear, cheap=cheap, ratio=int(ratio.pop()))

    watch = json.loads(tools["cost-watch"])
    need(max(i["n"] for i in watch["issues"]) == ISSUE, f"AI Cost Watch has a newer issue than {ISSUE}: read its prices and plans again")
    capex = one([i for i in watch["indicators"] if i["name"] == "Big Four 2026 capex guide"], "capital spending in AI Cost Watch")
    note = one([r for r in capex["readings"] if r["issue"] == ISSUE], "its reading of the newest issue")["note"]
    m = re.search(r"Microsoft about \$(\d+)B for calendar (\d{4}), Alphabet \$(\d+)-(\d+)B, Meta \$(\d+)-(\d+)B, Amazon about \$(\d+)B", note)
    need(m, "the note on capital spending in AI Cost Watch has a new form")
    ms, year, al, ah, ml, mh, am = map(int, m.groups())
    v["plans"] = {"microsoft": (ms, ms), "alphabet": (al, ah), "meta": (ml, mh), "amazon": (am, am)}
    v.update(cap_year=year, cap_low=min(p[0] for p in v["plans"].values()), cap_high=max(p[1] for p in v["plans"].values()))

    base = one([r for r in csv.DictReader(io.StringIO(tools["forecast-scorecard"])) if r["id"] == "O03"], "O03 in the Forecast Scorecard")
    need((base["forecaster"], base["geography"], base["unit"], base["scenario"], base["superseded_by"]) == ("IEA", "Global", "TWh", "Base Case", ""),
         "O03 is no longer the IEA's current Base Case for the world")
    need(base["horizon"] == str(facts["facts"]["future_dc"]["year"]), "O03 is for another year")
    v["base"] = int(base["point"])

    rows = {r["row_id"]: r for r in csv.DictReader(io.StringIO(tools["ai-water-tracker"]))}
    for key, row, unit in (("wh", "OAI-E-MED", "Wh/query"), ("wh_mean", "OAI-E-MEAN", "Wh/query"), ("ml", "OAI-DW-MEAN", "mL/query"), ("ml_med", "OAI-DW-MED", "mL/query"), ("ml_power", "OAI-IW-MEAN", "mL/query"), ("ml_nohydro", "OAI-IW0-MEAN", "mL/query")):
        need(row in rows and rows[row]["unit"] == unit, f"{row} in the Water Tracker is missing or has another unit")
        v[key] = rows[row]["figure"]
    paper = rows["OAI-E-MED"]
    need(all(rows[r]["source_url"] == paper["source_url"] and rows[r]["place_in_source"] == paper["place_in_source"] for r in ("OAI-E-MEAN", "OAI-DW-MEAN", "OAI-DW-MED", "OAI-IW-MEAN", "OAI-IW0-MEAN")), "the six figures of OpenAI no longer share one place")
    month = re.search(r"([A-Z][a-z]+) (\d{4})", paper["sample_and_period"].split("audio),")[1])
    v.update(paper_url=paper["source_url"], paper_date=paper["source_date"], p_q=int(re.search(r"page (\d+)", paper["place_in_source"]).group(1)),
             month=(MONTHS["en"].index(month.group(1)), int(month.group(2))), paper_title=paper["source_title"])
    f = facts["facts"]
    v.update(dc=f["world_dc"], all=f["world_all"], share=f["world_share"], fut=f["future_dc"], fut_from=f["future_from"], lo=f["future_low"], hi=f["future_high"])
    need(v["all"]["year"] == v["dc"]["year"], "the world's electricity is for another year than the data centres'")
    need(round(100 * v["dc"]["value"] / v["all"]["value"], 1) == v["share"]["value"], "the share of the world's electricity does not follow from its two numbers")
    need(v["lo"]["value"] < v["base"] < v["hi"]["value"], "the Base Case lies outside the other cases")
    return v


def fill(v, facts, lang, spending):
    """The placeholders of texts.json, as text in one language. spending: the two forms of a company's plan."""
    n = lambda x, p=None: number(x, lang, p)
    decimal = lambda s: s if lang == "en" else s.replace(".", ",")
    s = facts["sources"]
    m, y = v["month"]
    days = sorted(s[c]["date"] for c in COMPANIES)
    plan = lambda low, high: spending["about" if low == high else "range"].format(low=n(low), high=n(high))
    return {"read": day(v["read"], lang), "read_on": on_day(v["read"], lang), **{f"p_{c}": plan(*v["plans"][c]) for c in COMPANIES}, "ratio": n(v["ratio"]), "dear": v["dear"]["name"], "cheap": v["cheap"]["name"],
            "dear_in": money(v["dear"]["in"], lang), "dear_out": money(v["dear"]["out"], lang), "cheap_in": money(v["cheap"]["in"], lang), "cheap_out": money(v["cheap"]["out"], lang),
            "cap_low": n(v["cap_low"]), "cap_high": n(v["cap_high"]), "cap_year": str(v["cap_year"]), "cap_first": day(days[0], lang), "cap_last": day(days[-1], lang),
            "dc": n(v["dc"]["value"]), "dc_year": str(v["dc"]["year"]), "p_dc": str(v["dc"]["page"]), "all": n(v["all"]["value"]), "share": n(v["share"]["value"], 1),
            "fut": n(v["fut"]["value"]), "fut_year": str(v["fut"]["year"]), "fut_from": str(v["fut_from"]["value"]), "p_fut": str(v["fut"]["page"]), "base": n(v["base"]), "lo": n(v["lo"]["value"]), "hi": n(v["hi"]["value"]),
            "apr": day(s["iea_april"]["date"], lang), "nov": day(s["iea_november"]["date"], lang), "dec": day(v["paper_date"], lang),
            "wh": decimal(v["wh"]), "wh_mean": decimal(v["wh_mean"]), "ml": decimal(v["ml"]), "ml_med": decimal(v["ml_med"]), "ml_power": decimal(v["ml_power"]), "ml_nohydro": decimal(v["ml_nohydro"]), "p_q": str(v["p_q"]),
            "month": f"{MONTHS['en'][m]} {y}" if lang == "en" else f"{y} {MONTHS['hu'][m]}ában" if m == 6 else f"{y}. {MONTHS['hu'][m]}",
            "month_name": f"{y}. {MONTHS['hu'][m]}", "feedback": "../feedback/",
            "t_dc": s["iea_april"]["title"], "t_jul": s["iea_july"]["title"], "t_fut": s["iea_november"]["title"], "t_q": v["paper_title"]}


def label(text):
    """A short label: a year or number and its Hungarian ending stay on one line."""
    return re.sub(r"(\d)-(\w)", "\\1\u2011\\2", html.escape(text))


def link(url, text, lang=None):
    return f'<a href="{html.escape(url)}"{f" hreflang={chr(34)}{lang}{chr(34)}" if lang else ""}>{html.escape(text)}</a>'


def block(key, t, p, v, facts, lang):
    b = {k: x.format_map(p) for k, x in t["blocks"][key].items() if k not in ("range", "about")}
    s, e = facts["sources"], html.escape
    other = "en" if lang == "hu" else None
    page = lambda url, number: f"{url}#page={number}" if number else url
    if key == "spending":
        plans, cited = [], []
        for c in COMPANIES:
            url = page(s[c]["url"], s[c].get("page"))
            plans.append(f'<li>{e(s[c]["by"])}: {link(url, s[c]["title"], other)}, {e(day(s[c]["date"], lang))}</li>')
            cited.append(f'{s[c]["by"]}, {s[c]["title"]}, {day(s[c]["date"], lang)}, {url}')
        where, cite = f'<ul class="plans">{"".join(plans)}</ul>', "; ".join(cited)
    else:
        url, when = {"models": (s["openai_prices"]["url"], v["read"]), "world": (page(s["iea_april"]["url"], v["dc"]["page"]), s["iea_april"]["date"]),
                     "future": (page(s["iea_november"]["url"], v["fut"]["page"]), s["iea_november"]["date"])}.get(key, (page(v["paper_url"], v["p_q"]), v["paper_date"]))
        where = link(url, b["where"], other)
        if "also" in b:
            where += "<br>" + link({"world": s["iea_july"]["url"], "future": page(s["iea_april"]["url"], v["dc"]["page"])}[key], b["also"], other)
        cite = f'{"OpenAI" if key in ("models", "question", "water") else "IEA"}, {b["where"]}, {day(when, lang)}, {url}'
    copy = f'{b["quote"]} {t["source"]}: {cite}'
    rows = "".join(f"<div><dt>{e(t[k])}</dt><dd>{x}</dd></div>" for k, x in
                   (("counted", e(b["by"])), ("when", e(b["when"])), ("where", where), ("more", link(MORE[key], b["more"], other))))
    return (f'<article class="figure" id="{key}" aria-labelledby="{key}-n"><h3 id="{key}-n"><span class="kind">{label(b["kind"])}</span> <span class="big">{e(b["big"])}</span></h3>\n'
            f'<p class="quote">{e(b["quote"])}</p>\n<p class="note">{e(b["note"])}</p>\n<p class="not">{e(b["not"])}</p>\n<dl class="facts">{rows}</dl>\n'
            f'<p class="copy"><button type="button" hidden data-copy="{e(copy)}">{e(t["copy"])}</button> <span role="status"></span></p></article>')


STYLE = """.glance{margin:0 0 40px}.glance ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}.glance a{display:block;height:100%;padding:16px 18px;border:1px solid var(--line);border-radius:10px;background:var(--surface);text-decoration:none}.glance a:hover{border-color:var(--accent)}
.glance b{display:block;font-size:1.3rem;line-height:1.3;color:var(--heading);letter-spacing:-.02em}.glance span{display:block;margin-top:4px;font-size:.88rem;line-height:1.5;color:var(--muted)}
@media(max-width:850px){.glance ul{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:520px){.glance{margin-bottom:28px}.glance ul{grid-template-columns:1fr;gap:0}.glance a{padding:10px 0;border-width:0 0 1px;border-radius:0;background:none}.glance b{font-size:1.15rem}}
.figure{padding:0 0 34px;margin:0 0 34px;border-bottom:1px solid var(--line)}.figure:last-child{margin-bottom:0;padding-bottom:0;border-bottom:0}
.figure h3{margin:0 0 14px;line-height:1.2;color:var(--heading)}.figure .kind{display:block;font-size:.92rem;font-weight:500;line-height:1.5;color:var(--muted);margin-bottom:6px;letter-spacing:0}.figure .big{display:block;font-size:clamp(2rem,6vw,3rem);font-weight:660;letter-spacing:-.03em;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.case-content .quote{font-size:1.12rem;color:var(--heading);margin:0 0 12px}.case-content .note{margin:0 0 14px;color:var(--muted);font-size:.95rem}.case-content .not{margin:0 0 16px;padding:2px 0 2px 16px;border-left:3px solid var(--accent)}
.facts{margin:0;font-size:.9rem;line-height:1.6}.facts div{display:grid;grid-template-columns:8rem minmax(0,1fr);gap:2px 14px;padding:3px 0}.facts dt{color:var(--muted)}.facts dd{margin:0;overflow-wrap:anywhere}.facts a{display:inline-block;padding:2px 0}.plans{list-style:none;margin:0;padding:0}.plans li{margin:0 0 2px}
.case-content .copy{margin:14px 0 0;font-size:.9rem;color:var(--muted)}.copy button{min-height:44px;font-size:.9rem}
@media(max-width:480px){.facts div{grid-template-columns:1fr;padding:5px 0}.facts a{display:inline-block;padding:4px 0}}
@media print{.copy{display:none}}"""

SCRIPT = """// The copy buttons. Without scripts they stay hidden, and the sentence and its source are on the page all the same.
(() => {
  "use strict";
  const done = %s, failed = %s;
  if (!navigator.clipboard) return;
  document.querySelectorAll("button[data-copy]").forEach(button => {
    button.hidden = false;
    button.addEventListener("click", async () => {
      const status = button.parentElement.querySelector("[role=status]");
      try { await navigator.clipboard.writeText(button.dataset.copy); status.textContent = done; }
      catch { status.textContent = failed; }
    });
  });
})();"""

NAV = {"en": ("Skip to content", "Independent AI research", "Main navigation", "Language", "Theme", " Vault",
              [("research.html", "Research"), ("software-vault/", "Software"), (SITE + "/game-vault/", "Game"), ("music-vault/", "Music"), ("video-vault/", "Video")]),
       "hu": ("Ugrás a tartalomhoz", "Független MI-kutatás", "Fő navigáció", "Nyelv", "Téma", " Széf",
              [("research.html", "Kutatás"), ("software-vault/", "Szoftver"), (SITE + "/game-vault/hu/", "Játék"), ("music-vault/", "Zene"), ("video-vault/", "Videó")])}


def page(lang, texts, v, facts):
    t, e = texts[lang], html.escape
    p = fill(v, facts, lang, t["blocks"]["spending"])
    here = f"{SITE}/{'hu/' if lang == 'hu' else ''}{SLUG}/"
    root = "../../" if lang == "hu" else "../"
    title = f'{t["title"]} · NMAI Research'
    skip, sub, main, language, theme, vault, links = NAV[lang]
    nav = "".join(f'<a href="{u if u.startswith("http") else "../" + u}">{x}<span class="nav-vault">{vault}</span></a>' for u, x in links)
    switch = (f'<a href="./" hreflang="en" lang="en" aria-current="page">English</a><a href="../hu/{SLUG}/" hreflang="hu" lang="hu">Magyar</a>' if lang == "en"
              else f'<a href="../../{SLUG}/" hreflang="en" lang="en">English</a><a href="./" hreflang="hu" lang="hu" aria-current="page">Magyar</a>')
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": here, "dateModified": facts["read"],
          "isPartOf": {"@type": "WebSite", "name": "NMAI Research", "url": SITE + "/"}, "inLanguage": "en-GB" if lang == "en" else "hu"}
    sections = "\n".join(f'<section class="case-section" id="{k}"><h2><span class="section-number">{i:02d}</span>{e(t["sections"][k])}</h2><div class="case-content">\n'
                         + "\n".join(block(b, t, p, v, facts, lang) for b in blocks) + "\n</div></section>" for i, (k, blocks) in enumerate(SECTIONS.items(), 1))
    glance = "".join(f'<li><a href="#{b}"><b>{e(t["blocks"][b]["big"].format_map(p))}</b> <span>{label(t["blocks"][b]["kind"].format_map(p))}</span></a></li>' for blocks in SECTIONS.values() for b in blocks)
    about = "\n".join(f"<p>{x.format_map(p)}</p>" for x in t["about_text"])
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
{chr(10).join(f'<p>{e(x.format_map(p))}</p>' for x in t['intro'])}</div>
<nav class="glance" aria-label="{e(t['glance'])}"><ul>{glance}</ul></nav>
{sections}
<section class="case-section" id="about"><h2><span class="section-number">{len(SECTIONS) + 1:02d}</span>{e(t['about_title'])}</h2><div class="case-content">
{about}
</div></section>
</main>
<footer class="hub-footer"><div class="ai-disclaimer">{e(t['disclosure'])}</div>{translation}</footer>
<script>
{SCRIPT % (json.dumps(t['copied'], ensure_ascii=False), json.dumps(t['failed'], ensure_ascii=False))}
</script>
</body></html>
"""


def pages(tools, facts=None, texts=None):
    facts = facts or json.loads((HERE / "numbers.json").read_text(encoding="utf-8"))
    texts = texts or json.loads((HERE / "texts.json").read_text(encoding="utf-8"))
    v = collect(tools, facts)
    return {HERE / "index.html": page("en", texts, v, facts), HERE.parent / "hu" / SLUG / "index.html": page("hu", texts, v, facts)}


def main():
    a = argparse.ArgumentParser(description="Build or check the page AI in six numbers.")
    where = a.add_mutually_exclusive_group(required=True)
    where.add_argument("--tools", metavar="DIR"); where.add_argument("--live", action="store_true")
    a.add_argument("--check", action="store_true")
    o = a.parse_args()
    try:
        tools = read_tools(None if o.live else o.tools)
    except OSError as error:
        print(f"NOT CHECKED: a data file could not be read ({error})"); return 2
    try:
        made = pages(tools)
    except Stop as error:
        print(f"STOP: {error}"); return 1
    wrong = 0
    for path, text in made.items():
        name = path.relative_to(HERE.parent)
        if not o.check:
            path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text, encoding="utf-8"); print(f"written {name}")
        elif not path.exists() or path.read_text(encoding="utf-8") != text:
            wrong = 1; print(f"DIFFERS {name}: build it again and read it")
        else:
            print(f"same {name}")
    return wrong


if __name__ == "__main__":
    sys.exit(main())
