"""Tests of the page A day with many AI agents. Python standard library only: python3 test_build.py"""
import copy, html, json, re, unittest
import build

DAY = json.loads((build.HERE / "day.json").read_text(encoding="utf-8"))
TEXTS = json.loads((build.HERE / "texts.json").read_text(encoding="utf-8"))
PAGES = {lang: path.read_text(encoding="utf-8") for lang, path in zip(("en", "hu"), build.pages(DAY, TEXTS))}
MINUTES = DAY["minutes"]


def words(page):
    """What a reader sees or hears: the text of the main part and the labels, without marks."""
    main = re.search(r"<main.*?</main>", page, re.S).group(0)
    labels = " ".join(re.findall(r'aria-label="([^"]*)"', main))
    return html.unescape(re.sub(r"<[^>]+>", " ", main) + " " + labels)


def numbers(text, lang):
    text = text.replace("\u00a0", "")
    if lang == "en":
        return [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text)]
    return [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:,\d+)?", text)]


class PageFollowsTheData(unittest.TestCase):
    def test_pages_are_what_the_data_gives(self):
        for path, text in build.pages().items():
            self.assertEqual(path.read_text(encoding="utf-8"), text, path.name)

    def test_a_changed_count_is_noticed_wherever_the_page_uses_it(self):
        used = set(re.findall(r"\{(\w+)\}", json.dumps({k: v for k, v in TEXTS["en"].items() if k != "lane_label"})))
        for key in sorted(used & set(DAY["counts"])):
            with self.subTest(key):
                day = copy.deepcopy(DAY)
                day["counts"][key] += 1
                self.assertTrue(all(PAGES[lang] != text for lang, text in zip(("en", "hu"), build.pages(day, TEXTS).values())), key)

    def test_every_number_on_the_page_is_in_the_data(self):
        c = DAY["counts"]
        rows = {len(r[k] or []) for r in DAY["lanes"] for k in build.COLUMNS}
        known = {float(v) for v in c.values()} | {float(n) for n in rows} | {0, 6, 12, 18, 24, DAY["join"], round(c["card_minutes"] / 60, 1)} | set(range(1, len(TEXTS["en"]["sections"]) + 1)) | {sum(DAY["paired_test"]["with_notes"]), 3 * DAY["paired_test"]["questions"]}
        for lang, page in PAGES.items():
            stray = [n for n in numbers(words(page), lang) if n not in known]
            self.assertEqual(stray, [], lang)

    def test_the_same_numbers_in_both_languages(self):
        rest = {}  # the paired test names its numbers twice in English and once in Hungarian; TheNotes looks at that paragraph
        for lang, page in PAGES.items():
            told = html.escape(TEXTS[lang]["tools"]["notes"]["test"].format_map(build.values(DAY, lang)), quote=False)
            self.assertEqual(page.count(told), 1)
            rest[lang] = sorted(numbers(words(page.replace(told, "")), lang))
        self.assertEqual(rest["en"], rest["hu"])

    def test_every_mark_of_the_picture_stands_where_the_data_has_it(self):
        for lang, page in PAGES.items():
            for row in DAY["lanes"]:
                with self.subTest(f"{lang} {row['id']}"):
                    part = re.search(rf'id="lane-{row["id"]}">.*?</li>', page, re.S).group(0)
                    at = lambda pattern: [round(float(x) * MINUTES / 100, 1) for x in re.findall(pattern, part)]
                    near = lambda got, want: self.assertTrue(len(got) == len(want) and all(abs(a - b) < 0.2 for a, b in zip(got, want)), (len(got), len(want)))
                    near(at(r'<circle cx="([\d.]+)%"'), row["messages"] or [])
                    for kind in ("card", "jobs"):
                        near(at(rf'<rect class="{kind}" x="([\d.]+)%"'), [a for a, _b in row[kind]])
                        wide = [round(float(x) * MINUTES / 100, 1) for x in re.findall(rf'<rect class="{kind}" x="[\d.]+%" y="\d+" width="([\d.]+)%"', part)]
                        near(wide, [max(b - a, build.NARROWEST * MINUTES / 100) for a, b in row[kind]])
                    crosses = re.findall(r'<path class="no"[^>]*/>(?:<text[^>]*>(\d+)</text>)?', part)
                    self.assertEqual(sum(int(n or 1) for n in crosses), len(row["stops"]))
                    near(at(r'<svg x="([\d.]+)%" y="-7" overflow="visible"><path class="compacted"'), row["compactions"] or [])
                    self.assertEqual(part.count('class="compacted"'), len(row["compactions"] or []))

    def test_the_manager_s_messages_and_compactions_are_counted_but_nowhere_drawn(self):
        for kind in ("messages", "compactions"):
            self.assertEqual([r["id"] for r in DAY["lanes"] if r[kind] is None], ["manager"])
        for lang, page in PAGES.items():
            t = TEXTS[lang]
            lane = re.search(r'id="lane-manager">.*?</li>', page, re.S).group(0)
            self.assertNotIn("<circle", lane)
            self.assertNotIn('class="compacted"', lane)
            self.assertIn(f"{t['not_shown']}.", lane)
            cell = t["not_drawn"].format_map(build.values(DAY, lang))
            self.assertEqual(numbers(cell, lang), [DAY["counts"]["compactions_not_drawn"]])
            self.assertIn(f"{cell}.", lane)
            cells = re.findall(r"<td>(.*?)</td>", re.search(rf'<tr><th scope="row">{t["lanes"]["manager"]}</th>.*?</tr>', page).group(0))
            self.assertEqual(cells[2:], [t["not_shown"], "0", cell])
            self.assertIn(DAY["counts"]["compactions_not_drawn"], numbers(TEXTS[lang]["how_text"][0].format_map(build.values(DAY, lang)), lang))
            self.assertEqual(page.count(f"<td>{t['not_shown']}</td>"), 1)

    def test_the_counts_agree_with_the_rows(self):
        c, rows = DAY["counts"], DAY["lanes"]
        self.assertEqual(sum(len(r["messages"] or []) for r in rows) + c["messages_not_drawn"], c["messages"])
        self.assertEqual(sum(len(r["stops"]) for r in rows), c["checks_no"])
        self.assertEqual(sum(len(r["compactions"] or []) for r in rows) + c["compactions_not_drawn"], c["compactions"])
        self.assertEqual(c["compactions_chosen"] + c["compactions_by_program"], c["compactions"])
        self.assertEqual(c["compactions_chosen"] - c["compactions_notes_first"], 1)  # "once it opened two other files first"
        self.assertEqual([len(r["compactions"]) for r in rows if r["id"] in ("readers", "flash")], [c["compactions_by_program"], c["off_the_board_compactions"]])
        self.assertGreater(c["compact_before"], c["compact_after"])
        self.assertEqual(sum(len(r["card"]) for r in rows), len(DAY["card"]))
        self.assertEqual(max(n for _m, n in DAY["workers"]), c["workers_most"])
        self.assertEqual(c["runs"], c["runs_anthropic"] + c["runs_google"] + c["runs_openai"])
        self.assertTrue(all(b[0] >= a[1] - 0.1 for a, b in zip(DAY["card"], DAY["card"][1:])), "two jobs on the card at once")
        self.assertEqual(c["clashes"], 0)
        helpers, two = {"readers", "repairs", "course"}, {"law"}  # "one row holds two agents, and three rows hold the helpers"
        self.assertEqual(len({r["id"] for r in rows} - helpers) + len(two), c["seats"])
        self.assertTrue(all(0 <= m <= MINUTES for r in rows for m in [*(r["messages"] or []), *r["stops"], *(r["compactions"] or []), *(x for k in ("card", "jobs") for bar in r[k] for x in bar)]))


class TheNotes(unittest.TestCase):
    def test_the_paired_test_is_told_as_it_was(self):
        pair = DAY["paired_test"]
        self.assertEqual([len(pair["with_notes"]), len(pair["without"])], [3, 3])  # "three pairs of runs"
        self.assertEqual(sum(pair["with_notes"]), sum(pair["without"]))  # the Hungarian sentence has one number for both sides
        self.assertEqual(3 * pair["questions"] - sum(pair["without"]), 3)  # "each side left three unanswered"
        right, asked = sum(pair["without"]), 3 * pair["questions"]
        for lang, told in {"en": [right, asked, right, asked], "hu": [asked, right]}.items():
            self.assertEqual(numbers(TEXTS[lang]["tools"]["notes"]["test"].format_map(build.values(DAY, lang)), lang), told)

    def test_the_words_claim_no_more_than_was_counted(self):
        notes = {lang: TEXTS[lang]["tools"]["notes"] for lang in PAGES}
        self.assertIn("may not notice", notes["en"]["without"])
        self.assertIn("lehet, hogy az ügynök ezt észre sem veszi", notes["hu"]["without"])
        self.assertNotRegex(notes["en"]["without"] + notes["en"]["test"], r"\b(never|always|nothing)\b")
        self.assertNotRegex(notes["hu"]["without"] + notes["hu"]["test"], r"\b(soha|mindig|semmi)\b")

    def test_one_word_for_a_compaction(self):
        """Memory is the computer's memory on this page, in the queue and in the frightening test, and nowhere else."""
        for lang, word in (("en", r"\bmemory\b"), ("hu", r"memóri|emlékezet")):
            t = TEXTS[lang]
            for part in (t["title"], t["description"], *t["intro"], *t["legend"].values(), t["lane_label"], *t["table_heads"], *t["tools"]["notes"].values(), *t["how_text"], *t["steps"]):
                self.assertNotRegex(part, word)


class NothingPrivate(unittest.TestCase):
    PRIVATE = {"a path": r"/home/|/var/|/tmp/|~/|\\\\", "a clock time": r"(?<![\d.])\d{1,2}:\d{2}(?!\d)", "a time zone": r"\b(UTC|GMT|CET|CEST|BST)\b",
               "a mail address": r"[\w.+-]+@[\w-]+\.\w+", "a day": r"\b(20\d\d-\d\d|Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day\b|\b20\d\d-\d\d-\d\d|\b(hétfő|kedd|szerda|csütörtök|péntek|szombat|vasárnap)\b",
               "this computer": r"127\.0\.0\.1|localhost|:\d{4,5}\b", "a month": r"\b(January|February|March|April|May|June|July|August|September|October|November|December|december)\b"}

    def test_no_path_time_date_or_address(self):
        parts = {f"page {lang}": re.sub(r"<style>.*?</style>", "", page, flags=re.S) for lang, page in PAGES.items()}
        parts["data"], parts["texts"] = json.dumps(DAY), json.dumps(TEXTS, ensure_ascii=False)
        for name, text in parts.items():
            for what, pattern in self.PRIVATE.items():
                with self.subTest(f"{name}: {what}"):
                    self.assertEqual([m.group(0) for m in re.finditer(pattern, text)], [])

    def test_the_story_of_the_late_stop_has_no_number(self):
        """This story is told in words only, and day.json has no count that is not listed here."""
        for lang in PAGES:
            self.assertNotRegex(TEXTS[lang]["wrong"][2], r"[\d{]")
        self.assertLessEqual(set(DAY["counts"]), {"card_jobs", "card_minutes", "card_waited", "card_longest_wait", "card_most_in_line", "other_jobs", "other_short", "worker_runs", "workers_most", "no_end", "over_time", "memory_stop", "left_line",
                                                  "longest_read", "share_minutes", "messages", "messages_not_drawn", "message_seats", "seats", "claims", "clashes", "addressed", "read_in_ten", "unread", "checks", "checks_no", "checks_no_address",
                                                  "runs", "runs_anthropic", "runs_google", "runs_openai", "memory_notices",
                                                  "compactions", "compactions_not_drawn", "compactions_chosen", "compactions_by_program", "compactions_notes_first", "notes_minutes", "compact_before", "compact_after", "off_the_board", "off_the_board_compactions"})

    def test_the_search_itself_finds_what_it_is_for(self):
        for what, sample in {"a path": "/home/x", "a clock time": "at 08:04 it", "a time zone": "UTC", "a mail address": "a@b.org", "a day": "2026-01-02", "this computer": "127.0.0.1", "a month": "in May"}.items():
            self.assertRegex(sample, self.PRIVATE[what])


class WhatAReaderGets(unittest.TestCase):
    # "We" makes one author look like an institute. Hungarian carries it in the ending of the word (számoltunk, kérjük, nézzük, nekünk).
    WE = {"en": r"\b(?:we|we're|we've|our|ours|us|ourselves|let's|I|my|mine|me)\b",
          "hu": r"\b(?:\w+(?:nk|[jtsz]uk|[jtsz]ük)|minket|mienk|mieink|én|engem|nekem)\b"}
    THIRD_PERSON = {"rájuk"}  # "on them": the same ending, but not "we"

    def said_as_we(self, text, lang):
        return [w for w in re.findall(self.WE[lang], text, re.I) if w.lower() not in self.THIRD_PERSON]

    def test_the_page_speaks_in_the_third_person(self):
        for lang, page in PAGES.items():
            seen = re.sub(r"<style>.*?</style>", "", page, flags=re.S)
            heard = " ".join(re.findall(r'(?:content|aria-label|title|alt)="([^"]*)"', seen))
            self.assertEqual(self.said_as_we(html.unescape(re.sub(r"<[^>]+>", " ", seen) + " " + heard), lang), [], lang)
            self.assertEqual(self.said_as_we(json.dumps(TEXTS[lang], ensure_ascii=False), lang), [], lang)

    def test_the_search_for_we_finds_it(self):
        for lang, samples in {"en": ["We counted", "our own test", "tell us", "Let's start"], "hu": ["Hogyan számoltunk", "nem állítjuk", "teszteltük", "Kérjük", "írja meg nekünk", "a saját tesztünk", "olvassuk", "nézzük", "hibáink"]}.items():
            for sample in samples:
                self.assertTrue(self.said_as_we(sample, lang), sample)

    def test_the_author_is_named_in_one_sentence_only(self):
        for lang, word in {"en": r"\bauthor", "hu": r"\bszerző"}.items():
            self.assertEqual(len(re.findall(word, PAGES[lang], re.I)), 1, lang)
            self.assertEqual(len(re.findall(word, TEXTS[lang]["disclosure"], re.I)), 1, lang)

    def test_no_number_is_typed_in_the_texts(self):
        def walk(x, where):
            for k, v in (x.items() if isinstance(x, dict) else enumerate(x)):
                if isinstance(v, (dict, list)):
                    walk(v, f"{where}.{k}")
                else:
                    self.assertIsNone(re.search(r"\d", re.sub(r"\{\w+\}|Opus 5\.6", "", v)), (where, v))
        walk({k: v for k, v in TEXTS.items() if k != "about"}, "")

    def test_calm_and_readable_without_scripts(self):
        for page in PAGES.values():
            self.assertNotRegex(page, r"@keyframes|animation|transition|autoplay|<video|<iframe|setInterval|requestAnimationFrame|<animate")
            self.assertEqual(page.count("<script src="), 1)
            self.assertNotRegex(page, "[\u2013\u2014]")
            self.assertNotRegex(page, r"\{\w+\}")
            self.assertEqual(len(re.findall(r'<svg[^>]*role="img" aria-label="[^"]+"', page)), len(DAY["lanes"]) + 2)

    def test_both_languages_have_the_same_parts(self):
        shape = lambda x: {k: shape(v) for k, v in x.items()} if isinstance(x, dict) else [shape(v) for v in x] if isinstance(x, list) else sorted(re.findall(r"\{\w+\}", x))
        en, hu = copy.deepcopy(TEXTS["en"]), {k: v for k, v in copy.deepcopy(TEXTS["hu"]).items() if k != "translation"}
        self.assertEqual({k for x in (en, hu) for k in re.findall(r"\{\w+\}", x["tools"]["notes"].pop("test"))}, {"{test_right}", "{test_right_without}", "{test_questions}"})
        self.assertEqual(shape(en), shape(hu))


if __name__ == "__main__":
    unittest.main()
