#!/usr/bin/env python3
"""Build the static site for rsalean.michaelponcana.com into site/dist/.

Reads data/*.json and the Lean sources (for the list of checked statements and their line numbers). Needs only
Python 3; Lean is built in CI, and the deploy script publishes only commits whose CI build passed.
"""
import html, json, pathlib, re, shutil, subprocess, datetime, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "data"
OUT = ROOT / "site" / "dist"
GH = "https://github.com/Zaangazowanie/rsa-lean"
SITE = "https://rsalean.michaelponcana.com"
e = html.escape

provs = json.loads((D / "provisions.json").read_text())
amends = json.loads((D / "amendments.json").read_text())
e18 = json.loads((D / "eighteenth.json").read_text())
sources = json.loads((D / "sources.json").read_text())["sources"]
ext_refs = json.loads((D / "external_refs.json").read_text())
byid = {p["id"]: p for p in provs}
sys.path.insert(0, str(ROOT / "tools"))
from rebuild import authorship  # noqa: E402
VERS = json.loads((D / "versions.json").read_text())["provisions"] if (D / "versions.json").exists() else {}
LABEL_RE = re.compile(r"^((?:\([^)\s]+\))+)\s(.*)$")

def version_paras(text, kind):
    """A version's text (one line per paragraph) as [{label, text}]."""
    out = []
    for line in text.split("\n"):
        m = LABEL_RE.match(line) if kind == "section" else None
        out.append({"label": m.group(1), "text": m.group(2)} if m else {"label": "", "text": line})
    return out

def version_runs(pid):
    """For each version of an amended provision: its paragraphs, and who wrote each word as at that version."""
    v = VERS[pid]
    kind = byid[pid]["kind"]
    res = []
    for k, ver in enumerate(v["versions"]):
        paras = version_paras(ver["text"], kind)
        runs = authorship(v["versions"][:k + 1], paras)
        res.append({"n": ver["n"], "d": ver["date"], "paras": paras, "text": ver["text"],
                    "runs": [[[r["w"], r["by"]] for r in runs.get(str(i), [])] for i in range(len(paras))]})
    return res

def words_html(text, runs):
    """Paragraph text with each run of words an Act wrote marked in that Act's colour (runs count words with a
    letter or digit in them, as tools/rebuild.py does)."""
    toks = text.split()
    flat = [by for w, by in runs for _ in range(w)]
    out, cur, seg, i = [], None, [], 0
    for t in toks:
        if re.search(r"\w", t) and i < len(flat):
            by = flat[i]; i += 1
        else:
            by = cur if cur is not None else 0
        if by != cur and seg:
            out.append((cur, seg)); seg = []
        cur = by
        seg.append(t)
    if seg:
        out.append((cur, seg))
    html_ = []
    for by, ws in out:
        body = linkify(" ".join(ws))
        html_.append(f'<mark class="w {era(by)}" title="{e(LT[by]["title"])}">{body}</mark>' if by else body)
    return " ".join(html_)

def url(pid):
    if pid == "pre":
        return "/preamble/"
    if pid.startswith("sch"):
        return f"/schedule/{pid[3:]}/"
    if pid.startswith("ch"):
        return f"/chapter/{pid[2:]}/"
    return f"/s/{pid[1:]}/"

def label(pid, path=""):
    sub = "".join(f"({x})" for x in path.split(".")) if path else ""
    if pid == "pre":
        return "Preamble"
    if pid.startswith("sch"):
        return f"Schedule {pid[3:]}" + (f" {sub}" if sub else "")
    if pid.startswith("ch"):
        return f"Chapter {pid[2:]}"
    return f"s {pid[1:]}{sub}"

def day_str(d):
    if not d:
        return "unknown"
    dt = datetime.date(int(d[:4]), int(d[5:7]), int(d[8:10]))
    return f"{dt.day} {dt.strftime('%B %Y')}"

# ---------------------------------------------------------------------------------------------- amendments
ORD = ["", "First", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh", "Eighth", "Ninth", "Tenth",
       "Eleventh", "Twelfth", "Thirteenth", "Fourteenth", "Fifteenth", "Sixteenth", "Seventeenth", "Eighteenth"]
for a in amends:
    cs = a.get("commencement", [])
    main = next((c for c in cs if re.match(r"(whole|rest)", c.get("scope", ""))), cs[0] if cs else None)
    a["main"] = main
    a["date"] = main["date"] if main else None
touching = {}
for a in amends:
    for c in a["changes"]:
        touching.setdefault(c["target"], [])
        if a["n"] not in [x["n"] for x in touching[c["target"]]]:
            touching[c["target"]].append({"n": a["n"], "date": a["date"], "op": c["op"], "actSection": c["actSection"],
                                          "title": a["title"]})

# ---------------------------------------------------------------------------------------------- Lean statements
def lean_statements():
    out = []
    for f in sorted(ROOT.glob("RsaLean/**/*.lean")):
        rel = f.relative_to(ROOT).as_posix()
        lines = f.read_text().split("\n")
        doc = None
        i = 0
        while i < len(lines):
            l = lines[i]
            if l.startswith("/--"):
                buf = [l]
                while not buf[-1].rstrip().endswith("-/") and i + 1 < len(lines):
                    i += 1
                    buf.append(lines[i])
                doc = " ".join(x.strip() for x in buf)[3:-2].strip()
            elif l.startswith("theorem "):
                name = l.split()[1]
                stmt = [l]
                j = i
                while ":= by" not in lines[j] and j + 1 < len(lines) and not lines[j].rstrip().endswith(":= by"):
                    j += 1
                    stmt.append(lines[j])
                out.append({"name": name, "file": rel, "line": i + 1, "doc": doc or "",
                            "stmt": "\n".join(stmt).split(":= by")[0].strip()})
                doc = None
            elif l.strip() and not l.startswith("--"):
                if not l.startswith("/-") and not l.startswith(" "):
                    doc = doc if l.startswith("@[") else None
            i += 1
    return out

stmts = lean_statements()
defs = {}
for f in sorted(ROOT.glob("RsaLean/**/*.lean")):
    for n, l in enumerate(f.read_text().split("\n"), 1):
        m = re.match(r"def (\w+) : Provision", l)
        if m:
            defs[m.group(1)] = (f.relative_to(ROOT).as_posix(), n)

def about(st):
    """Which provisions a statement is about."""
    ids = set()
    m = re.match(r"(s\d+[A-Z]?|sch\d+[AB]?|pre)_refs$", st["name"])
    if m:
        ids.add(m.group(1))
    m = re.match(r"anchor_(s\d+[A-Z]?)_", st["name"]) or re.match(r"anchor_(s\d+[A-Z]?)$", st["name"])
    if m:
        ids.add(m.group(1))
    for x in re.findall(r"\b(s\d{1,3}[A-Z]?|sch\d[AB]?)\b", st["stmt"] + " " + st["doc"]):
        if x in byid:
            ids.add(x)
    for x in re.findall(r"key!\"(s\d{1,3}[A-Z]?)\"", st["stmt"]):
        ids.add(x)
    for x in re.findall(r"\bs (\d{1,3}[A-Z]?)\b", st["doc"]):
        if "s" + x in byid:
            ids.add("s" + x)
    return ids

for st in stmts:
    st["popia"] = "/Popia" in st["file"]
    st["about"] = [] if st["popia"] else sorted(about(st))
by_prov = {}
for st in stmts:
    for i in st["about"]:
        by_prov.setdefault(i, []).append(st)

stats = json.loads(subprocess.run([sys.executable, str(ROOT / "tools/stats.py")], capture_output=True, text=True).stdout)
# the Constitution's numbers on its pages; POPIA has its own
stats["theorems"], stats["lines"] = stats["constitution"]["theorems"], stats["constitution"]["lines"]
nrefs = sum(1 for p in provs for r in p.get("refs", []) if r["ok"])
nbad = sum(1 for p in provs for r in p.get("refs", []) if not r["ok"])
nsec = sum(p["kind"] == "section" for p in provs)
nsch = sum(p["kind"] == "schedule" for p in provs)
untouched = sum(1 for p in provs if p["kind"] == "section" and p["id"] not in touching)
try:
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True,
                            text=True).stdout.strip()
except Exception:
    commit = ""

# backlinks
inbound = {}
for p in provs:
    for r in p.get("refs", []):
        if r["ok"] and r["to"] != p["id"]:
            inbound.setdefault(r["to"], set()).add(p["id"])

threads = json.loads((D / "threads.json").read_text())
tbyid = {p["id"]: p for p in threads["provisions"]}
ERA = [(0, 0, "e0"), (1, 5, "e1"), (6, 11, "e2"), (12, 16, "e3"), (17, 17, "e4"), (18, 18, "e5")]
def era(n):
    return next(c for a, b, c in ERA if a <= n <= b)
LT = {a["n"]: a for a in threads["amendments"]}

# ---------------------------------------------------------------------------------------------- layout
# the version on style.css and site.js: a hash of their contents, so every change reaches readers past any cache
import hashlib as _h
CSS_V = _h.sha1(b"".join(p.read_bytes() for p in sorted((ROOT / "site" / "static").iterdir()))).hexdigest()[:10]
NAV = [("/", "Explore"), ("/constitution/", "Read"), ("/amendments/", "Amendments"), ("/checks/", "Checks"),
       ("/findings/", "Findings"), ("/verify/", "Verify"), ("/popia/", "POPIA")]

def page(title, body, desc="", path="/", cls=""):
    canon = SITE + path
    nav = "".join(f'<a href="{u}"{" aria-current=page" if u == path or (u != "/" and path.startswith(u)) else ""}>{t}</a>'
                  for u, t in NAV)
    return f"""<!doctype html>
<html lang="en-ZA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc or 'The Constitution of the Republic of South Africa, 1996, formalised in Lean 4 and checked by computer.')}">
<link rel="canonical" href="{canon}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc or 'Every word of the 1996 Constitution, and who wrote it, checked in Lean.')}">
<meta property="og:url" content="{canon}">
<script>try{{var t=localStorage.getItem("theme");if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,500;0,8..60,600;1,8..60,400&family=Inter:wght@400;500&family=JetBrains+Mono:wght@400&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/style.css?v={CSS_V}">
<script defer src="/site.js?v={CSS_V}"></script>
</head>
<body class="{cls}">
<header class="top">
  <a class="brand" href="/">RSA Lean <span>(Grondwet · Umthethosisekelo)</span></a>
  <nav>{nav}</nav>
  <form class="search" action="/search/" role="search"><input name="q" type="search" placeholder="Search" aria-label="Search the Constitution" autocomplete="off"></form>
  <button class="theme" type="button" aria-label="Switch between light and dark"><svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.5" fill="none" stroke="currentColor"/><path d="M8 1.5a6.5 6.5 0 0 1 0 13z" fill="currentColor"/></svg></button>
</header>
<main>
{body}
</main>
<footer>
  A formal model of the text, not legal advice. ·
  <a href="{GH}">Source</a> · <a href="https://github.com/Zaangazowanie/law-lean-core">law-lean-core</a> ·
  sister project <a href="https://bwlean.michaelponcana.com">BW Lean</a> · <a href="https://www.michaelponcana.com">Michael Poncana</a>{(' · build ' + e(commit)) if commit else ''}
</footer>
</body>
</html>
"""

def write(path, content):
    if path == "/404.html":
        (OUT / "404.html").write_text(content)
        return
    f = OUT / path.lstrip("/")
    if path.endswith("/"):
        f = f / "index.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(content)

SEC_RE = re.compile(r"\b([Ss]ections?|[Ss]chedules?|Chapters?)\s+(\d{1,3}[A-Z]?)((?:\(\w{1,4}\))*)")
def linkify(text, pid=""):
    t = e(text)
    def rep(m):
        kind, num = m.group(1).lower(), m.group(2)
        tid = ("s" if kind.startswith("section") else "sch" if kind.startswith("schedule") else "ch") + num
        i = text.find(m.group(0))
        tail = text[i + len(m.group(0)):][:140] if i >= 0 else ""
        if re.match(r"^[^.;]{0,80}?\bof the previous Constitution|^[^.;]{0,30}?\bof (the|that|this) [A-Z]?\w* ?Act", tail):
            return m.group(0)
        if tid in byid or (tid.startswith("ch") and tid[2:].isdigit() and 1 <= int(tid[2:]) <= 14):
            return f'<a href="{url(tid)}">{m.group(0)}</a>'
        return m.group(0)
    return SEC_RE.sub(rep, t)

def depth_of(x):
    labs = re.findall(r"\(([^)]+)\)", x.get("label", ""))
    if not labs:
        return 0
    if re.match(r"^\d", labs[0]):
        return 0          # "(3)(a)" starts a subsection
    path = x.get("path", "")
    return max(0, path.count(".")) if path else 0

def para_author(pid, path):
    tp = tbyid.get(pid)
    if not tp:
        return None
    for q in tp["paras"]:
        if q["path"] == path and path:
            runs = [r for r in q["runs"] if r["by"]]
            if runs and len(q["runs"]) == 1:
                return runs[0]
    return None

def render_text(p, text_override=None):
    out = []
    paras = p["paras"]
    if text_override is not None:
        paras = []
        for line in text_override.split("\n"):
            m = re.match(r"^((?:\([^)]+\))+)\s(.*)$", line)
            paras.append({"label": m.group(1) if m else "", "text": m.group(2) if m else line, "path": ""})
        # work the paths out from the labels, as the parser does
        stack, prev_letter = [], None
        for x in paras:
            for lab in re.findall(r"\(([^)]+)\)", x["label"]):
                if re.match(r"^\d", lab):
                    stack, prev_letter = [lab], None
                elif re.fullmatch(r"[ivxl]+", lab) and not (lab in "iv" and prev_letter and ord(lab[0]) == ord(prev_letter) + 1):
                    stack = [y for y in stack if re.match(r"^\d", y)] + ([prev_letter] if prev_letter else []) + [lab]
                else:
                    stack, prev_letter = [y for y in stack if re.match(r"^\d", y)] + [lab], lab
            x["path"] = ".".join(stack) if x["label"] else ""
    rows = [x for x in paras if x.get("table")]
    for x in paras:
        if x.get("table"):
            if x is rows[0]:
                out.append('<table class="ndr"><thead><tr><th>Section</th><th>Title</th><th>Extent to which the right '
                           'is protected</th></tr></thead><tbody>' + "".join(
                    "<tr>" + "".join(
                        (f'<td><a href="/s/{c.split()[-1]}/">{e(c.split()[-1])}</a></td>' if i == 0 else f"<td>{linkify(c)}</td>")
                        for i, c in enumerate(r["text"].split(" | "))) + "</tr>" for r in rows) + "</tbody></table>")
            continue
        if x["text"] == "Table of Non-Derogable Rights" and not x["label"]:
            out.append('<p class="tabletitle">Table of Non-Derogable Rights</p>')
            continue
        d = depth_of(x)
        au = para_author(p["id"], x.get("path", "")) if (text_override is None or p["id"] == "s6") else None
        cls = [f"d{min(d, 3)}"]
        title = ""
        if au:
            cls.append(era(au["by"]))
            cls.append("by" if au["exact"] else "part")
            title = f' title="{"Written" if au["exact"] else "Amended"} by the {e(LT[au["by"]]["title"])}"'
        anchor = f' id="p-{x["path"].replace(".", "-")}"' if x.get("path") else ""
        body = linkify(x["text"])
        if p["id"] == "s6" and x.get("path") == "1":
            body = body.replace("South African Sign Language,", '<mark class="e5" title="Inserted by the Eighteenth '
                                'Amendment, in force 26 June 2026">South African Sign Language,</mark>')
        out.append(f'<p class="{" ".join(cls)}"{anchor}{title}>' + (f'<span class="lab">{e(x["label"])}</span> ' if x["label"] else "")
                   + body + "</p>")
    return "\n".join(out)

def paths_from_labels(paras):
    stack, prev_letter = [], None
    for x in paras:
        for lab in re.findall(r"\(([^)]+)\)", x["label"]):
            if re.match(r"^\d", lab):
                stack, prev_letter = [lab], None
            elif re.fullmatch(r"[ivxl]+", lab) and not (lab in "iv" and prev_letter and ord(lab[0]) == ord(prev_letter) + 1):
                stack = [y for y in stack if re.match(r"^\d", y)] + ([prev_letter] if prev_letter else []) + [lab]
            else:
                stack, prev_letter = [y for y in stack if re.match(r"^\d", y)] + [lab], lab
        x["path"] = ".".join(stack) if x["label"] else ""

def render_version(ver):
    """One version of an amended provision, each Act's words marked."""
    if not ver["text"]:
        return (f'<p class="vnote">Not in the Constitution on this day: repealed by the '
                f'<a href="/amendments/#a{ver["n"]}">{e(LT[ver["n"]]["title"])}</a>, in force {e(day_str(LT[ver["n"]]["date"]))}.</p>')
    paras = [dict(x) for x in ver["paras"]]
    paths_from_labels(paras)
    out = []
    for x, runs in zip(paras, ver["runs"]):
        bys = [by for w, by in runs if by]
        cls = [f"d{min(depth_of(x), 3)}"] + ([era(max(bys, key=lambda n: (LT[n]["date"] or ""))), "by"] if bys else [])
        anchor = f' id="p-{x["path"].replace(".", "-")}"' if x.get("path") and ver is not None else ""
        out.append(f'<p class="{" ".join(cls)}"{anchor}>' + (f'<span class="lab">{e(x["label"])}</span> ' if x["label"] else "")
                   + words_html(x["text"], runs) + "</p>")
    return "\n".join(out)

def clip(t, n=260):
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + " …"

def changes_html(pid):
    v = VERS[pid]
    items = []
    for st in v["steps"]:
        a = LT[st["n"]]
        eds = "".join(
            '<li>' + (f'<del>{e(clip(ed["old"]))}</del>' if ed["old"].strip() else "")
            + (" " if ed["old"].strip() and ed["new"].strip() else "")
            + (f'<ins>{e(clip(ed["new"]))}</ins>' if ed["new"].strip() else "") + "</li>"
            for ed in st["edits"] if (ed["old"] + ed["new"]).strip())
        items.append(f'<li class="{era(st["n"])}"><i></i><a href="/amendments/#a{st["n"]}">{e(a["title"])}</a>'
                     f'<span>in force {e(day_str(a["date"]))}. {e(a["caption"])}</span><ul class="edits">{eds}</ul></li>')
    slip = ""
    if v.get("slip"):
        slip = ('<p class="note">' + " ".join(e(n) for n in v["slip"]["notes"])
                + f' The model holds the law; Lean proves the print differs (<a href="/checks/#{pid}_print_differs">the check</a>).</p>')
    return (f'<section><h3>Changes, Act by Act</h3><ul class="who changes">{"".join(items)}</ul>'
            f'<p class="note">Lean checks that these edits, applied in turn to the text as it took effect in 1997, give '
            f'today’s text exactly (<a href="/checks/#{pid}_history">the check</a>).</p>{slip}</section>') if items or slip else ""

def stmt_row(st, show_about=False):
    gh = f'{GH}/blob/main/{st["file"]}#L{st["line"]}'
    ab = ""
    if show_about and st["about"]:
        ab = " <span class='about'>" + ", ".join(f'<a href="{url(i)}">{e(label(i))}</a>' for i in st["about"][:6]) + "</span>"
    return (f'<details class="stmt" id="{st["name"]}"><summary><span class="tick">✓</span> '
            f'<span class="sdoc">{linkify(st["doc"]) if st["doc"] else "<code>" + e(st["name"]) + "</code>"}</span>{ab}</summary>'
            f'<pre><code>{e(st["stmt"])}</code></pre><a class="src" href="{gh}">{e(st["file"])} line {st["line"]}</a></details>')

def numbers_line():
    s = stats_all()
    return (f'<p class="numbers">{s["lines"]:,} lines of Lean · <a href="/checks/">{s["theorems"]} statements checked</a> · '
            f'{s["sorry"]} sorry · {nrefs} references resolved, <a href="/findings/">1 does not</a> · '
            f'<a href="/amendments/">18 amendments</a> · {nsec} sections</p>')

# ---------------------------------------------------------------------------------------------- pages
def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    for f in (ROOT / "site" / "static").iterdir():
        shutil.copy(f, OUT / f.name)
    (OUT / "data").mkdir(exist_ok=True)
    # the Explore view loads this; text is added so the pane can show the words
    th = json.loads(json.dumps(threads))
    for p in th["provisions"]:
        src = byid.get(p["id"])
        texts = {x["path"]: x["text"] for x in (src["paras"] if src else [])}
        for q in p["paras"]:
            if not q.get("gone"):
                q["t"] = texts.get(q["path"], "")
        if src and p["paras"] and not p["paras"][0].get("t"):
            p["paras"][0]["t"] = src["paras"][0]["text"] if src["paras"] else ""
        p["u"] = url(p["id"])
        p["checks"] = len(by_prov.get(p["id"], []))
        p["st"] = [s["name"] for s in by_prov.get(p["id"], [])][:12]
        if src:
            p["out"] = sorted({r["to"] for r in src.get("refs", []) if r["ok"] and r["to"] != p["id"]})
        p["in"] = sorted(inbound.get(p["id"], []))
        p["hist"] = [{"n": h["n"], "op": h["op"]} for h in touching.get(p["id"], [])]
    # amended provisions: every version, for the cloth (who wrote each word then) and the pane (the words then)
    hist = {}
    for p in th["provisions"]:
        if p["id"] not in VERS:
            continue
        vr = version_runs(p["id"])
        p["vs"] = [{"n": x["n"], "d": x["d"], "q": [[pa["label"], rn] for pa, rn in zip(x["paras"], x["runs"])] if x["text"] else []}
                   for x in vr]
        v = VERS[p["id"]]
        hist[p["id"]] = {"t": [x["text"] for x in v["versions"]],
                         "steps": [{"n": st["n"], "e": [[ed["old"], ed["new"]] for ed in st["edits"]]} for st in v["steps"]],
                         "slip": ({"notes": v["slip"]["notes"], "print": v["slip"]["print"]} if v.get("slip") else None)}
    (OUT / "data" / "history.json").write_text(json.dumps(hist, ensure_ascii=False, separators=(",", ":")))
    fl = findings_list()
    th["findings"] = [{"t": t, "x": txt, "u": link, "proofs": pr, "provs": FIND_AT[i]}
                      for i, (t, txt, link, pr) in enumerate(fl)]
    for i, f in enumerate(th["findings"]):
        for pid in f["provs"]:
            tp = next((p for p in th["provisions"] if p["id"] == pid), None)
            if tp is not None:
                tp.setdefault("f", []).append(i)
    (OUT / "data" / "threads.json").write_text(json.dumps(th, ensure_ascii=False, separators=(",", ":")))

    chapters = {}
    for p in provs:
        chapters.setdefault((p["chapter"], p["chapterTitle"]), []).append(p)

    for p in provs:
        build_provision(p)

    # contents
    toc = []
    for (c, t), ps in sorted(chapters.items(), key=lambda x: x[0][0]):
        if c == 0:
            continue
        items = "".join(
            f'<li><a href="{url(p["id"])}"><span class="num">{e(p["num"])}</span> {e(p["heading"])}</a>'
            + (' <span class="flag">amended</span>' if p["id"] in touching else "")
            + (' <span class="flag rep">repealed</span>' if p["repealed"] else "") + "</li>" for p in ps)
        if c <= 14:
            write(f"/chapter/{c}/", page(f"Chapter {c}: {t} · RSA Lean",
                  f'<div class="narrow"><p class="crumbs"><a href="/constitution/">Contents</a></p><h1>Chapter {c}<br><span class="sub">{e(t)}</span></h1>'
                  f'<ol class="toc">{items}</ol></div>', path=f"/chapter/{c}/"))
            toc.append(f'<section class="chap"><h2><a href="/chapter/{c}/">{c}. {e(t)}</a></h2><ol class="toc">{items}</ol></section>')
        else:
            toc.append(f'<section class="chap" id="schedules"><h2>Schedules</h2><ol class="toc">{items}</ol></section>')
    write("/constitution/", page("Contents · RSA Lean",
          f'<div class="narrow wide"><h1>The Constitution of the Republic of South Africa, 1996</h1>'
          f'<p class="lede"><a href="/preamble/">Preamble</a>, fourteen chapters, {nsec} sections and {nsch} schedules. '
          f'“Amended” marks the {nsec - untouched} sections an amending Act has changed.</p>'
          f'<div class="cols">{"".join(toc)}</div></div>', path="/constitution/"))

    # amendments
    rows = []
    for a in amends:
        lt = LT[a["n"]]
        srcs = "".join(f'<li>{e(day_str(c["date"]))}, {e(c.get("scope", ""))}. <a href="{e(c["source_url"])}">Source</a>'
                       f' ({"primary" if c["primary"] else "secondary"})</li>' for c in a.get("commencement", []))
        tg = sorted({c["target"] for c in a["changes"]}, key=lambda k: (k.startswith("sch"), int(re.sub(r"\D", "", k) or 0)))
        rows.append(f'<article class="amend {era(a["n"])}" id="a{a["n"]}"><div class="when"><b>{a["n"]}</b>'
                    f'<time>{e(day_str(a["date"]))}</time></div><div><h2>{e(a["title"])}</h2>'
                    f'<p class="long">{e(lt["longTitle"])}</p>'
                    f'<p class="meta">{e(a["act"])}. Assented to {e(day_str(a["assent"]))}. Changes '
                    + ", ".join(f'<a href="{url(t)}">{e(label(t))}</a>' for t in tg) + ".</p>"
                    + f'<details><summary>Where the dates come from</summary><ul>{srcs}</ul>'
                    + (f'<p class="meta">{e(a["notes"])}</p>' if a.get("notes") else "")
                    + f'<p class="meta">Text of the Act as used here: <a href="{GH}/blob/main/{a["source"]}">{e(a["source"])}</a></p></details></div></article>')
    write("/amendments/", page("The eighteen amendments · RSA Lean",
          '<div class="narrow"><h1>Eighteen amendments</h1>'
          f'<p class="lede">Each Act is in the model as a dated list of the changes it makes, taken from the Act itself. '
          f'The summary under each is the Act’s own long title. {untouched} of the {nsec} sections have never been amended.</p>'
          + "".join(rows) + "</div>", path="/amendments/"))

    # checks
    groups = {}
    for st in stmts:
        if st["popia"]:
            continue
        g = "Versions" if "/History/" in st["file"] else st["file"].split("/")[-1].replace(".lean", "")
        groups.setdefault(g, []).append(st)
    order = ["Amending", "Emergency", "Limitation", "Powers", "Eighteenth", "Versions", "History", "Anchors", "Refs"]
    gtitle = {"Amending": "Section 74: amending the Constitution", "Emergency": "Section 37: states of emergency",
              "Limitation": "Section 36: limitation of rights", "Powers": "Separation of powers",
              "Eighteenth": "The Eighteenth Amendment, word for word", "History": "The amendment history",
              "Versions": "Every amendment, word for word, from 1996 to today",
              "Anchors": "The exact words each model rests on", "Refs": "Cross-references"}
    secs = []
    for g in order + [g for g in groups if g not in order]:
        if g not in groups:
            continue
        sts = groups[g]
        secs.append(f'<section id="{g.lower()}"><h2>{e(gtitle.get(g, g))} <span class="n">{len(sts)}</span></h2>'
                    + "".join(stmt_row(st, True) for st in sts) + "</section>")
    nav = " · ".join(f'<a href="#{g.lower()}">{e(gtitle.get(g, g).split(":")[0])}</a>' for g in order if g in groups)
    write("/checks/", page("Checked statements · RSA Lean",
          f'<div class="narrow"><h1>{stats["theorems"]} checked statements</h1>'
          f'<p class="lede">Each statement is proved in Lean 4, and Lean’s kernel checks it on every build. '
          f'{stats["sorry"]} are left unproved, and none use <code>native_decide</code>. Open any one to see the exact statement and its line in the source.</p>'
          f'<p class="jump">{nav}</p>' + "".join(secs) + "</div>", path="/checks/"))

    write("/findings/", page("Findings · RSA Lean", findings_html(), path="/findings/"))
    write("/verify/", page("Verify it yourself · RSA Lean", verify_html(), path="/verify/"))
    write("/search/", page("Search · RSA Lean",
          '<div class="narrow"><h1>Search</h1><form class="bigsearch" action="/search/"><input name="q" type="search" autofocus '
          'placeholder="dignity, s 36, Public Protector" aria-label="Search"></form>'
          '<p class="meta" id="search-status"></p><ol id="results" class="results"></ol></div>', path="/search/"))
    idx = [{"id": p["id"], "u": url(p["id"]), "t": label(p["id"]), "h": p["heading"], "c": p["chapterTitle"],
            "x": (e18["after"] if p["id"] == "s6" else " ".join(x["text"] for x in p["paras"]))} for p in provs]
    (OUT / "search.json").write_text(json.dumps(idx, ensure_ascii=False))
    write("/", page("RSA Lean · The Constitution of South Africa in Lean", home_html(), path="/", cls="home"))
    write("/404.html", page("Not found · RSA Lean", '<div class="narrow"><h1>No such page</h1>'
          '<p class="lede">Try the <a href="/constitution/">contents</a>, or search for a word or a section number.</p></div>', path="/404.html"))
    for f in ["provisions.json", "amendments.json", "commencement.json", "sources.json", "eighteenth.json", "longtitles.json"]:
        shutil.copy(D / f, OUT / "data" / f)
    (OUT / "data" / "statements.json").write_text(json.dumps(stmts, indent=1))
    (OUT / "data" / "stats.json").write_text(json.dumps(stats_all(), indent=1))
    sm = [SITE + u for u in ["/", "/constitution/", "/amendments/", "/checks/", "/findings/", "/verify/"]] + \
         [SITE + url(p["id"]) for p in provs]
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                     + "".join(f"<url><loc>{u}</loc></url>" for u in sm) + "</urlset>\n")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    import popia_site
    popia_site.build(page, write, e, stmts, OUT, {"theorems": stats["popia"]["theorems"], "sorry": stats["sorry"]})
    sm2 = [SITE + u for u in ["/popia/", "/popia/read/", "/popia/checks/", "/popia/findings/"]] + \
          [SITE + popia_site.url(p["id"]) for p in popia_site.P]
    (OUT / "sitemap.xml").write_text((OUT / "sitemap.xml").read_text().replace("</urlset>", "".join(f"<url><loc>{u}</loc></url>" for u in sm2) + "</urlset>"))
    print(f"built {sum(1 for _ in OUT.rglob('*.html'))} pages into {OUT}")

def build_provision(p):
    pid = p["id"]
    hist = touching.get(pid, [])
    name = {"preamble": "Preamble", "section": f"Section {p['num']}", "schedule": f"Schedule {p['num']}"}[p["kind"]]
    crumbs = (f'<a href="/chapter/{p["chapter"]}/">Chapter {p["chapter"]}, {e(p["chapterTitle"])}</a>'
              if p["kind"] == "section" else '<a href="/constitution/#schedules">Schedules</a>' if p["kind"] == "schedule"
              else '<a href="/constitution/">Contents</a>')
    if p.get("part"):
        crumbs += f' · {e(p["part"])}'
    cur_text = e18["after"] if pid == "s6" else None
    asat = {"id": pid, "commenced": "1997-02-04",
            "history": [{"n": h["n"], "date": h["date"], "title": h["title"], "op": h["op"]} for h in hist]}
    if pid == "s6":
        asat["exactBefore"] = {"date": "2026-06-26", "n": 18}
    if p["repealed"]:
        status = "Repealed. " + " ".join(n["text"].strip("[]") for n in p["notes"])
    elif not hist:
        status = "Never amended. These are its words on every day since 4 February 1997."
    else:
        status = (f"Amended by {len(hist)} Act{'s' if len(hist) > 1 else ''}. In this form since "
                  f"{day_str(max(h['date'] for h in hist if h['date']))}.")
    prev_text = ""
    versions_html, changes = "", ""
    if pid in VERS:
        vr = version_runs(pid)
        asat["versions"] = [{"d": x["d"], "n": x["n"]} for x in vr]
        asat.pop("exactBefore", None)
        # a repealed provision opens on its last words in force
        shown = len(vr) - 1 if vr[-1]["text"] or len(vr) == 1 else len(vr) - 2
        asat["shown"] = shown
        versions_html = "".join(
            f'<div class="text version" data-from="{x["d"]}" data-n="{x["n"]}"{"" if k == shown else " hidden"}>\n'
            + render_version(x) + "\n</div>" for k, x in enumerate(vr))
        if VERS[pid].get("inserted"):
            asat["inserted"] = True
            if VERS[pid].get("note"):
                prev_text = f'<p class="vnote">{e(VERS[pid]["note"])}</p>'
        if p["repealed"]:
            last_in = vr[shown]
            status = (f"Repealed on {day_str(vr[-1]['d'])}. Shown as it stood from {day_str(last_in['d'])}; "
                      "pick a date to see it at any time it was in force. Each Act’s words are marked in its colour.")
        changes = changes_html(pid)
        nsteps = len(VERS[pid]["steps"])
        if nsteps and not p["repealed"]:
            last = VERS[pid]["steps"][-1]["n"]
            status = (f"Amended by {nsteps} Act{'s' if nsteps > 1 else ''}. In this form since "
                      f"{day_str(LT[last]['date'])}. Each Act’s words are marked in its colour.")
    elif pid == "s6":
        prev_text = (f'<div class="version" data-version="before" hidden><p class="vnote">Section 6 as it stood from '
                     f'4 February 1997 to 25 June 2026, as printed in the DoJ 2026 edition. Lean replays the Eighteenth '
                     f'Amendment on these words and gets today’s text (<a href="/checks/#eighteenth_replays">the check</a>).</p>'
                     + render_text(p, e18["before"]) + "</div>")
    # who wrote it
    who = []
    tp = tbyid.get(pid, {"paras": []})
    seen = {}
    for q in tp["paras"]:
        for r in q["runs"]:
            if r["by"]:
                k = (r["by"], r["exact"])
                seen.setdefault(k, []).append(q["path"] or "whole")
    for t in tp.get("touched", []):
        seen.setdefault((t["n"], False), []).append("somewhere in it")
    for (n, exact), paths in sorted(seen.items()):
        where = ", ".join(f"({x.replace('.', ')(')})" if x not in ("whole", "somewhere in it") else x for x in paths[:6])
        who.append(f'<li class="{era(n)}"><i></i><a href="/amendments/#a{n}">{e(LT[n]["title"])}</a> '
                   f'<span>{"wrote" if exact else "amended"} {e(where)}. {e(LT[n]["caption"])}</span></li>')
    for h in hist:
        if not any(k[0] == h["n"] for k in seen):
            who.append(f'<li class="{era(h["n"])}"><i></i><a href="/amendments/#a{h["n"]}">{e(h["title"])}</a> '
                       f'<span>changed it ({e(h["op"].lower())}). {e(LT[h["n"]]["caption"])}</span></li>')
    whohtml = ('<section><h3>Who wrote it</h3><ul class="who">'
               + (f'<li class="e0"><i></i>The Constitutional Assembly, 1996 <span>wrote the rest.</span></li>' if who else
                  '<li class="e0"><i></i>The Constitutional Assembly, 1996 <span>wrote every word.</span></li>')
               + "".join(who) + "</ul></section>")
    refs_out = p.get("refs", [])
    ro = ""
    if refs_out:
        items = []
        for r in refs_out:
            items.append(f'<li{"" if r["ok"] else " class=bad"}><a href="{url(r["to"])}{("#p-" + r["path"].replace(".", "-")) if r["path"] else ""}">{e(label(r["to"], r["path"]))}</a>'
                         + ("" if r["ok"] else f' does not resolve: {e(r["why"])}') + "</li>")
        ro = f'<section><h3>Refers to</h3><ul class="inline">{"".join(items)}</ul></section>'
    ri = ""
    if inbound.get(pid):
        ri = ('<section><h3>Referred to by</h3><ul class="inline">'
              + "".join(f'<li><a href="{url(x)}">{e(label(x))}</a></li>'
                        for x in sorted(inbound[pid], key=lambda k: (k.startswith("sch") or not k.startswith("s"), int(re.sub(r"\D", "", k) or 0))))
              + "</ul></section>")
    notes = ""
    if p["notes"] and not p["repealed"]:
        notes = '<section><h3>Notes in the official print</h3>' + "".join(f'<p class="note">{e(n["text"])}</p>' for n in p["notes"]) + "</section>"
    sts = by_prov.get(pid, [])
    lean = ""
    dn = pid.replace("-", "_")
    if dn in defs:
        f, ln = defs[dn]
        paths = sorted({x["path"] for x in p["paras"] if x["path"]})
        nref = len([r for r in refs_out if r["ok"]])
        snippet = (f"def {dn} : Provision where\n  key      := key!\"{pid}\"\n  kind     := .{p['kind']}\n"
                   f"  chapter  := {p['chapter']}\n  paths    := [ {len(paths)} subsections ]\n"
                   f"  refs     := [ {nref} references ]\n  repealed := {'true' if p['repealed'] else 'false'}\n"
                   f"  text     := law!\"…\"")
        lean = (f'<section><h3>In Lean</h3><pre><code>{e(snippet)}</code></pre>'
                f'<a class="src" href="{GH}/blob/main/{f}#L{ln}">{f} line {ln}</a></section>')
    stb = ""
    if sts:
        stb = f'<section><h3>Checked <span class="n">{len(sts)}</span></h3>' + "".join(stmt_row(s) for s in sts) + "</section>"
    nav_ids = [x["id"] for x in provs]
    k = nav_ids.index(pid)
    prev_l = f'<a href="{url(nav_ids[k-1])}">← {e(label(nav_ids[k-1]))}</a>' if k > 0 else "<span></span>"
    next_l = f'<a href="{url(nav_ids[k+1])}">{e(label(nav_ids[k+1]))} →</a>' if k + 1 < len(nav_ids) else "<span></span>"
    body = f"""
<div class="twopane">
  <article class="prov" data-asat='{e(json.dumps(asat))}'>
    <p class="crumbs">{crumbs}</p>
    <h1><span class="num">{name}</span>{e(p['heading'])}</h1>
    <p class="status">{e(status)}</p>
    {versions_html or f'<div class="text version" data-version="current">{render_text(p, cur_text)}</div>'}
    {prev_text}
    <nav class="pn">{prev_l}{next_l}</nav>
  </article>
  <aside class="pane">
    <div class="asat" hidden><label>As at <input type="date" min="1997-02-04" max="2030-12-31"></label><output></output></div>
    {changes or whohtml}{stb}{lean}{ro}{ri}{notes}
  </aside>
</div>
"""
    desc = f"{name}, {p['heading']}. The Constitution of South Africa, formalised in Lean."
    write(url(pid), page(f"{name}. {p['heading']} · RSA Lean", body, desc, url(pid)))

def stats_all():
    return {**stats, "sections": nsec, "schedules": nsch, "references": nrefs, "danglingReferences": nbad,
            "externalReferences": len(ext_refs), "amendments": len(amends), "untouchedSections": untouched,
            "wordsToday": threads["total"], "commit": commit,
            "built": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")}

def findings_list():
    return [
        ("South African Sign Language is missing from the official texts",
         "The Constitution Eighteenth Amendment Act, 2023 made South African Sign Language the twelfth official "
         "language. It took effect on 26 June 2026 (Proclamation Notice 321 of 2026, Government Gazette 54901). "
         "The Department of Justice's 2026 printed edition and its website (text dated 7 May 2026) both still list "
         "eleven languages in s 6(1), and still carry the old s 6(5)(a)(iii). Lean replays the Act on the printed "
         "section 6 and proves that the print differs from the law in force.",
         "/s/6/", ["eighteenth_replays", "s6_1_as_enacted", "print2026_is_out_of_date"]),
        ("The commencement proclamation was gazetted with blanks",
         "Proclamation Notice 321 of 2026 printed “No. R. ____ 2026” and left the place and date of signing "
         "blank. An erratum (Notice 324, GG 54933, 2 July 2026) adds that it was signed at Pretoria on 26 March "
         "2026, and the DoJ acts index gives 26 March 2026 as the commencement. The proclamation says “with "
         "immediate effect”, so the two readings are 26 March (signing) and 26 June 2026 (publication). We use "
         "26 June and record both.", "/amendments/#a18", []),
        ("A reference to a paragraph that has never existed",
         "Schedule 6, item 21 says “Section 199(3)(a) of the new Constitution may not be enforced …”. Section "
         "199(3) has no paragraph (a), either today or in the text as adopted in 1996. Lean proves that this "
         "reference does not resolve. Every other one of the " + str(nrefs) + " internal references does.",
         "/schedule/6/", ["dangling_1", "all_refs_resolve"]),
        ("The Sixteenth Amendment took effect before the Fourteenth and Fifteenth",
         "Amendments are numbered by assent. The Sixteenth (Matatiele and Gauteng boundaries) commenced on 3 April "
         "2009. The Fourteenth and Fifteenth (ending floor-crossing) commenced on 17 April 2009, two weeks later. "
         "Apart from this, every Act took effect in number order.", "/amendments/#a16",
         ["commencements_not_in_order", "sixteenth_before_fourteenth", "in_order_but_sixteenth"]),
        ("The First Amendment was retrospective",
         "It was assented to on 28 August 1997, but s 4 deems it in force from 4 February 1997, the day the "
         "Constitution itself took effect. It is the only amendment in force before its assent.", "/amendments/#a1",
         ["first_was_retrospective", "others_prospective"]),
        ("The clause that protects the Bill of Rights is itself less protected than s 1",
         "Section 74(1) protects s 1 and protects itself with a 75 per cent vote. Section 74(2), which protects "
         "Chapter 2, has no such clause: it can be amended under s 74(3) with two thirds of the Assembly, and the "
         "NCOP only if s 74(3)(b) applies.", "/s/74/", ["s74_1_protects_itself", "s74_2_ordinary"]),
        ("Only dignity and life are wholly beyond emergency powers",
         "Of the 27 rights sections, the Table in s 37 protects 7, and only two of those entirely: human dignity "
         "(s 10) and life (s 11). The other 20 may be departed from in a state of emergency, within the limits of "
         "s 37(4). The fair-trial rights in s 35(3) are protected except paragraph (d), the right to a trial "
         "without unreasonable delay.", "/s/37/", ["entirely_protected", "twenty_rights_derogable", "fair_trial_gap",
                                                   "table_sound"]),
        ("The 2026 print differs from the law in six places",
         "Rebuilding every amendment word for word from the Acts shows where the Department of Justice’s 2026 edition "
         "does not print what Parliament enacted. Section 47(3)(a) still ends “; or”, a word the Tenth Amendment took "
         "out. Section 105(1) begins “A a provincial legislature”. Section 76(1)(f) drops “the Council”, so it reads "
         "“and if passes the Bill”. Schedule 3, Part B item 4 says “the party” where the Fourteenth Amendment enacted "
         "“the party or parties”. Section 62(3)(a) ends with two full stops, and s 175(1) has a stray space before a "
         "comma. The model holds the law as enacted; Lean proves the print differs in each place. The DoJ website "
         "also prints s 1(b) as “Non-racalism”, and the Table of Non-Derogable Rights prints “subsection 1(i)” for "
         "s 28(1)(i).", "/s/47/", ["s47_print_differs", "s105_print_differs", "s76_print_differs",
                                   "sch3_print_differs", "s62_print_differs", "s175_print_differs"]),
        ("Five provisions were amended with no note to say so",
         "Section 4 of the Constitution Second Amendment Act, 1998 (Act 65 of 1998) substituted “South African Human "
         "Rights Commission” for “Human Rights Commission” wherever it occurs. That changed ss 181, 184, 185 and 193 "
         "and item 20 of Schedule 6. The 2026 print carries no note on any of them and does not mention the "
         "substitution at all, so a reader of the print would count them as never amended. "
         f"{untouched} of the {nsec} sections have never been amended, not 193 as counting the print’s notes gives.",
         "/s/184/", ["s184_by2_replays", "s193_by2_replays", "untouched_count"]),
        ("Floor-crossing came and went without a trace in ss 46 and 105",
         "The Tenth Amendment (2003) put “Subject to Schedule 6A” at the head of ss 46(1) and 105(1), so that members "
         "could cross the floor. The Fourteenth and Fifteenth Amendments (2009) took the words out again. Lean proves "
         "both sections read today exactly as they did in 1997, word for word.", "/s/46/",
         ["s46_back_to_1996", "s105_back_to_1996", "s46_history", "s105_history"]),
    ]


def _targets(*ns):
    return sorted({c["target"] for a in amends if a["n"] in ns for c in a["changes"]})

# which provisions each finding is about, in the order of findings_list()
FIND_AT = [["s6"], ["s6"], ["sch6", "s199"], _targets(14, 15, 16), _targets(1), ["s74", "s1"],
           ["s37", "s10", "s11", "s35"], ["s47", "s105", "s76", "sch3", "s62", "s175"],
           ["s181", "s184", "s185", "s193", "sch6"], ["s46", "s105"]]

def findings_html():
    names = {s["name"] for s in stmts}
    out = ['<div class="narrow"><h1>Findings</h1><p class="lede">These turned up while building the model. Where Lean '
           'proves a finding, the statements are linked. The rest are facts from the primary sources that the model had '
           'to account for. None of this is a legal opinion.</p><ol class="findings">']
    for t, txt, link, proofs in findings_list():
        pr = ", ".join(f'<a href="/checks/#{n}"><code>{e(n)}</code></a>' for n in proofs if n in names)
        out.append(f'<li><h2>{e(t)}</h2><p>{e(txt)}</p><p class="meta"><a href="{link}">See it in the text</a>'
                   + (f". Proved by {pr}." if pr else ".") + "</p></li>")
    out.append("</ol></div>")
    return "\n".join(out)

def verify_html():
    return f"""<div class="narrow"><h1>Verify it yourself</h1>
<p class="lede">Every number on this site comes from a build that anyone can repeat. Lean’s kernel checks each
statement, and if one were false the build would fail.</p>
<p><a href="{GH}/actions/workflows/build.yml"><img alt="build status" src="{GH}/actions/workflows/build.yml/badge.svg"></a></p>
<h2>Build it</h2>
<pre><code>curl https://elan.lean-lang.org/elan-init.sh -sSf | sh   # installs Lean
git clone {GH}
cd rsa-lean
lake build                                               # about a minute, no Mathlib</code></pre>
<p>The toolchain is pinned to <code>leanprover/lean4:v4.36.0</code>, and the shared kernel
<a href="https://github.com/Zaangazowanie/law-lean-core">law-lean-core</a> by commit in <code>lake-manifest.json</code>.</p>
<h2>Check the text is the official text</h2>
<p>Download the sources below (the URLs and retrieval dates are in <a href="/data/sources.json">sources.json</a>). Then:</p>
<ol>
<li>Run <code>pdftotext -layout</code> on each source.</li>
<li>Run <code>tools/parse_edition.py</code>, <code>tools/refs.py</code>, <code>tools/amendments.py</code> and <code>tools/gen_lean.py</code>.</li>
<li>Run <code>git diff</code>. It should be empty. CI does this on every commit.</li>
</ol>
<h2>What “checked” means here</h2>
<p><b>References.</b> Each one names a provision, and a subsection of it, that exists and is in force. The words it
quotes sit at the recorded place in the text.</p>
<p><b>Amendments.</b> The Acts are numbered in order, every change names a real provision and every date is valid.
The Eighteenth is replayed word for word.</p>
<p><b>Models</b> of s 74, s 36, s 37 and the separation of powers. Each is pinned to the exact words it encodes by an
<a href="/checks/#anchors">anchor</a>. If the words changed, the build would fail.</p>
<p><b>Every word, on every day.</b> Each amended provision is rebuilt from its words as it took effect in 1997 (the
Government’s own web copy, archived in 1999), one Act at a time, in the order the Acts took effect. Where one
subsection was changed by two Acts, the words in between are taken from the Acts themselves
(<a href="{GH}/blob/main/data/act_steps.json">act_steps.json</a>, each step with its source). Lean checks that each
Act’s edits turn one version into the next, and that the last is today’s text. That is how the Explore view and every
section page know who wrote each word, and what the text said on any day since 4 February 1997. Every provision no Act
touched is checked against the 1996 text word for word; the only differences are layout and a handful of spellings.
Schedules 6A and 6B (floor-crossing, 2002 to 2009) and Schedule 1A are rebuilt from the Acts that inserted them, from insertion to repeal.</p>
<h2>What Lean cannot do</h2>
<p>Lean checks structure and consistency. It cannot say whether a limitation of a right is reasonable and justifiable,
or what a court would decide. That weighing is an input to the s 36 model, not something it computes.</p>
<h2>Sources</h2>
<ul class="sources">{''.join(f'<li><a href="{e(s["url"])}">{e(s["what"])}</a>, retrieved {e(s["retrieved"])}</li>' for s in sources)}</ul>
<h2>Data</h2>
<p><a href="/data/provisions.json">provisions.json</a> · <a href="/data/threads.json">threads.json</a> ·
<a href="/data/amendments.json">amendments.json</a> · <a href="/data/commencement.json">commencement.json</a> ·
<a href="/data/statements.json">statements.json</a> · <a href="/data/stats.json">stats.json</a></p></div>
"""

# one plain sentence per finding, for the home page (same order as findings_list())
FIND_SHORT = [
    "South African Sign Language became the twelfth official language on 26 June 2026, but the official print and website still list eleven.",
    "The proclamation that brought the Eighteenth Amendment into force was published with its date left blank.",
    "Schedule 6 refers to section 199(3)(a). That paragraph does not exist and never has.",
    "The Sixteenth Amendment took effect two weeks before the Fourteenth and Fifteenth.",
    "The First Amendment was made to apply backwards, from the day the Constitution started.",
    "The rule protecting the Bill of Rights from change is easier to change than the rule protecting section 1.",
    "In a state of emergency, only the rights to dignity and to life can never be limited at all.",
    "The official 2026 print gets the wording wrong in six places, such as “A a provincial legislature” in section 105.",
    "Five provisions were changed by a 1998 renaming that the print never mentions, so 189 sections, not 193, are unamended.",
    "Floor-crossing was written into sections 46 and 105 in 2003 and taken out in 2009; both now read exactly as in 1996.",
]

def grid_html():
    """Every section and schedule as a tile, in chapters: coloured by what s 74 requires to change it, or by the
    amendment that last changed it."""
    fl = findings_list()
    nfind = {}
    for i, ids in enumerate(FIND_AT):
        for pid in ids:
            nfind[pid] = nfind.get(pid, 0) + 1
    def tier(p):
        if p["id"] in ("s1", "s74"):
            return "t1"
        if p["kind"] == "section" and p["chapter"] == 2:
            return "t2"
        return "t3"
    def provincial(p):
        # s 74(3)(b): affects the NCOP, alters provincial boundaries, powers, functions or institutions, or deals
        # specifically with a provincial matter. Marked only where that is plain from the words.
        return (p.get("part") == "National Council of Provinces" or (p["kind"] == "section" and p["chapter"] == 6)
                or p["id"] in ("sch1A", "sch4", "sch5"))
    TIER = {"t1": "75 per cent of the Assembly and six provinces", "t2": "two thirds of the Assembly and six provinces",
            "t3": "two thirds of the Assembly"}
    rows, counts = [], {"t1": 0, "t2": 0, "t3": 0, "prov": 0}
    chapters = {}
    for p in provs:
        if p["kind"] == "preamble":
            continue
        chapters.setdefault((p["chapter"], p["chapterTitle"] if p["kind"] == "section" else "Schedules"), []).append(p)
    for (c, t), ps in sorted(chapters.items(), key=lambda x: x[0][0]):
        cells = []
        for p in ps:
            tr = tier(p)
            prov = tr == "t3" and provincial(p)
            counts[tr] += 1
            counts["prov"] += prov
            v = VERS.get(p["id"])
            last = v["steps"][-1]["n"] if v and v["steps"] else 0
            if p["id"] in ("sch6A", "sch6B"):
                last = v["steps"][-1]["n"]
            lab = p["num"] if p["kind"] == "section" else "Sch " + p["num"]
            req = TIER[tr] + (" (s 74(1) only; the rest of s 74 needs two thirds)" if p["id"] == "s74" else "") + \
                  ("; six provinces as well, as it deals with the provinces or the NCOP (s 74(3)(b))" if prov else "")
            when = (f"last changed by the {ORD[last]} Amendment, {LT[last]['date'][:4]}" if last else "never amended since 1997")
            if p["repealed"]:
                when = f"repealed by the {ORD[last]} Amendment, {LT[last]['date'][:4]}"
            data = (f'data-h="{e(p["heading"])}" data-req="{e(req)}" data-when="{e(when)}" '
                    f'data-f="{nfind.get(p["id"], 0)}" data-l="{e(label(p["id"]))}"')
            cls = f"tile {tr}{' prov' if prov else ''} {era(last) if last else 'e-none'}{' rep' if p['repealed'] else ''}{' part' if p['id'] == 's74' else ''}"
            cells.append(f'<a class="{cls}" href="{url(p["id"])}" {data}>{e(lab)}</a>')
        head = (f'<span>Chapter {c}</span>{e(t)}' if c and c <= 14 else '<span>Schedules</span>')
        rows.append(f'<div class="grow2"><p>{head}</p><div class="cells2">{"".join(cells)}</div></div>')
    eras = "".join(f'<li class="{c}"><i></i>{e(x["label"])}</li>' for x, (_, _, c) in zip(threads["eras"], ERA) if c != "e0")
    return f"""
<section class="narrow wide atlas" id="atlas">
  <h2>Every section, at a glance</h2>
  <div class="tabs" role="tablist"><button type="button" class="on" data-view="hard">How hard to change</button><button type="button" data-view="last">Last changed by Parliament</button></div>
  <ul class="legend v-hard"><li class="t1"><i></i><b>{counts['t1']}</b> need 75 per cent and six provinces</li>
    <li class="t2"><i></i><b>{counts['t2']}</b> need two thirds and six provinces (Bill of Rights)</li>
    <li class="t3"><i></i><b>{counts['t3']}</b> need two thirds of the Assembly</li>
    <li class="pv"><i></i><b>{counts['prov']}</b> of those plainly need six provinces too (s 74(3)(b)): <a href="/s/74/">see why</a></li></ul>
  <ul class="legend v-last" hidden><li class="e-none"><i></i>never amended since 1997</li>{eras}<li class="rp"><i></i>repealed</li></ul>
  <div class="atlas-grid v-hard-on">{"".join(rows)}</div>
  <div class="tcard" hidden></div>
</section>"""

def home_html():
    s = stats_all()
    fl = findings_list()
    finds = "".join(f'<li><span class="fn">{i + 1}</span><div><a href="{e(link)}">{e(t)}</a><p>{e(FIND_SHORT[i])}</p></div></li>'
                    for i, (t, _, link, _) in enumerate(fl))
    starts = [("/s/74/", "Section 74", "What it takes to change the Constitution."),
              ("/s/37/", "Section 37", "Which rights survive a state of emergency."),
              ("/s/36/", "Section 36", "When a right may be limited."),
              ("/s/6/", "Section 6", "The official languages, now twelve."),
              ("/s/47/", "Section 47", "Membership of Parliament: floor-crossing came and went.")]
    legend = "".join(f'<li class="{c}"><i></i>{e(x["label"])}</li>' for x, (_, _, c) in zip(threads["eras"], ERA) if c != "e0")
    return f"""
<section class="intro narrow wide">
  <h1>The South African Constitution, in Lean</h1>
  <p class="lede">Every word of the Constitution, and of each of the eighteen amendments since 1996, written as code that a
  computer checks. Lean, a proof checker, confirms that every cross-reference points somewhere real, that every amendment
  leads exactly to today’s text, and that the rules modelled here say what the Constitution says.</p>
  <p class="facts">{nsec} sections and {nsch} schedules · {s['theorems']} statements checked · {s['sorry']} left unproved ·
  18 amendments, each one word for word</p>
</section>

<section class="narrow wide">
  <h2>What checking it turned up</h2>
  <ol class="finds">{finds}</ol>
  <p class="meta"><a href="/findings/">The findings in full, with the Lean proofs</a></p>
</section>

{grid_html()}

<section class="explore">
  <h2>How the text changed, amendment by amendment</h2>
  <p class="how">Each line below is one paragraph of the Constitution, in order, chapter by chapter. Grey words date from
  1996. Press play, or pick an amendment on the timeline, and the words it wrote light up; the panel says what it did.
  Hover over a line to read it, and click to open the whole section. The numbered circles mark the findings above.</p>
  <div class="stage">
    <div class="cloth-wrap">
      <canvas id="cloth" aria-label="Every paragraph of the Constitution as a line; the selected amendment's words are bright"></canvas>
      <div id="tip" class="tip" hidden></div>
      <div class="timeline">
        <canvas id="ticks" aria-hidden="true"></canvas>
        <input id="when" type="range" aria-label="Date">
      </div>
      <div class="playbar">
        <button id="play" type="button" aria-label="Play">▶</button>
        <div><p class="date" id="date">11 December 2026</p><p class="count" id="count"></p></div>
        <p class="caption" id="caption"></p>
      </div>
      <ul class="legend"><li class="base"><i></i>1996 text</li><li class="hi"><i></i>words of the amendment shown</li>{legend}</ul>
      <ol class="flist" id="flist" hidden>{"".join(f'<li data-f="{i}"></li>' for i in range(len(fl)))}</ol>
    </div>
    <aside class="pane" id="pane"><div id="pane-body"><p class="hint">Loading…</p></div></aside>
  </div>
</section>

<section class="narrow wide twocol">
  <div>
    <h2>Good places to start</h2>
    <ul class="starts">{"".join(f'<li><a href="{u}">{e(k)}</a> {e(t)}</li>' for u, k, t in starts)}</ul>
    <p class="meta"><a href="/constitution/">The whole Constitution</a> · <a href="/amendments/">The eighteen amendments</a> ·
    <a href="/checks/">Every checked statement</a></p>
  </div>
  <div>
    <h2>What “checked” means</h2>
    <p>Each section is a Lean definition holding its exact words and the references it makes. Each amending Act is a list of
    edits; Lean replays them from the 1996 text and gets today’s text exactly. Statements such as “only dignity and life are
    beyond derogation” are theorems, and Lean’s kernel checks every proof on every build. Lean checks structure and
    consistency, not what is just or how a court will read the words.</p>
    <p class="meta">After Kuber’s <a href="https://leanvidhan.kuber.studio">Leanvidhan</a> for India. The shared library,
    <a href="https://github.com/Zaangazowanie/law-lean-core">law-lean-core</a>, also powers
    <a href="https://bwlean.michaelponcana.com">BW Lean</a> for Botswana. <a href="/verify/">Verify it yourself</a>.</p>
  </div>
</section>
"""

if __name__ == "__main__":
    build()
