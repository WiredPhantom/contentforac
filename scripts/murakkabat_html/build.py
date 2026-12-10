#!/usr/bin/env python3
"""Build the Murakkabat study pages.

Each source file in scripts/murakkabat_html/src/<term>/<name>.txt is written in a
tiny line-based format (described below) and is rendered into
one self-contained page: Pages/Murakkabat/<term>/<name>.html (HTML + CSS + JS inline).

Folders and files follow the NCISM II BUMS syllabus (Paper II, Murakkabat):
one folder per term (1-First-Term, 2-Second-Term, 3-Third-Term) and one file per
syllabus topic, numbered 01-34 in syllabus order (01 = syllabus topic 24 ...
34 = topic 57), e.g. 1-First-Term/03-arq.txt, 2-Second-Term/11-majoon.txt,
3-Third-Term/34-nizam-list.txt. The same <term>/<name> is used for the raw note
(Notes/Murakkabat/<term>/<name>.txt), the flashcards
(Jsons/Murakkabat/<term>/<name>.json) and the page (Pages/Murakkabat/<term>/<name>.html).

Source format, one directive per line ("//" starts a comment):
  title: / theme: N                 page meta (before anything else)
  cmptitle: / cmphead: / cmpnote:   comparison-table meta
  @@@ id | label                    optional: start a part (a syllabus topic that has
                                    several sections, e.g. معجون حصہ اول/دوم/سوم).
                                    cmp* meta right after it applies to that part only;
                                    each part gets its own table, tab bar and panels and
                                    a small switcher picks the part.
  === id | tab label                start a panel (one دوا / one sub-topic); ids are
                                    unique per page
  banner:, cmp:, ## card, ## !note, ?? mnemonic, then item lines
                                    (-, +, ing:, grp:, chips:, dose:, formula:, chain:,
                                    grid:, table:/row:, sub:, tip:)

Usage:  python3 scripts/murakkabat_html/build.py [name ...]
"""
import html
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = pathlib.Path(__file__).resolve().parent / "src"
OUT = ROOT / "Pages" / "Murakkabat"

# --------------------------------------------------------------------------
# Themes: every page uses the same skeleton but a different look.
#   head  = header style (never green, never sticky, always small)
#   card  = card style      tabs = tab style      table = comparison table style
#   pal   = per-dawa colours (colour, soft background) – one colour per dawa,
#           used for its table row, its tab and its whole panel.
# --------------------------------------------------------------------------
THEMES = [
    dict(name="indigo", page="#f5f6fb", line="#dfe2ef", ink="#1f2430", muted="#5a6275",
         hbg="#3f4a8f", hfg="#ffffff", hsub="#e3e6fb", head="solid", card="stripe", tabs="pill", table="tint",
         thbg="#e8eafa", thfg="#3f4a8f",
         pal=[("#a85f00", "#fff4d6"), ("#9b2c4f", "#fdebf1"), ("#0f766e", "#def3f0"), ("#5b3fb0", "#efeafc"),
              ("#1d5fa8", "#e4effb"), ("#b4432a", "#fdeae4"), ("#7a5c00", "#fbf3d5"), ("#8a2f8a", "#f8e8f8")]),
    dict(name="sky", page="#f6f8fb", line="#dde3ec", ink="#232a36", muted="#5a6577",
         hbg="#e4ebfa", hfg="#1f2d57", hsub="#3d4c7a", head="soft", card="pilllabel", tabs="box", table="split",
         thbg="#2d3a54", thfg="#ffffff",
         pal=[("#b8234d", "#fdecf1"), ("#b86a06", "#fff3df"), ("#6a43b8", "#f1ebfc"), ("#1f6fa3", "#e5f2fb"),
              ("#a33b1f", "#fcebe5"), ("#0e7490", "#e0f4f8"), ("#8b5a00", "#fbf1dc"), ("#9d2a7a", "#fbe9f5")]),
    dict(name="plum", page="#faf7fb", line="#e9dfee", ink="#2a2230", muted="#6b5f72",
         hbg="linear-gradient(135deg,#5b2a6e,#7d3c8f)", hfg="#ffffff", hsub="#f1e3f7", head="solid", card="top", tabs="under",
         table="lined", thbg="#5b2a6e", thfg="#ffffff",
         pal=[("#7d3c8f", "#f5ebf8"), ("#c2410c", "#fff0e6"), ("#1e6091", "#e6f0f8"), ("#a1123d", "#fde8ee"),
              ("#9a6700", "#fcf3d9"), ("#0f6f7a", "#e1f3f5"), ("#4c4fb0", "#ebecfb"), ("#8f3b1b", "#f8ebe4")]),
    dict(name="sand", page="#fbf8f2", line="#ece3d3", ink="#2d261b", muted="#6e6250",
         hbg="#fff3dc", hfg="#6b3e00", hsub="#8a5a1a", head="soft", card="outline", tabs="pill", table="tint",
         thbg="#7a4a12", thfg="#ffffff",
         pal=[("#b45309", "#fff1dc"), ("#9f1239", "#fde9ee"), ("#1d4ed8", "#e8eefd"), ("#7e22ce", "#f4e9fd"),
              ("#0e7490", "#e1f3f7"), ("#a16207", "#fcf4d6"), ("#be123c", "#fdeaee"), ("#4338ca", "#ecebfc")]),
    dict(name="slate", page="#f4f6f9", line="#dbe1e8", ink="#1e2733", muted="#586474",
         hbg="#2f3b4e", hfg="#ffffff", hsub="#d5dce7", head="solid", card="shadow", tabs="box", table="split",
         thbg="#2f3b4e", thfg="#ffffff",
         pal=[("#c2410c", "#fff0e7"), ("#1d4ed8", "#e8eefd"), ("#a21caf", "#fbe9fc"), ("#b91c1c", "#fdeaea"),
              ("#0f766e", "#e0f3f1"), ("#a16207", "#fcf3d8"), ("#6d28d9", "#f1eafd"), ("#be185d", "#fde9f2")]),
    dict(name="rose", page="#fdf7f8", line="#f0dfe3", ink="#2e2126", muted="#735e65",
         hbg="#fde8ec", hfg="#8a1d3b", hsub="#a2445f", head="line", card="stripe", tabs="under", table="lined",
         thbg="#fbe1e7", thfg="#8a1d3b",
         pal=[("#be123c", "#fdeaee"), ("#1e40af", "#e8edfb"), ("#b45309", "#fff1dc"), ("#6b21a8", "#f3e9fb"),
              ("#0e7490", "#e1f3f7"), ("#9d174d", "#fce8f1"), ("#854d0e", "#faf0dc"), ("#3730a3", "#ebeafb")]),
    dict(name="ocean", page="#f3f8fb", line="#d6e5ee", ink="#16262f", muted="#52666f",
         hbg="linear-gradient(135deg,#124e78,#1b6a9c)", hfg="#ffffff", hsub="#d8ebf7", head="solid", card="pilllabel",
         tabs="pill", table="tint", thbg="#dcecf6", thfg="#124e78",
         pal=[("#1b6a9c", "#e4f1fa"), ("#b4532a", "#fcede5"), ("#8b3fa8", "#f5ebfa"), ("#a8174a", "#fce7ee"),
              ("#8a6200", "#fbf2d6"), ("#0b7a75", "#dff4f2"), ("#4b52c4", "#ebecfc"), ("#a03a14", "#fbeae2")]),
    dict(name="amber", page="#fffaf3", line="#f1e4cc", ink="#2b2216", muted="#6f604a",
         hbg="#ffffff", hfg="#9a4d00", hsub="#7a5a2c", head="line", card="top", tabs="box", table="lined",
         thbg="#9a4d00", thfg="#ffffff",
         pal=[("#c05600", "#fff0de"), ("#a3204a", "#fce8ef"), ("#2759b8", "#e7eefb"), ("#7b35b5", "#f3eafb"),
              ("#0d7383", "#e0f3f5"), ("#8f6a00", "#fbf3d4"), ("#b42318", "#fdebe9"), ("#4a3fb0", "#ecebfb")]),
    dict(name="lavender", page="#f8f7fd", line="#e3e0f2", ink="#232036", muted="#5f5b78",
         hbg="#ece9fb", hfg="#3b2f86", hsub="#5a4fa3", head="soft", card="shadow", tabs="under", table="tint",
         thbg="#3b2f86", thfg="#ffffff",
         pal=[("#5b45c4", "#efecfc"), ("#c2410c", "#fff0e7"), ("#b0124f", "#fde8ef"), ("#1f6fa3", "#e5f2fb"),
              ("#8f5b00", "#fbf1d9"), ("#0f766e", "#e0f3f1"), ("#a3329e", "#faeaf9"), ("#9a3412", "#fcece4")]),
    dict(name="steel", page="#f5f7f8", line="#dde3e6", ink="#1f282d", muted="#5c686e",
         hbg="#455a64", hfg="#ffffff", hsub="#dbe5ea", head="solid", card="outline", tabs="pill", table="split",
         thbg="#eceff1", thfg="#37474f",
         pal=[("#d14d00", "#fff0e5"), ("#6a3fb5", "#f1ebfc"), ("#1565c0", "#e7f0fc"), ("#ad1457", "#fce8f1"),
              ("#00838f", "#e0f5f6"), ("#8d6e00", "#faf3d6"), ("#c62828", "#fdeaea"), ("#4527a0", "#eceafa")]),
]

SECTION_ICONS = [
    ("وجہ تسمیہ", "🏷️"), ("جزء خاص", "⭐"), ("جز خاص", "⭐"), ("جزو خاص", "⭐"),
    ("اجزاء", "🧺"), ("طریقہ", "⚗️"), ("افعال", "⚡"), ("خواص", "⚡"), ("محل", "🩺"),
    ("مواقع", "🩺"), ("مقدار", "🥄"), ("خوراک", "🥄"), ("نوٹ", "📝"), ("فرق", "⚖️"),
    ("موازنہ", "⚖️"), ("تعریف", "📖"), ("مطلب", "📖"), ("معنی", "📖"), ("فائدہ", "✅"),
    ("فوائد", "✅"), ("احتیاط", "⚠️"), ("مضر", "⚠️"), ("مصلح", "🛡️"), ("قسم", "🗂️"),
    ("اقسام", "🗂️"), ("استعمال", "🩺"), ("نام", "🏷️"), ("تاریخ", "📜"), ("مدت", "⏳"),
]


def icon_for(label):
    for key, ic in SECTION_ICONS:
        if key in label:
            return ic
    return "📌"


# --------------------------------------------------------------------------
# inline formatting
# --------------------------------------------------------------------------
NUM_RE = re.compile(r"\d+(?:[.,/:]\d+)*(?:\s*[-–]\s*\d+(?:[.,/:]\d+)*)?%?")
LAT_RE = re.compile(r"[A-Za-z][A-Za-z0-9.,'’&/\-+ ]*[A-Za-z0-9.]|[A-Za-z]")


def _wrap_plain(txt):
    """escape + isolate Latin runs and number runs (fixes RTL/LTR mix-ups)."""
    out = []
    pos = 0
    pat = re.compile(LAT_RE.pattern + "|" + NUM_RE.pattern)
    for m in pat.finditer(txt):
        out.append(html.escape(txt[pos:m.start()], quote=False))
        tok = m.group(0)
        if re.match(r"[A-Za-z]", tok):
            out.append('<bdi class="en" dir="ltr">%s</bdi>' % html.escape(tok, quote=False))
        else:
            out.append('<bdi class="n" dir="ltr">%s</bdi>' % html.escape(tok, quote=False))
        pos = m.end()
    out.append(html.escape(txt[pos:], quote=False))
    return "".join(out)


def fmt(txt):
    """*key* -> highlighted span; everything else escaped and bidi-isolated."""
    parts = re.split(r"\*([^*]+)\*", txt)
    out = []
    for i, p in enumerate(parts):
        if i % 2:
            out.append('<span class="key">%s</span>' % _wrap_plain(p))
        else:
            out.append(_wrap_plain(p))
    return "".join(out)


def split_bar(s):
    return [x.strip() for x in s.split("|")]


# --------------------------------------------------------------------------
# parser
# --------------------------------------------------------------------------
class Part:
    """One section of a page: its own comparison table, tab bar and panels."""

    def __init__(self, pid=None, label=None):
        self.id = pid
        self.label = label
        self.meta = {}
        self.panels = []  # dict(id, tab, banner, cmp, blocks)


class Page:
    def __init__(self):
        self.meta = {}
        self.parts = []

    def get(self, part, key, default=None):
        return part.meta.get(key, self.meta.get(key, default))


def parse(text, src_name):
    page = Page()
    part = None
    panel = None
    block = None
    seen = set()
    for ln_no, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("//"):
            continue
        where = "%s:%d" % (src_name, ln_no)
        if panel is None and re.match(r"^(title|theme|cmpnote|cmphead|cmptitle):", line):
            k, v = line.split(":", 1)
            (part.meta if part is not None else page.meta)[k] = v.strip()
            continue
        if line.startswith("@@@"):
            pid, label = split_bar(line[3:])
            part = Part(pid, label)
            page.parts.append(part)
            panel = block = None
            continue
        if line.startswith("==="):
            pid, tab = split_bar(line[3:])
            if pid in seen:
                raise SystemExit("%s: duplicate panel id %s" % (where, pid))
            seen.add(pid)
            if part is None:
                part = Part()
                page.parts.append(part)
            panel = dict(id=pid, tab=tab, banner=None, cmp=None, blocks=[], where=where)
            part.panels.append(panel)
            block = None
            continue
        if panel is None:
            raise SystemExit("%s: content before first panel" % where)
        if line.startswith("banner:"):
            panel["banner"] = split_bar(line[7:])
            continue
        if line.startswith("cmp:"):
            f = split_bar(line[4:])
            head = page.get(part, "cmphead")
            want = len(split_bar(head)) if head else 4
            if len(f) != want:
                raise SystemExit("%s: cmp needs %d fields" % (where, want))
            panel["cmp"] = f
            continue
        if line.startswith("## "):
            lab = line[3:].strip()
            kind = "card"
            if lab.startswith("!"):
                kind, lab = "note", lab[1:].strip()
            block = dict(kind=kind, label=lab, items=[])
            panel["blocks"].append(block)
            continue
        if line.startswith("?? "):
            block = dict(kind="memo", label=line[3:].strip(), items=[])
            panel["blocks"].append(block)
            continue
        if block is None:
            raise SystemExit("%s: line outside a card: %s" % (where, line))
        block["items"].append(line)
    return page


def render_items(lines):
    out = []
    i = 0
    n = len(lines)

    def run(prefix):
        nonlocal i
        got = []
        while i < n and lines[i].startswith(prefix):
            got.append(lines[i][len(prefix):].strip())
            i += 1
        return got

    while i < n:
        ln = lines[i]
        if ln.startswith("- "):
            items = run("- ")
            out.append('<ul class="dots">' + "".join("<li>%s</li>" % fmt(x) for x in items) + "</ul>")
        elif ln.startswith("+ "):
            items = run("+ ")
            out.append('<ol class="steps">' + "".join("<li>%s</li>" % fmt(x) for x in items) + "</ol>")
        elif ln.startswith("ing:") or ln.startswith("grp:"):
            rows = []
            while i < n and (lines[i].startswith("ing:") or lines[i].startswith("grp:")):
                l2 = lines[i]
                if l2.startswith("ing:"):
                    name, *am = split_bar(l2[4:])
                    am = am[0] if am else ""
                    rows.append('<li><span class="nm">%s</span>%s</li>' % (
                        fmt(name), ('<span class="am">%s</span>' % fmt(am)) if am else ""))
                else:
                    am, names = l2[4:].split("::", 1)
                    chips = "".join('<span class="chip">%s</span>' % fmt(x) for x in split_bar(names))
                    rows.append('<li class="grp"><span class="am">%s</span><div class="chips">%s</div></li>' % (
                        fmt(am.strip()), chips))
                i += 1
            out.append('<ul class="ing">' + "".join(rows) + "</ul>")
        elif ln.startswith("chips:"):
            out.append('<div class="chips">' + "".join(
                '<span class="chip">%s</span>' % fmt(x) for x in split_bar(ln[6:])) + "</div>")
            i += 1
        elif ln.startswith("dose:"):
            f = split_bar(ln[5:])
            rest = "<br>".join(fmt(x) for x in f[1:])
            out.append('<div class="dose"><span class="num">%s</span>%s</div>' % (
                fmt(f[0]), ("<br>" + rest) if rest else ""))
            i += 1
        elif ln.startswith("formula:"):
            toks = re.split(r"\s+([+=←→])\s+", ln[8:].strip())
            h = []
            for k, t in enumerate(toks):
                h.append('<i>%s</i>' % html.escape(t) if k % 2 else '<span>%s</span>' % fmt(t))
            out.append('<div class="formula">%s</div>' % "".join(h))
            i += 1
        elif ln.startswith("chain:"):
            nodes = [x.strip() for x in ln[6:].split(">")]
            h = '<span class="arr">◄</span>'.join('<span class="node">%s</span>' % fmt(x) for x in nodes)
            out.append('<div class="chain">%s</div>' % h)
            i += 1
        elif ln.startswith("grid:"):
            cells = []
            for c in ln[5:].split(";;"):
                f = split_bar(c)
                cells.append('<div class="mcell"><span class="big">%s</span>%s</div>' % (
                    fmt(f[0]), ('<span class="sm">%s</span>' % fmt(f[1])) if len(f) > 1 else ""))
            out.append('<div class="mgrid">%s</div>' % "".join(cells))
            i += 1
        elif ln.startswith("table:"):
            head = split_bar(ln[6:])
            i += 1
            rows = []
            while i < n and lines[i].startswith("row:"):
                rows.append(split_bar(lines[i][4:]))
                i += 1
            th = "".join("<th>%s</th>" % fmt(x) for x in head)
            tb = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % fmt(c) for c in r) for r in rows)
            out.append('<table class="mini"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (th, tb))
        elif ln.startswith("sub:"):
            out.append('<div class="subh">%s</div>' % fmt(ln[4:].strip()))
            i += 1
        elif ln.startswith("tip:"):
            out.append('<p class="tip">💡 %s</p>' % fmt(ln[4:].strip()))
            i += 1
        else:
            out.append("<p>%s</p>" % fmt(ln))
            i += 1
    return "".join(out)


def render_block(b):
    body = render_items(list(b["items"]))
    if b["kind"] == "memo":
        return ('<div class="memo"><div class="memo-title">🧠 %s</div>%s</div>' % (fmt(b["label"]), body))
    cls = "card note" if b["kind"] == "note" else "card"
    ic = icon_for(b["label"])
    return ('<div class="%s"><div class="label"><span class="ic" aria-hidden="true">%s</span>%s</div>%s</div>' % (
        cls, ic, fmt(b["label"]), body))


def afaal_list(s):
    items = [x.strip() for x in re.split(r"[؛;]", s) if x.strip()]
    if len(items) == 1:
        return fmt(items[0])
    return "<ul>" + "".join("<li>%s</li>" % fmt(x) for x in items) + "</ul>"


# --------------------------------------------------------------------------
CSS = r"""
:root{--page:%(page)s;--line:%(line)s;--ink:%(ink)s;--muted:%(muted)s;--card:#fff;
  --hbg:%(hbg)s;--hfg:%(hfg)s;--hsub:%(hsub)s;--thbg:%(thbg)s;--thfg:%(thfg)s;%(palvars)s}
*{box-sizing:border-box;scrollbar-width:none;-ms-overflow-style:none}
*::-webkit-scrollbar{display:none;width:0;height:0}
html{-webkit-text-size-adjust:100%%;text-size-adjust:100%%}
body{margin:0;background:var(--page);color:var(--ink);
  font-family:"Noto Nastaliq Urdu","Jameel Noori Nastaleeq","Alvi Nastaleeq",serif;
  font-size:clamp(17px,4.5vw,20px);line-height:2.25;overflow-x:hidden;min-height:100vh;
  display:flex;flex-direction:column;-webkit-font-smoothing:antialiased}
[hidden]{display:none!important}
p{margin:0 0 2px}
.en{font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;font-size:.78em;color:var(--muted);
  unicode-bidi:isolate;letter-spacing:.1px}
.n{unicode-bidi:isolate;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;font-size:.92em}
.key{color:var(--c,var(--ink));font-weight:700}

/* header: small, not sticky, never green */
.top{background:var(--hbg);color:var(--hfg);text-align:center;padding:6px 14px 8px}
.top h1{margin:0;font-size:1.3em;line-height:2}
.top p{margin:0;font-size:.82em;line-height:1.9;color:var(--hsub)}
.h-soft .top{border-bottom:3px solid var(--line)}
.h-line .top{border-bottom:4px solid var(--hfg)}

main{flex:1;width:100%%;max-width:860px;margin:0 auto;padding:12px 12px 26px}

/* comparison table */
.cmp-title{margin:2px 2px 4px;font-size:1em;line-height:2;color:var(--ink)}
.cmp{width:100%%;table-layout:fixed;border-collapse:separate;border-spacing:0;font-size:.8em;line-height:2;
  background:#fff;border:1px solid var(--line);border-radius:12px;overflow:hidden}
.cmp th,.cmp td{padding:4px 6px;text-align:right;vertical-align:top;overflow-wrap:anywhere;word-break:normal}
.cmp th{background:var(--thbg);color:var(--thfg);font-weight:700;font-size:.95em;text-align:center}
.cmp col.c1{width:22%%}.cmp col.c2{width:19%%}.cmp col.c3{width:34%%}.cmp col.c4{width:25%%}
.cmp tbody tr{cursor:pointer;background:var(--rb)}
.cmp tbody tr+tr td{border-top:1px solid var(--line)}
.cmp td:first-child{border-inline-start:5px solid var(--rc);color:var(--rc);font-weight:700}
.cmp ul{margin:0;padding:0;list-style:none}
.cmp li{position:relative;padding-inline-start:10px}
.cmp li::before{content:"";position:absolute;inset-inline-start:0;top:1em;width:5px;height:5px;border-radius:50%%;background:var(--rc)}
.cmp tbody tr:focus-visible{outline:3px solid var(--rc);outline-offset:-3px}
.cmp tbody tr:active{filter:brightness(.97)}
.tb-split .cmp{border:0;background:transparent;border-spacing:0 6px;border-radius:0}
.tb-split .cmp td{border-top:0!important}
.tb-split .cmp th:first-child,.tb-split .cmp td:first-child{border-radius:0 10px 10px 0}
.tb-split .cmp th:last-child,.tb-split .cmp td:last-child{border-radius:10px 0 0 10px}
.tb-lined .cmp tbody tr{background:#fff}
.tb-lined .cmp tbody tr:nth-child(even){background:var(--page)}
.cmp-note{margin:6px 2px 10px;font-size:.82em;color:var(--muted);line-height:2}

/* tabs: wrap onto rows, never scroll */
.tabs{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 12px}
.tab{flex:1 1 auto;min-width:calc(25%% - 6px);font:inherit;font-size:.82em;line-height:1.9;padding:5px 8px 4px;
  border:1.5px solid var(--tc);background:#fff;color:var(--tc);border-radius:12px;cursor:pointer;
  transition:background .15s,color .15s}
.tab[aria-selected="true"]{background:var(--tc);color:#fff;font-weight:700}
.tab:focus-visible{outline:3px solid var(--ink);outline-offset:2px}
.tb-box .tab{border-radius:8px;border-width:1px;border-bottom-width:4px}
.tb-under .tab{border:0;border-bottom:3px solid var(--tc);border-radius:10px 10px 4px 4px;background:var(--tb)}
.tb-under .tab[aria-selected="true"]{background:var(--tc)}
.tb-pill .tab{border-radius:999px}

/* panels */
.panel{--c:var(--pc);--bg:var(--pb);animation:fade .22s ease-out}
@keyframes fade{from{opacity:0}to{opacity:1}}
.banner{background:var(--c);color:#fff;border-radius:16px;padding:6px 16px 6px;text-align:center;margin:0 0 12px}
.banner .big{font-size:1.35em;line-height:2.1}
.banner .small{font-size:.86em;line-height:2;opacity:.95}

.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:8px 15px 10px;margin:0 0 12px}
.card .label{display:inline-flex;align-items:center;gap:6px;font-weight:700;color:var(--c);font-size:.98em;line-height:2.1;margin-bottom:2px}
.cs-stripe .card{border-inline-start:6px solid var(--c)}
.cs-pilllabel .card .label{background:var(--bg);border-radius:999px;padding:0 12px}
.cs-top .card{border-top:5px solid var(--c)}
.cs-outline .card{border:1.5px solid var(--c)}
.cs-outline .card .label{border-bottom:2px dotted var(--c);border-radius:0}
.cs-shadow .card{border:0;box-shadow:0 2px 10px rgba(20,30,50,.08)}
.cs-shadow .card .label{background:var(--bg);padding:0 12px;border-radius:10px}
.card.note{background:#f3f8ff;border-color:#c9dcf3}
.card.note .label{color:#1f4f82;background:transparent}

ul.dots{list-style:none;margin:0;padding:0}
ul.dots li{position:relative;padding-inline-start:20px;margin:1px 0}
ul.dots li::before{content:"";position:absolute;inset-inline-start:3px;top:1.05em;width:9px;height:9px;border-radius:50%%;background:var(--c)}
ol.steps{list-style:none;margin:0;padding:0;counter-reset:s}
ol.steps li{counter-increment:s;position:relative;padding-inline-start:38px;margin:3px 0;min-height:32px}
ol.steps li::before{content:counter(s);position:absolute;inset-inline-start:0;top:.5em;width:27px;height:27px;border-radius:50%%;
  background:var(--c);color:#fff;font:700 13px/27px system-ui,sans-serif;text-align:center}

.chips{display:flex;flex-wrap:wrap;gap:5px 7px;margin:3px 0}
.chip{background:var(--bg);color:var(--ink);border-radius:9px;padding:0 10px;line-height:2.05}
.card>.chips .chip{color:var(--c);font-weight:700;border:1.5px solid var(--c)}

ul.ing{list-style:none;margin:0;padding:0}
ul.ing li{display:flex;justify-content:space-between;align-items:baseline;gap:10px;padding:2px 0;border-bottom:1px dashed var(--line)}
ul.ing li:last-child{border-bottom:0}
ul.ing li.grp{display:block;padding:5px 0}
.am{white-space:nowrap;background:var(--bg);color:var(--c);border-radius:8px;padding:0 10px;font-size:.92em;font-weight:700}
ul.ing li.grp .am{display:inline-block;margin-bottom:2px}

.dose{background:var(--bg);border:2px dashed var(--c);border-radius:12px;padding:4px 12px;text-align:center}
.dose .num{color:var(--c);font-size:1.12em;font-weight:700}

.formula{display:flex;flex-wrap:wrap;gap:6px;align-items:center;justify-content:center;margin:6px 0}
.formula span{background:var(--bg);color:var(--c);border-radius:10px;padding:0 12px;font-weight:700}
.formula i{font-style:normal;color:var(--muted);font-family:system-ui,sans-serif}

.subh{color:var(--c);font-size:.9em;margin:6px 0 0;font-weight:700}
.tip{font-size:.88em;color:var(--muted);margin-top:4px}

table.mini{width:100%%;table-layout:fixed;border-collapse:collapse;font-size:.82em;line-height:2;margin:4px 0}
table.mini th,table.mini td{border:1px solid var(--line);padding:3px 6px;text-align:right;vertical-align:top;overflow-wrap:anywhere}
table.mini th{background:var(--bg);color:var(--c)}

/* memory aid */
.memo{background:#fffbea;border:2px solid #f0d46a;border-radius:14px;padding:8px 14px 10px;margin:0 0 12px}
.memo-title{font-weight:700;color:#7a5b00;font-size:.98em;line-height:2.1}
.memo .key{background:#ffe78f;color:#4a3700;border-radius:6px;padding:0 5px}
.memo ul.dots li::before{background:#d4a50a}
.chain{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;margin:6px 0}
.chain .node{background:#fff;border:1.5px solid #e2c34f;border-radius:10px;padding:0 10px;line-height:2.1}
.chain .arr{color:#b08900;font-family:system-ui,sans-serif}
.mgrid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:6px 0}
.mcell{background:#fff;border:1px solid #f0e2a8;border-radius:12px;padding:3px 10px;line-height:2}
.mcell .big{display:block;color:#6b4f00;font-weight:700;font-size:.92em}
.mcell .sm{display:block;font-size:.84em;color:var(--muted)}

.footer { background: #2d3748; color: white; text-align: center; padding: 20px; font-size: 0.9em; }
.footer p{margin:0;line-height:1.6}

@media (max-width:360px){.mgrid{grid-template-columns:1fr}.tab{min-width:calc(33%% - 6px)}}
@media (min-width:700px){
  main{padding:18px 20px 30px}
  .cmp{font-size:.9em}
  .tab{font-size:.9em;min-width:calc(20%% - 6px)}
  .top h1{font-size:1.45em}
}
@media (prefers-reduced-motion:reduce){.panel{animation:none}}
"""

JS = r"""
(function(){
  var tabs=[].slice.call(document.querySelectorAll('[role="tab"]'));
  var panels=[].slice.call(document.querySelectorAll('[role="tabpanel"]'));
  var bar=document.getElementById('tabbar');
  function show(i,focus){
    tabs.forEach(function(t,k){var on=k===i;t.setAttribute('aria-selected',on?'true':'false');t.tabIndex=on?0:-1;panels[k].hidden=!on;});
    if(focus)tabs[i].focus();
    if(history.replaceState)history.replaceState(null,'','#'+panels[i].id);
  }
  tabs.forEach(function(t,i){
    t.addEventListener('click',function(){show(i);});
    t.addEventListener('keydown',function(e){var n=tabs.length;
      if(e.key==='ArrowLeft'){e.preventDefault();show((i+1)%n,true);}
      else if(e.key==='ArrowRight'){e.preventDefault();show((i-1+n)%n,true);}});
  });
  function openRow(r){
    var id=r.getAttribute('data-go');
    for(var k=0;k<panels.length;k++){if(panels[k].id===id){show(k);break;}}
    var calm=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    bar.scrollIntoView({behavior:calm?'auto':'smooth',block:'start'});
  }
  [].slice.call(document.querySelectorAll('tr[data-go]')).forEach(function(r){
    r.addEventListener('click',function(){openRow(r);});
    r.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();openRow(r);}});
  });
  var h=(location.hash||'').slice(1);
  for(var k=0;k<panels.length;k++){if(panels[k].id===h){show(k);break;}}
})();
"""


# extra CSS / JS only for pages made of several parts (one syllabus topic, several sections)
PARTS_CSS = r"""
/* part switcher: a small segmented control above each part's table */
.parts{display:flex;flex-wrap:wrap;gap:6px;margin:2px 0 12px;padding:5px;background:#fff;
  border:1px solid var(--line);border-radius:14px}
.pbtn{flex:1 1 0;min-width:calc(33% - 6px);font:inherit;font-size:.8em;line-height:1.9;padding:5px 8px 4px;
  border:1.5px solid transparent;background:transparent;color:var(--muted);border-radius:10px;cursor:pointer;
  transition:background .15s,color .15s}
.pbtn[aria-selected="true"]{background:var(--thbg);color:var(--thfg);border-color:var(--thfg);font-weight:700}
.pbtn:focus-visible{outline:3px solid var(--ink);outline-offset:2px}
.part{animation:fade .2s ease}
@media (prefers-reduced-motion:reduce){.part{animation:none}}
"""

JS_PARTS = r"""
(function(){
  var pbtns=[].slice.call(document.querySelectorAll('.pbtn'));
  var parts=[].slice.call(document.querySelectorAll('.part'));
  var api=[];
  function setHash(id){if(history.replaceState)history.replaceState(null,'','#'+id);}
  function showPart(j,focus){
    pbtns.forEach(function(b,k){var on=k===j;b.setAttribute('aria-selected',on?'true':'false');b.tabIndex=on?0:-1;parts[k].hidden=!on;});
    if(focus)pbtns[j].focus();
  }
  pbtns.forEach(function(b,j){
    b.addEventListener('click',function(){showPart(j);api[j].show(api[j].cur);});
    b.addEventListener('keydown',function(e){var n=pbtns.length,k=-1;
      if(e.key==='ArrowLeft')k=(j+1)%n;else if(e.key==='ArrowRight')k=(j-1+n)%n;
      if(k>=0){e.preventDefault();showPart(k,true);api[k].show(api[k].cur);}});
  });
  parts.forEach(function(part){
    var tabs=[].slice.call(part.querySelectorAll('[role="tab"]'));
    var panels=[].slice.call(part.querySelectorAll('[role="tabpanel"]'));
    var bar=part.querySelector('.tabs');
    var o={cur:0,panels:panels};
    function show(i,focus){
      o.cur=i;
      tabs.forEach(function(t,k){var on=k===i;t.setAttribute('aria-selected',on?'true':'false');t.tabIndex=on?0:-1;panels[k].hidden=!on;});
      if(focus)tabs[i].focus();
      setHash(panels[i].id);
    }
    o.show=show;api.push(o);
    tabs.forEach(function(t,i){
      t.addEventListener('click',function(){show(i);});
      t.addEventListener('keydown',function(e){var n=tabs.length;
        if(e.key==='ArrowLeft'){e.preventDefault();show((i+1)%n,true);}
        else if(e.key==='ArrowRight'){e.preventDefault();show((i-1+n)%n,true);}});
    });
    function openRow(r){
      var id=r.getAttribute('data-go');
      for(var k=0;k<panels.length;k++){if(panels[k].id===id){show(k);break;}}
      var calm=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      bar.scrollIntoView({behavior:calm?'auto':'smooth',block:'start'});
    }
    [].slice.call(part.querySelectorAll('tr[data-go]')).forEach(function(r){
      r.addEventListener('click',function(){openRow(r);});
      r.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();openRow(r);}});
    });
  });
  var h=(location.hash||'').slice(1);
  for(var j=0;j<parts.length;j++){
    if(parts[j].id===h){showPart(j);break;}
    var ps=api[j].panels,hit=false;
    for(var k=0;k<ps.length;k++){if(ps[k].id===h){showPart(j);api[j].show(k);hit=true;break;}}
    if(hit)break;
  }
})();
"""


def render_part(page, part, t, pal, sel_part, tabbar_id):
    """Render one part: (comparison table, tab bar, panels, css rules)."""
    # colour per panel: intro / general panels use the header-ish neutral, dawa panels cycle palette
    rows, tabs, panels_html, rules = [], [], [], []
    ci = 0
    for idx, p in enumerate(part.panels):
        if p["cmp"] is None and idx == 0:
            col, bg = ("#475569", "#eef1f6") if t["head"] != "solid" or t["hbg"].startswith("linear") else (t["hbg"], "#eef0f6")
            if col.startswith("linear") or col.lower() in ("#ffffff", "#fff"):
                col = "#475569"
        else:
            col, bg = pal[ci % len(pal)]
            ci += 1
        rules.append("#%s,.tab-%s,.row-%s{--pc:%s;--pb:%s;--tc:%s;--tb:%s;--rc:%s;--rb:%s}" % (
            p["id"], p["id"], p["id"], col, bg, col, bg, col, bg))
        sel = idx == 0
        tabs.append('<button class="tab tab-%s" role="tab" id="t-%s" aria-controls="%s" aria-selected="%s"%s>%s</button>' % (
            p["id"], p["id"], p["id"], "true" if sel else "false", "" if sel else ' tabindex="-1"', fmt(p["tab"])))
        body = []
        if p["banner"]:
            big = p["banner"][0]
            small = p["banner"][1] if len(p["banner"]) > 1 else ""
            body.append('<div class="banner"><div class="big">%s</div>%s</div>' % (
                fmt(big), ('<div class="small">%s</div>' % fmt(small)) if small else ""))
        body.extend(render_block(b) for b in p["blocks"])
        panels_html.append('<section class="panel" role="tabpanel" id="%s" aria-labelledby="t-%s"%s>%s</section>' % (
            p["id"], p["id"], "" if sel else " hidden", "".join(body)))
        if p["cmp"]:
            cells = [fmt(p["cmp"][0])] + [afaal_list(x) for x in p["cmp"][1:]]
            rows.append('<tr class="row-%s" data-go="%s" tabindex="0">%s</tr>' % (
                p["id"], p["id"], "".join("<td>%s</td>" % c for c in cells)))

    cmpnote = page.get(part, "cmpnote", "")
    table = ""
    if rows:
        head = page.get(part, "cmphead")
        if head:
            heads = split_bar(head)
            cols = '<colgroup><col style="width:30%%">%s</colgroup>' % ("<col>" * (len(heads) - 1))
            hint = "👆 کسی بھی قطار پر دبائیں، وہ سبق کھل جائے گا۔"
        else:
            heads = ["نام", "جزء خاص", "افعال", "مقدار خوراک"]
            cols = '<colgroup><col class="c1"><col class="c2"><col class="c3"><col class="c4"></colgroup>'
            hint = "👆 کسی بھی قطار پر دبائیں، اس دوا کا پورا سبق کھل جائے گا۔"
        table = ('<h2 class="cmp-title">📋 %s</h2>'
                 '<table class="cmp" aria-label="موازنہ">%s'
                 '<thead><tr>%s</tr></thead><tbody>%s</tbody></table>'
                 '<p class="cmp-note">%s%s</p>') % (
            fmt(page.get(part, "cmptitle", "ایک نظر میں موازنہ")), cols,
            "".join("<th>%s</th>" % fmt(h) for h in heads), "".join(rows), hint,
            (" " + fmt(cmpnote)) if cmpnote else "")
    tabbar = '<div class="tabs" role="tablist" id="%s" aria-label="ادویہ">%s</div>' % (tabbar_id, "".join(tabs))
    return table, tabbar, "\n".join(panels_html), rules


def build(src_path):
    term = src_path.parent.name
    name = src_path.stem
    page = parse(src_path.read_text(encoding="utf-8"), "%s/%s" % (term, src_path.name))
    t = THEMES[int(page.meta.get("theme", "0")) % len(THEMES)]
    pal = t["pal"]
    palvars = "".join("--c%d:%s;--b%d:%s;" % (i, c, i, b) for i, (c, b) in enumerate(pal))
    css = CSS % dict(t, palvars=palvars)

    rules = []
    if len(page.parts) == 1:
        # ordinary page: table, one tab bar, panels
        table, tabbar, panels, rules = render_part(page, page.parts[0], t, pal, True, "tabbar")
        main_html = "%s\n%s\n%s" % (table, tabbar, panels)
        js = JS
    else:
        # syllabus topic made of several parts (e.g. معجون حصہ اول / دوم / سوم):
        # a small part switcher, then each part with its own table, tab bar and panels.
        btns, blocks = [], []
        for k, part in enumerate(page.parts):
            sel = k == 0
            table, tabbar, panels, r = render_part(page, part, t, pal, sel, "tabbar-" + part.id)
            rules.extend(r)
            btns.append('<button class="pbtn" role="tab" id="pt-%s" aria-controls="%s" aria-selected="%s"%s>%s</button>' % (
                part.id, part.id, "true" if sel else "false", "" if sel else ' tabindex="-1"', fmt(part.label)))
            blocks.append('<div class="part" role="tabpanel" id="%s" aria-labelledby="pt-%s"%s>\n%s\n%s\n%s\n</div>' % (
                part.id, part.id, "" if sel else " hidden", table, tabbar, panels))
        main_html = '<div class="parts" role="tablist" aria-label="حصے">%s</div>\n%s' % ("".join(btns), "\n".join(blocks))
        css += PARTS_CSS
        js = JS_PARTS

    title = page.meta.get("title", name)
    body_cls = "h-%s cs-%s tb-%s tb-%s" % (t["head"], t["card"], t["tabs"], t["table"])
    doc = """<!DOCTYPE html>
<html lang="ur" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s - مرکبات</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Nastaliq+Urdu:wght@400;700&display=swap" rel="stylesheet">
<style>%(css)s
%(rules)s
</style>
</head>
<body class="%(bcls)s">

<header class="top">
  <h1>🌿 مرکبات</h1>
  <p>ادویہ مرکبہ - آسان فہم و حفظ</p>
</header>

<main>
%(main)s
</main>

<div class="footer"> <p>© <span id="year"></span> Accela. All rights reserved</p> </div><script>document.getElementById("year").textContent = new Date().getFullYear(); </script>

<script>%(js)s</script>
</body>
</html>
""" % dict(title=html.escape(title), css=css, rules="\n".join(rules), bcls=body_cls, main=main_html, js=js)
    out = OUT / term / (name + ".html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return out


def main(argv):
    srcs = sorted(SRC.glob("*/*.txt"))
    if argv:
        srcs = [s for s in srcs if s.stem in argv]
    for s in srcs:
        o = build(s)
        print("built", o.relative_to(ROOT))


if __name__ == "__main__":
    main(sys.argv[1:])
