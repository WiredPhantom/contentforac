#!/usr/bin/env python3
"""Coverage check: does every number and word of the note appear in its page?

Usage: python3 scripts/murakkabat_html/check.py [name ...]
Prints, per page, numbers from the note that are missing in the HTML and the
Urdu words of the note that never appear in the HTML (for manual review).
"""
import collections
import html
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
NOTES = ROOT / "Notes" / "Murakkabat"
OUT = ROOT / "Pages" / "Murakkabat"

STOP = set("""
اور کے کی کا کو سے میں ہے ہیں یہ وہ جو کہ پر بھی تو اس ان ایک کر کرکے کرتے کرتا کرتی کریں کرکے کیا کیے گیا گئی
جاتا جاتی جاتے ہوتا ہوتی ہوتے ہو ہوں لیے لئے ساتھ بعد پھر جب تک تب یا نہیں کسی کچھ اسی اسے انہیں جس جن
والا والی والے یعنی مثلا مثلاً لیکن البتہ نیز بلکہ چونکہ اگر لیں دیں ڈال ملا رکھ لے دے کرلیں ہوئے ہوئی ہوا
""".split())


def norm(s):
    s = s.replace("ي", "ی").replace("ك", "ک").replace("ه", "ہ").replace("ۀ", "ۂ")
    s = re.sub(r"[\u064B-\u0652\u0670\u0654\u0655]", "", s)  # harakat
    return s


def html_text(p):
    t = p.read_text(encoding="utf-8")
    t = re.sub(r"<style.*?</style>|<script.*?</script>", " ", t, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return norm(html.unescape(t))


def note_for(term, name):
    # notes, flashcards and pages share one syllabus-based name: <term>/<NN-name>
    note = NOTES / term / (name + ".txt")
    if not note.exists():
        raise SystemExit("no note for %s/%s" % (term, name))
    return note


def nums(s):
    return collections.Counter(re.findall(r"\d+(?:[.,/]\d+)*", s))


def words(s):
    return [w for w in re.findall(r"[^\W\d_]{2,}", s) if re.match(r"[\u0600-\u06FF]", w)]


def check(page):
    term, name = page.parent.name, page.stem
    note = norm(note_for(term, name).read_text(encoding="utf-8"))
    h = html_text(page)
    hn, nn = nums(h), nums(note)
    miss_n = {k: v - hn.get(k, 0) for k, v in nn.items() if hn.get(k, 0) < v}
    hw = set(words(h))
    joined = " ".join(words(h))
    cw = collections.Counter(w for w in words(note) if w not in STOP)
    miss_w = [(w, c) for w, c in cw.most_common() if w not in hw and w not in joined]
    print("== %s/%s" % (term, name))
    print("  numbers missing:", miss_n or "none")
    print("  words missing (%d):" % len(miss_w), " ".join("%s×%d" % (w, c) if c > 1 else w for w, c in miss_w) or "none")


def main(argv):
    pages = sorted(OUT.glob("*/*.html"))
    if argv:
        pages = [p for p in pages if p.stem in argv]
    for p in pages:
        check(p)


if __name__ == "__main__":
    main(sys.argv[1:])
