"""The site speaks in the third person: no "we", "our" or "us" for NMAI Research, and no first person plural in Hungarian.

    python3 check_third_person.py            every HTML page of the site
    python3 check_third_person.py --test     the check's own tests

A quotation (blockquote, q) keeps its words. ALLOWED holds the few other places, each with its reason.
The Hungarian rule knows the usual endings, not every possible form. Python standard library only.
"""
import html.parser, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENGLISH = re.compile(r"\b(?:[Ww]e|WE|[Oo]urs?|OUR|us|[Oo]urselves|I|[Mm]y|me|[Mm]ine|[Mm]yself)\b")
CASE = "(?:at|et|ot|t|on|en|ön|ban|ben|ba|be|ból|ből|nak|nek|ról|ről|ra|re|hoz|hez|höz|tól|től|nál|nél|kal|kel|ért|ig|ként)?"
HUNGARIAN = re.compile(rf"\b\w+(?:[uü]nk|[áé]nk|[aáeéoóöőuúüűií]ink){CASE}\b|\b\w+(?:juk|jük|tuk|tük|suk|sük|szuk|szük|zuk|zük)\b"
                       r"|\b(?:nem|csak|is) mi\b|\b(?:minket|bennünket|nekünk|velünk|tőlünk|rólunk|hozzánk|nálunk|miénk|mieink|vagyunk)\b", re.I)
ALLOWED = {
    # "our" is everybody's here, not NMAI Research's
    "our universe": "physics", "red = ours": "physics, the mark for that universe", "our constants": "physics",
    "a mi univerzumunkról": "physics", "univerzumunk állandóit": "physics",
    # words that somebody else says
    "AI writes most of our code": "a claim that is quoted", "a kódunk nagy részét MI írja": "the same claim", "MI írja a kódunk nagy részét": "the same claim",
    "Minden módosítás, amelyet dokumentálni tudtunk, felfelé mutat.": "the translation of a quotation",
    # titles
    "Renting My Own Name": "a song", "Orchestra in My Pocket": "a song", "How I hear it": "a film",
    # a style of music, which ends like a Hungarian "we"
    "funk": "music",
    # Hungarian "their" and "them", which look like "our"
    "köztük": "among them", "hozzájuk": "to them", "rájuk": "onto them", "elküldésük": "their sending",
}
ATTRIBUTES = ("alt", "title", "aria-label", "placeholder", "data-copy", "data-title")
META = ("description", "og:title", "og:description", "og:image:alt", "twitter:title", "twitter:description")
BLOCKS = set("p li h1 h2 h3 h4 td th dt dd title div blockquote figcaption button summary label option section article header footer main body head".split())
VOID = set("br img meta link input hr source path wbr use rect circle line".split())


class Words(html.parser.HTMLParser):
    """What a reader sees or hears, piece by piece, without quotations and styles; from scripts, the texts in quotation marks."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.open, self.text, self.pieces = [], "", []

    def flush(self):
        self.pieces.append(re.sub(r"\s+", " ", self.text).strip()); self.text = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.pieces += [a[k] for k in ATTRIBUTES if a.get(k)]
        if tag == "meta" and (a.get("name") or a.get("property")) in META:
            self.pieces.append(a.get("content") or "")
        if tag in BLOCKS:
            self.flush()
        if tag not in VOID:
            self.open.append(tag)

    def handle_endtag(self, tag):
        if tag in BLOCKS:
            self.flush()
        while self.open and self.open.pop() != tag:
            pass

    def handle_data(self, data):
        if "style" in self.open or "blockquote" in self.open or "q" in self.open:
            return
        if self.open and self.open[-1] == "script":
            self.pieces += [next(x for x in m if x) for m in re.findall(r'"((?:[^"\\\n]|\\.){4,})"|\'((?:[^\'\\\n]|\\.){4,})\'|`([^`]{4,})`', data)]
        else:
            self.text += data


def found(page, hungarian):
    """The first person words of one page, each with its piece of text."""
    w = Words(); w.feed(page); w.close(); w.flush()
    out = []
    for piece in w.pieces:
        rest = re.sub(r"https?://\S+|\S+@\S+", " ", piece)
        for phrase in ALLOWED:
            rest = re.sub(rf"(?<!\w){re.escape(phrase)}(?!\w)", " ", rest, flags=re.I)
        out += [(m.group(0), piece) for m in (HUNGARIAN if hungarian else ENGLISH).finditer(rest)]
    return out


def test():
    bad = {False: ["<p>We opened it.</p>", "<p>Tell us.</p>", '<img alt="our page">', "<h1>How many have we found?</h1>", '<script>x="We counted them"</script>', "<p>It is <b>our</b> list.</p>"],
           True: ["<p>Hibáink</p>", "<p>Kijavítottuk őket.</p>", "<p>Kérjük, írja meg.</p>", "<p>a nyilvános munkáinkban</p>", "<p>nem mi mértük</p>", "<p>Arra figyelmeztettünk.</p>", "<p>az eszközünk</p>"]}
    good = {False: ["<p>US rules, and the USA.</p>", "<blockquote>every revision we could document</blockquote>", "<p>These models do not predict our universe.</p>", "<p>He used it with music.</p>", '<a href="https://example.org/en-us/me">page</a>'],
            True: ["<p>köztük a Suno</p>", "<p>Electro-funk. 2:42</p>", "<p>Erre való a visszajelzési oldal.</p>", "<p>Ez a link működik, a Think Again is.</p>", "<p>Hogy mi nem derül ki belőle.</p>"]}
    for hungarian in (False, True):
        for page in bad[hungarian]:
            assert found(page, hungarian), ("not noticed", page)
        for page in good[hungarian]:
            assert not found(page, hungarian), ("noticed by mistake", page, found(page, hungarian))
    print("the check's own tests passed")


if __name__ == "__main__":
    if "--test" in sys.argv:
        test(); sys.exit()
    pages = sorted(p for p in ROOT.rglob("*.html") if ".git" not in p.relative_to(ROOT).parts)
    hits = [(p.relative_to(ROOT), *h) for p in pages for h in found(p.read_text(encoding="utf-8"), p.relative_to(ROOT).parts[0] == "hu")]
    for page, word, piece in hits:
        print(f"{page}: {word!r} in {piece[:200]!r}")
    print(f"{len(pages)} pages read, {len(hits)} first person words found")
    sys.exit(bool(hits))
