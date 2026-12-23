"""Tests of the page AI in six numbers. Python standard library only.

    TOOLS=DIR python3 test_build.py     DIR holds clones of cost-watch, forecast-scorecard and ai-water-tracker
    LIVE=1 python3 test_build.py        read the public files on GitHub instead
"""
import copy, html, json, os, re, unittest
import build

LIVE = os.environ.get("LIVE") == "1"
TOOLS = build.read_tools(None if LIVE else os.environ["TOOLS"])
FACTS = json.loads((build.HERE / "numbers.json").read_text(encoding="utf-8"))
TEXTS = json.loads((build.HERE / "texts.json").read_text(encoding="utf-8"))
PUBLISHED = {path: path.read_text(encoding="utf-8") for path in build.pages(TOOLS, FACTS, TEXTS)}
BLOCKS = [b for group in build.SECTIONS.values() for b in group]


def swap(repo, old, new):
    """The tools' files with one text changed, which has to be there exactly once."""
    assert TOOLS[repo].count(old) == 1, (repo, old, TOOLS[repo].count(old))
    return {**TOOLS, repo: TOOLS[repo].replace(old, new)}


def noticed(tools, facts=FACTS):
    """True if the published pages no longer pass."""
    try:
        return any(PUBLISHED[p] != text for p, text in build.pages(tools, facts, TEXTS).items())
    except build.Stop:
        return True


class PageFollowsTheData(unittest.TestCase):
    def test_pages_are_what_the_data_gives(self):
        for path, text in build.pages(TOOLS).items():
            self.assertEqual(PUBLISHED[path], text, path.name)

    def test_a_changed_number_in_a_tool_is_noticed(self):
        row = lambda i: next(x for x in TOOLS["ai-water-tracker"].splitlines() if x.startswith(i + ","))
        change = lambda i, old, new: swap("ai-water-tracker", row(i), row(i).replace(f",{old},", f",{new},", 1))
        fore = next(x for x in TOOLS["forecast-scorecard"].splitlines() if x.startswith("O03,"))
        for name, tools in {
            "one question": change("OAI-E-MED", "0.33", "0.34"), "average": change("OAI-E-MEAN", "2.9", "3.0"),
            "water": change("OAI-DW-MEAN", "0.97", "0.98"), "water, middle value": change("OAI-DW-MED", "0.002", "0.003"), "water for electricity": change("OAI-IW-MEAN", "11", "12"), "the same without hydropower": change("OAI-IW0-MEAN", "5.7", "5.8"),
            "Base Case": swap("forecast-scorecard", fore, fore.replace("945", "950")),
            "Microsoft": swap("cost-watch", "Microsoft about $170B for calendar 2026", "Microsoft about $171B for calendar 2026"),
            "Alphabet": swap("cost-watch", "Alphabet $195-205B, Meta $135-145B", "Alphabet $195-206B, Meta $135-145B"),
            "Meta": swap("cost-watch", "Alphabet $195-205B, Meta $135-145B", "Alphabet $195-205B, Meta $130-145B"),
            "Amazon": swap("cost-watch", "Amazon about $220B", "Amazon about $225B")}.items():
            with self.subTest(name):
                self.assertTrue(noticed(tools))

    def test_a_new_issue_of_the_cost_watch_stops_the_build(self):
        watch = json.loads(TOOLS["cost-watch"])
        watch["issues"].append({**watch["issues"][-1], "n": build.ISSUE + 1})
        with self.assertRaises(build.Stop):
            build.pages({**TOOLS, "cost-watch": json.dumps(watch)}, FACTS, TEXTS)

    def test_a_replaced_forecast_stops_the_build(self):
        with self.assertRaises(build.Stop):
            build.pages({**TOOLS, "forecast-scorecard": "\n".join(x for x in TOOLS["forecast-scorecard"].split("\n") if not x.startswith("O03,"))}, FACTS, TEXTS)

    def test_a_changed_fact_is_noticed(self):
        for key in FACTS["facts"]:
            with self.subTest(key):
                facts = copy.deepcopy(FACTS); facts["facts"][key]["value"] += 1
                self.assertTrue(noticed(TOOLS, facts))

    def test_a_changed_price_is_noticed(self):
        # The page names the dearest and the cheapest model. The two between them count only when they become one of these.
        for i, sides in ((0, [("in", 2), ("out", 2)]), (1, [("out", 100)]), (2, [("out", 0.01)]), (3, [("in", 2), ("out", 2)])):
            for side, factor in sides:
                facts = copy.deepcopy(FACTS); model = facts["flagship_prices"]["models"][i]; model[side] *= factor
                self.assertTrue(noticed(TOOLS, facts), (model["name"], side))

    def test_an_unchanged_copy_is_not_reported(self):
        self.assertFalse(noticed(dict(TOOLS)))


class WhatAReaderGets(unittest.TestCase):
    def test_no_number_is_typed_in_the_texts(self):
        for lang in ("en", "hu"):
            def walk(o, where):
                if isinstance(o, dict):
                    for k, x in o.items(): walk(x, f"{where}.{k}")
                elif isinstance(o, list):
                    for x in o: walk(x, where)
                else:
                    bare = re.sub(r"\{\w+\}|Opus 5\.6|table A\.1|A\.1 táblázat|table 1$|1\. táblázat$", "", o)
                    self.assertIsNone(re.search(r"\d", bare), (where, o))
            walk(TEXTS[lang], lang)

    def test_six_blocks_each_with_limit_source_date_and_tool(self):
        self.assertEqual(len(BLOCKS), 6)
        for path, page in PUBLISHED.items():
            lang = "hu" if "hu" in path.relative_to(build.HERE.parent).parts else "en"
            for key in BLOCKS:
                with self.subTest(f"{lang} {key}"):
                    part = re.search(rf'<article class="figure" id="{key}".*?</article>', page, re.S).group(0)
                    text = html.unescape(part)
                    self.assertRegex(text, r'<p class="not">' + ("It does not say " if lang == "en" else "Ebből nem derül ki, "))
                    self.assertIn(build.MORE[key], text)
                    self.assertRegex(text, r"\b20\d\d\b")
                    quote = re.search(r'<p class="quote">(.*?)</p>', text, re.S).group(1)
                    copied = html.unescape(re.search(r'data-copy="([^"]*)"', part).group(1))
                    self.assertTrue(copied.startswith(quote + " "), key)
                    self.assertIn("https://", copied)
                    for url in re.findall(r"https://[^\s;]+", copied):
                        self.assertIn(f'href="{url}"', text)

    def test_the_same_numbers_in_both_languages(self):
        en, hu = ([re.search(r'class="big">(.*?)<', re.search(rf'id="{k}".*?</article>', p, re.S).group(0)).group(1) for k in BLOCKS] for p in PUBLISHED.values())
        digits = lambda s: re.findall(r"\d+(?:\.\d+)?", s.replace("1,000", "1000").replace(",", "."))
        for a, b in zip(en, hu):
            self.assertEqual(digits(a), digits(b))

    def test_a_hungarian_day_has_its_ending(self):
        for iso, text in (("2026-12-23", "2026. december 23-án"), ("2027-01-01", "2027. január 1-jén"), ("2027-01-05", "2027. január 5-én"), ("2027-01-31", "2027. január 31-én")):
            self.assertEqual(build.on_day(iso, "hu"), text)

    def test_the_sentence_to_quote_carries_what_it_needs(self):
        need = {"spending": ["$135 to $145", "about $170", "$195 to $205", "about $220"], "question": ["0.33", "2.9"], "water": ["0.97", "0.002"], "future": ["2025", "2030", "1,000"], "models": ["price list for developers", "flagship"]}
        page = next(iter(PUBLISHED.values()))
        for key, parts in need.items():
            quote = html.unescape(re.search(rf'id="{key}".*?<p class="quote">(.*?)</p>', page, re.S).group(1))
            for part in parts:
                self.assertIn(part, quote, key)

    def test_no_first_person_in_either_language(self):
        # A reader should not have to ask whether "we" is a university or one person. The page speaks in the third person.
        root = build.HERE.parent
        english = re.compile(r"\b(?:[Ww]e|WE|[Oo]urs?|OUR|us|[Oo]urselves|I|[Mm]y|me|[Mm]ine|[Mm]yself)\b|\b(?:[Ww]e|I)['\u2019](?:re|ve|ll|d|m)\b|\b[Ll]et['\u2019]s\b")
        case = "(?:at|et|ot|t|on|en|ön|ban|ben|ba|be|ból|ből|nak|nek|ról|ről|ra|re|hoz|hez|höz|tól|től|nál|nél|kal|kel|ért|ig|ként)?"
        hungarian = re.compile(rf"\b(?!link\b)\w+(?:[uü]nk|ink|[áé]nk){case}\b|\b\w+(?:juk|jük|tuk|tük|suk|sük|szuk|szük|zuk|zük)\b|\b(?:nem|csak|is) mi\b|\b(?:minket|bennünket|nekünk|velünk|tőlünk|rólunk|hozzánk|nálunk|miénk|mieink|vagyok|vagyunk)\b", re.I)
        for sentence in ("We opened it.", "Ask us.", "It is ours.", "I read it.", "Our tools"):
            self.assertRegex(sentence, english)
        for sentence in ("Minden forrást megnyitottunk.", "Kérjük, jelezze.", "az eszközeink adatai", "a visszajelzési oldalunkon", "Az osztás a miénk.", "nem mi mértük"):
            self.assertRegex(sentence, hungarian)
        card = lambda f: re.search(r'<article class="entry-row"[^>]*id="work-numbers">.*?</article>', (root / f).read_text(encoding="utf-8"), re.S).group(0)
        home = lambda f: re.search(r'<a href="ai-in-numbers/">.*?</a>', (root / f).read_text(encoding="utf-8")).group(0)
        readme = " ".join(x for x in (root / "README.md").read_text(encoding="utf-8").splitlines() if "ai-in-numbers" in x)
        en, hu = PUBLISHED.values()
        words = lambda x: re.sub(r"https?://\S+", " ", html.unescape(html.unescape(re.sub(r"<style>.*?</style>", " ", x, flags=re.S))))
        for name, text, rule in (("page", en, english), ("card", card("research.html"), english), ("link", home("index.html"), english), ("README", readme, english), ("texts", json.dumps(TEXTS["en"]), english),
                                 ("build.py", (build.HERE / "build.py").read_text(encoding="utf-8"), english), ("numbers.json", FACTS["about"], english),
                                 ("oldal", hu, hungarian), ("kártya", card("hu/research.html"), hungarian), ("hivatkozás", home("hu/index.html"), hungarian), ("szövegek", json.dumps(TEXTS["hu"], ensure_ascii=False), hungarian)):
            with self.subTest(name):
                self.assertEqual([m.group(0) for m in rule.finditer(words(text))], [])

    def test_calm_and_readable_without_scripts(self):
        for page in PUBLISHED.values():
            self.assertNotRegex(page, r"survey-field|@keyframes|animation|autoplay|<video|<iframe|setInterval|requestAnimationFrame")
            self.assertEqual(page.count("<script src="), 1)
            self.assertEqual(len(re.findall(r'<button type="button" hidden data-copy=', page)), 6)
            self.assertNotRegex(page, "[\u2013\u2014]")
            self.assertNotRegex(page, r"\{\w+\}")


if __name__ == "__main__":
    unittest.main()
