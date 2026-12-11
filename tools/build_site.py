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
    st["about"] = sorted(about(st))
by_prov = {}
for st in stmts:
    for i in st["about"]:
        by_prov.setdefault(i, []).append(st)

stats = json.loads(subprocess.run([sys.executable, str(ROOT / "tools/stats.py")], capture_output=True, text=True).stdout)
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

# ---------------------------------------------------------------------------------------------- layout
CSS_V = "6"
def page(title, body, desc="", path="/", wide=False):
    canon = SITE + path
    return f"""<!doctype html>
<html lang="en-ZA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc or 'The Constitution of the Republic of South Africa, 1996, formalised in Lean 4 and checked by computer.')}">
<link rel="canonical" href="{canon}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc or 'The Constitution of South Africa as code a computer can check.')}">
<meta property="og:url" content="{canon}">
<meta name="theme-color" content="#f3eee3" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#111317" media="(prefers-color-scheme: dark)">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@500;600&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/style.css?v={CSS_V}">
<script defer src="/site.js?v={CSS_V}"></script>
</head>
<body>
<div class="flag" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i></div>
<header class="top">
  <a class="brand" href="/"><span class="mark">RSA</span><span class="lean">Lean</span></a>
  <nav>
    <a href="/constitution/">Constitution</a>
    <a href="/amendments/">Amendments</a>
    <a href="/checks/">Checks</a>
    <a href="/findings/">Findings</a>
    <a href="/verify/">Verify</a>
  </nav>
  <form class="search" action="/search/" role="search">
    <input name="q" type="search" placeholder="Search the Constitution" aria-label="Search the Constitution" autocomplete="off">
  </form>
</header>
<main class="{'wide' if wide else ''}">
{body}
</main>
<footer>
  <p><strong>A formal model of the text, not legal advice.</strong> For the law, read the official text and consult a lawyer.</p>
  <p>Code MIT · Text: official public text of the Republic of South Africa ·
     <a href="{GH}">GitHub</a> · <a href="https://github.com/Zaangazowanie/law-lean-core">law-lean-core</a> ·
     sister project: <a href="https://bwlean.michaelponcana.com">Botswana</a> ·
     a <a href="https://www.michaelponcana.com">Michael Poncana</a> project{(' · build ' + e(commit)) if commit else ''}</p>
</footer>
</body>
</html>
"""

def write(path, content):
    f = OUT / path.lstrip("/")
    if path.endswith("/") or path == "/404.html":
        if path == "/404.html":
            f = OUT / "404.html"; f.write_text(content); return
        f = f / "index.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(content)

SEC_RE = re.compile(r"\b([Ss]ections?|[Ss]chedules?|Chapters?)\s+(\d{1,3}[A-Z]?)((?:\(\w{1,4}\))*)")
def linkify(text, pid):
    t = e(text)
    def rep(m):
        kind, num, sub = m.group(1).lower(), m.group(2), m.group(3)
        tid = ("s" if kind.startswith("section") else "sch" if kind.startswith("schedule") else "ch") + num
        tail = text[text.find(m.group(0)) + len(m.group(0)):][:140] if m.group(0) in text else ""
        if re.match(r"^[^.;]{0,80}?\bof the previous Constitution|^[^.;]{0,30}?\bof (the|that|this) [A-Z]?\w* ?Act", tail):
            return m.group(0)
        if tid in byid or (tid.startswith("ch") and tid[2:].isdigit() and 1 <= int(tid[2:]) <= 14):
            return f'<a href="{url(tid)}">{m.group(0)}</a>'
        return m.group(0)
    return SEC_RE.sub(rep, t)

def render_text(p, text_override=None):
    out = []
    paras = p["paras"]
    if text_override is not None:
        paras = []
        for line in text_override.split("\n"):
            m = re.match(r"^((?:\([^)]+\))+)\s(.*)$", line)
            paras.append({"label": m.group(1) if m else "", "text": m.group(2) if m else line, "path": ""})
    rows = [x for x in paras if x.get("table")]
    for x in paras:
        if x.get("table"):
            if x is rows[0]:
                out.append('<table class="ndr"><thead><tr><th>Section</th><th>Title</th><th>Extent to which the right '
                           'is protected</th></tr></thead><tbody>' + "".join(
                    "<tr>" + "".join(f"<td>{linkify(c, p['id']) if i != 0 else '<a href="/s/' + c.split()[-1] + '/">' + e(c.split()[-1]) + '</a>'}</td>"
                                     for i, c in enumerate(r["text"].split(" | "))) + "</tr>" for r in rows) + "</tbody></table>")
            continue
        if x["text"] == "Table of Non-Derogable Rights" and not x["label"]:
            out.append('<p class="tabletitle">Table of Non-Derogable Rights</p>')
            continue
        lab = x["label"]
        depth = 0
        if lab:
            last = re.findall(r"\(([^)]+)\)", lab)[-1]
            depth = 0 if re.match(r"^\d", last) else 2 if re.match(r"^[ivxl]+$", last) and last not in "a" else 1
            if p["kind"] == "section" and re.match(r"^[ivxl]+$", last):
                # (i) after (h) is a letter
                depth = 2 if not x.get("path", "").endswith("." + last) or x.get("path", "").count(".") >= 2 else 1
        cls = f"d{depth}"
        anchor = f' id="p-{x["path"].replace(".", "-")}"' if x.get("path") else ""
        out.append(f'<p class="{cls}"{anchor}>' + (f'<span class="lab">{e(lab)}</span> ' if lab else "")
                   + linkify(x["text"], p["id"]) + "</p>")
    return "\n".join(out)

def stmt_card(st, show_about=False):
    gh = f'{GH}/blob/main/{st["file"]}#L{st["line"]}'
    ab = ""
    if show_about and st["about"]:
        ab = '<span class="about">' + " ".join(f'<a href="{url(i)}">{e(label(i))}</a>' for i in st["about"][:8]) + "</span>"
    return (f'<article class="stmt"><header><code class="name">{e(st["name"])}</code>'
            f'<span class="ok" title="Checked by the Lean kernel">✓ checked</span>{ab}</header>'
            + (f'<p>{linkify(st["doc"], "")}</p>' if st["doc"] else "")
            + f'<details><summary>Lean statement</summary><pre><code>{e(st["stmt"])}</code></pre>'
              f'<a class="src" href="{gh}">{e(st["file"])}:{st["line"]} ↗</a></details></article>')

# ---------------------------------------------------------------------------------------------- pages
def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    static = ROOT / "site" / "static"
    for f in static.iterdir():
        shutil.copy(f, OUT / f.name)

    chapters = {}
    for p in provs:
        chapters.setdefault((p["chapter"], p["chapterTitle"]), []).append(p)

    # ---- provision pages
    for p in provs:
        pid = p["id"]
        hist = touching.get(pid, [])
        name = {"preamble": "Preamble", "section": f"Section {p['num']}", "schedule": f"Schedule {p['num']}"}[p["kind"]]
        ctx = (f'<a href="/chapter/{p["chapter"]}/">Chapter {p["chapter"]} · {e(p["chapterTitle"])}</a>'
               if p["kind"] == "section" else '<a href="/constitution/#schedules">Schedules</a>'
               if p["kind"] == "schedule" else "")
        part = f' · {e(p["part"])}' if p.get("part") else ""
        cur_text = e18["after"] if pid == "s6" else None
        asat = {"id": pid, "commenced": "1997-02-04",
                "history": [{"n": h["n"], "date": h["date"], "title": h["title"], "op": h["op"]} for h in hist]}
        if pid == "s6":
            asat["exactBefore"] = {"date": "2026-06-26", "n": 18}
        status = ("Never amended: these are its words on every day since 4 February 1997."
                  if not hist else
                  f"Amended by {len(hist)} Act{'s' if len(hist) > 1 else ''}. Text below is in force from "
                  f"{day_str(max(h['date'] for h in hist if h['date']))}.")
        if p["repealed"]:
            status = "Repealed."
        prev_text = ""
        if pid == "s6":
            prev_text = (f'<div class="version" data-version="before" hidden><p class="vnote">Section 6 as it stood '
                         f'from 4 February 1997 to 25 June 2026, as printed in the DoJ 2026 edition '
                         f'(<a href="/checks/#eighteenth_replays">replayed exactly</a>).</p>'
                         + render_text(p, e18["before"]) + "</div>")
        refs_out = [r for r in p.get("refs", [])]
        ro = ""
        if refs_out:
            items = []
            for r in refs_out:
                tgt = label(r["to"], r["path"])
                cls = "" if r["ok"] else ' class="bad"'
                items.append(f'<li{cls}><a href="{url(r["to"])}{("#p-" + r["path"].replace(".", "-")) if r["path"] else ""}">{e(tgt)}</a>'
                             f' <span class="muted">from {e(label(pid, r["fromPath"]))}</span>'
                             + ("" if r["ok"] else f' <strong>does not resolve: {e(r["why"])}</strong>') + "</li>")
            ro = f'<section class="side"><h3>References out <span class="count">{len(refs_out)}</span></h3><ul class="refs">{"".join(items)}</ul></section>'
        ri = ""
        if inbound.get(pid):
            ri = ('<section class="side"><h3>Referred to by <span class="count">' + str(len(inbound[pid])) + '</span></h3><ul class="refs">'
                  + "".join(f'<li><a href="{url(x)}">{e(label(x))}</a> <span class="muted">{e(byid[x]["heading"][:60])}</span></li>'
                            for x in sorted(inbound[pid], key=lambda k: (k[:1] != "s" or k.startswith("sch"), int(re.sub(r"\D", "", k) or 0))))
                  + "</ul></section>")
        hs = ""
        if hist:
            hs = ('<section class="side"><h3>Amendment history</h3><ol class="timeline">'
                  + "".join(f'<li><time>{e(day_str(h["date"]))}</time><a href="/amendments/#a{h["n"]}">{e(h["title"])}</a>'
                            f' <span class="muted">s {h["actSection"]} · {e(h["op"].lower())}</span></li>' for h in hist)
                  + "</ol></section>")
        notes = ""
        if p["notes"]:
            notes = ('<section class="side"><h3>Notes in the official print</h3>'
                     + "".join(f'<p class="note">{e(n)}</p>' for n in p["notes"]) + "</section>")
        sts = by_prov.get(pid, [])
        lean = ""
        dn = pid.replace("-", "_")
        if dn in defs:
            f, ln = defs[dn]
            paths = sorted({x["path"] for x in p["paras"] if x["path"]})
            snippet = (f"def {dn} : Provision where\n  key := key!\"{pid}\"\n  kind := .{p['kind']}\n"
                       f"  chapter := {p['chapter']}\n  paths := [{', '.join(chr(34) + x + chr(34) for x in paths[:6])}"
                       f"{', …' if len(paths) > 6 else ''}]  -- {len(paths)} subsections\n"
                       f"  refs := [ … ]  -- {len([r for r in refs_out if r['ok']])} references, each checked\n"
                       f"  repealed := {'true' if p['repealed'] else 'false'}\n  text := law!\"{e((cur_text or (p['paras'][0]['text'] if p['paras'] else ''))[:90])}…\"")
            lean = (f'<section class="lean"><h3>In Lean</h3><pre><code>{snippet}</code></pre>'
                    f'<a class="src" href="{GH}/blob/main/{f}#L{ln}">{f}:{ln} ↗</a></section>')
        stb = ""
        if sts:
            stb = (f'<section class="checks"><h3>Checked statements <span class="count">{len(sts)}</span></h3>'
                   + "".join(stmt_card(s) for s in sts) + "</section>")
        body = f"""
<nav class="crumbs">{ctx}{part}</nav>
<article class="prov" data-asat='{e(json.dumps(asat))}'>
  <header class="prov-head">
    <p class="kicker">{name}</p>
    <h1>{e(p['heading'])}</h1>
    <p class="status">{e(status)}</p>
    <div class="asat" hidden>
      <label>Show as at <input type="date" min="1997-02-04" max="2030-12-31"></label>
      <output></output>
    </div>
  </header>
  <div class="text version" data-version="current">
{render_text(p, cur_text)}
  </div>
  {prev_text}
</article>
<div class="grid2">
  <div>{lean}{stb}</div>
  <aside>{hs}{ro}{ri}{notes}</aside>
</div>
"""
        desc = f"{name}, {p['heading']}: the Constitution of South Africa, formalised in Lean."
        write(url(pid), page(f"{name}. {p['heading']} · RSA Lean", body, desc, url(pid)))

    # ---- chapters + contents
    toc = []
    for (c, t), ps in sorted(chapters.items(), key=lambda x: x[0][0]):
        if c == 0:
            continue
        items = "".join(
            f'<li><a href="{url(p["id"])}"><span class="num">{e(p["num"])}</span>{e(p["heading"])}</a>'
            + (' <span class="tag">amended</span>' if p["id"] in touching else "")
            + (' <span class="tag rep">repealed</span>' if p["repealed"] else "") + "</li>" for p in ps)
        if c <= 14:
            write(f"/chapter/{c}/", page(f"Chapter {c}: {t} · RSA Lean",
                  f'<p class="kicker">Chapter {c}</p><h1>{e(t)}</h1><ol class="toc">{items}</ol>', path=f"/chapter/{c}/"))
            toc.append(f'<section class="chap"><h2><a href="/chapter/{c}/"><span class="num">Chapter {c}</span> {e(t)}</a></h2>'
                       f'<p class="muted">ss {ps[0]["num"]}–{ps[-1]["num"]} · {len(ps)} sections</p><ol class="toc">{items}</ol></section>')
        else:
            toc.append(f'<section class="chap" id="schedules"><h2><span class="num">Schedules</span></h2><ol class="toc">{items}</ol></section>')
    write("/constitution/", page("The Constitution · RSA Lean",
          f'<p class="kicker">The Constitution of the Republic of South Africa, 1996</p><h1>Contents</h1>'
          f'<p class="lede"><a href="/preamble/">Preamble</a> · 14 chapters · {nsec} sections · {nsch} schedules. '
          f'“Amended” marks the {nsec - untouched} sections an amendment Act has touched.</p>'
          + "".join(toc), path="/constitution/", wide=True))

    # ---- amendments
    rows = []
    for a in amends:
        srcs = "".join(f'<li>{e(day_str(c["date"]))}: {e(c.get("scope", ""))} '
                       f'<a href="{e(c["source_url"])}">source</a> <span class="tag {"prim" if c["primary"] else "sec"}">'
                       f'{"primary" if c["primary"] else "secondary"}</span></li>' for c in a.get("commencement", []))
        tg = sorted({c["target"] for c in a["changes"]}, key=lambda k: (k.startswith("sch"), int(re.sub(r"\D", "", k) or 0)))
        rows.append(f'<article class="amend" id="a{a["n"]}"><header><span class="n">{a["n"]}</span>'
                    f'<div><h2>{e(a["title"])}</h2><p class="muted">{e(a["act"])} · assented {e(day_str(a["assent"]))} · '
                    f'<strong>in force {e(day_str(a["date"]))}</strong></p></div></header>'
                    f'<p class="touches">Changes: ' + ", ".join(f'<a href="{url(t)}">{e(label(t))}</a>' for t in tg) + "</p>"
                    + (f'<p class="muted">{e(a["notes"])}</p>' if a.get("notes") else "")
                    + f'<details><summary>Commencement sources</summary><ul>{srcs}</ul>'
                    f'<p class="muted">Text of the Act: <a href="{GH}/blob/main/{a["source"]}">{e(a["source"])}</a></p></details></article>')
    write("/amendments/", page("The 18 amendments · RSA Lean",
          '<p class="kicker">History</p><h1>Eighteen amendment Acts</h1>'
          f'<p class="lede">Each Act is modelled as a dated list of changes, read from the Act itself. '
          f'{untouched} of the {nsec} sections have never been amended. Every date links to its source, and we say '
          f'when that source is a secondary one.</p>' + "".join(rows), path="/amendments/"))

    # ---- checks
    groups = {}
    for st in stmts:
        g = st["file"].split("/")[-1].replace(".lean", "")
        groups.setdefault(g, []).append(st)
    order = ["Amending", "Emergency", "Limitation", "Powers", "Eighteenth", "History", "Anchors", "Refs"]
    gtitle = {"Amending": "Section 74: amending the Constitution", "Emergency": "Section 37: states of emergency",
              "Limitation": "Section 36: limitation of rights", "Powers": "Separation of powers",
              "Eighteenth": "The Eighteenth Amendment, word for word", "History": "The amendment history",
              "Anchors": "Anchors: the exact words each model rests on", "Refs": "Cross-references"}
    secs = []
    for g in order + [g for g in groups if g not in order]:
        if g not in groups:
            continue
        sts = groups[g]
        secs.append(f'<section class="group" id="{g.lower()}"><h2>{e(gtitle.get(g, g))} <span class="count">{len(sts)}</span></h2>'
                    + "".join(f'<div id="{st["name"]}">{stmt_card(st, True)}</div>' for st in sts) + "</section>")
    nav = " · ".join(f'<a href="#{g.lower()}">{e(gtitle.get(g, g).split(":")[0])} ({len(groups[g])})</a>' for g in order if g in groups)
    write("/checks/", page("Checked statements · RSA Lean",
          f'<p class="kicker">The library</p><h1>{stats["theorems"]} checked statements</h1>'
          f'<p class="lede">Every statement here is proved in Lean 4 and checked by its kernel on every build. '
          f'There are {stats["sorry"]} unproved steps (<code>sorry</code>) and {stats["native_decide"]} uses of '
          f'<code>native_decide</code>. Each one links to its line in the source.</p><p class="jump">{nav}</p>'
          + "".join(secs), path="/checks/"))

    # ---- findings
    write("/findings/", page("Findings · RSA Lean", findings_html(), path="/findings/"))
    # ---- verify
    write("/verify/", page("Verify it yourself · RSA Lean", verify_html(), path="/verify/"))
    # ---- search
    write("/search/", page("Search · RSA Lean",
          '<h1>Search</h1><form class="bigsearch" action="/search/"><input name="q" type="search" autofocus '
          'placeholder="dignity, s 36, Public Protector, emergency…" aria-label="Search"></form>'
          '<p class="muted" id="search-status"></p><ol id="results" class="results"></ol>', path="/search/"))
    idx = [{"id": p["id"], "u": url(p["id"]), "t": label(p["id"]), "h": p["heading"], "c": p["chapterTitle"],
            "x": (e18["after"] if p["id"] == "s6" else " ".join(x["text"] for x in p["paras"]))} for p in provs]
    (OUT / "search.json").write_text(json.dumps(idx, ensure_ascii=False))
    # ---- home
    write("/", page("RSA Lean · The Constitution of South Africa, checked by computer", home_html(), path="/", wide=True))
    write("/404.html", page("Not found · RSA Lean", '<p class="kicker">404</p><h1>No such page</h1>'
          '<p class="lede">Try the <a href="/constitution/">contents</a> or search for a word or a section number above.</p>', path="/404.html"))
    # ---- machine-readable
    (OUT / "data").mkdir(exist_ok=True)
    for f in ["provisions.json", "amendments.json", "commencement.json", "sources.json", "eighteenth.json"]:
        shutil.copy(D / f, OUT / "data" / f)
    (OUT / "data" / "statements.json").write_text(json.dumps(stmts, indent=1))
    (OUT / "data" / "stats.json").write_text(json.dumps(stats_all(), indent=1))
    sm = [SITE + u for u in ["/", "/constitution/", "/amendments/", "/checks/", "/findings/", "/verify/"]] + \
         [SITE + url(p["id"]) for p in provs]
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                     + "".join(f"<url><loc>{u}</loc></url>" for u in sm) + "</urlset>\n")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    print(f"built {sum(1 for _ in OUT.rglob('*.html'))} pages into {OUT}")

def stats_all():
    return {**stats, "sections": nsec, "schedules": nsch, "references": nrefs, "danglingReferences": nbad,
            "externalReferences": len(ext_refs), "amendments": len(amends), "untouchedSections": untouched,
            "commit": commit, "built": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")}

FINDINGS = None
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
        ("Printing slips in the official texts",
         "The DoJ website prints s 1(b) as “Non-racalism and non-sexism” (the 2026 print has “Non-racialism”). "
         "The Table of Non-Derogable Rights prints “subsection 1(i)” for s 28(1)(i). Neither changes the law, but "
         "both show that the official texts are not checked against each other.", "/s/1/", []),
    ]

def findings_html():
    names = {s["name"] for s in stmts}
    out = ['<p class="kicker">What Lean found</p><h1>Findings</h1><p class="lede">These come from building the model. '
           'Some are proved in Lean, and those link to the statements that prove them. The others are facts from the '
           'primary sources that the model had to account for. None of them is a legal opinion.</p>']
    for i, (t, txt, link, proofs) in enumerate(findings_list(), 1):
        pr = " ".join(f'<a class="pill" href="/checks/#{n}">{e(n)}</a>' for n in proofs if n in names)
        out.append(f'<article class="finding"><span class="n">{i}</span><div><h2>{e(t)}</h2><p>{e(txt)}</p>'
                   f'<p><a href="{link}">See it →</a> {pr}</p></div></article>')
    return "\n".join(out)

def verify_html():
    return f"""<p class="kicker">Don't trust us</p><h1>Verify it yourself</h1>
<p class="lede">Every number on this site comes from a build that anyone can repeat. Lean's kernel checks each statement.
If a single one were false, the build would fail.</p>
<p><a href="{GH}/actions/workflows/build.yml"><img alt="build status" src="{GH}/actions/workflows/build.yml/badge.svg"></a></p>
<h2>Build it</h2>
<pre><code>curl https://elan.lean-lang.org/elan-init.sh -sSf | sh     # installs Lean (elan)
git clone {GH}
cd rsa-lean
lake build                                                 # about a minute; no Mathlib needed</code></pre>
<p>The toolchain is pinned to <code>leanprover/lean4:v4.36.0</code>. The shared kernel
<a href="https://github.com/Zaangazowanie/law-lean-core">law-lean-core</a> is pinned by commit in <code>lake-manifest.json</code>.</p>
<h2>Check that the text is the official text</h2>
<ol>
<li>Download the sources listed below. Every URL and its retrieval date are in <a href="/data/sources.json">sources.json</a>.</li>
<li>Run <code>pdftotext -layout</code> on them, then <code>python3 tools/parse_edition.py</code>, <code>tools/refs.py</code>,
<code>tools/amendments.py</code> and <code>tools/gen_lean.py</code>.</li>
<li>Run <code>git diff</code>. It should show nothing. CI does exactly this on every commit and fails if the generated Lean differs.</li>
</ol>
<h2>What “checked” means here</h2>
<ul>
<li><strong>References</strong>: each reference names a provision, and the subsection it cites, that exist and are in force. The quoted words are at the recorded place in the text.</li>
<li><strong>Amendments</strong>: the Acts are numbered in order, every change names a real provision, and every date is valid. The Eighteenth is replayed word for word.</li>
<li><strong>Models</strong> (s 74, s 36, s 37, separation of powers): each is pinned to the exact words it encodes by an <a href="/checks/#anchors">anchor</a>. If the text changed, the anchor would fail.</li>
</ul>
<h2>What Lean cannot do</h2>
<p>Lean checks structure and consistency. It cannot say whether a limitation of a right is reasonable and
justifiable, or what a court would decide. That weighing is an input to the s 36 model, not something it computes.
Where the official texts disagree with each other, we say so on the <a href="/findings/">findings</a> page.</p>
<h2>Sources</h2>
<ul class="sources">{''.join(f'<li><a href="{e(s["url"])}">{e(s["what"])}</a> <span class="muted">retrieved {e(s["retrieved"])}</span></li>' for s in sources)}</ul>
<h2>Machine-readable data</h2>
<p><a href="/data/provisions.json">provisions.json</a> · <a href="/data/amendments.json">amendments.json</a> ·
<a href="/data/commencement.json">commencement.json</a> · <a href="/data/statements.json">statements.json</a> ·
<a href="/data/stats.json">stats.json</a></p>
"""

def home_html():
    s = stats_all()
    nums = [(f"{s['theorems']}", "statements checked by Lean"), (f"{s['lines']:,}", "lines of Lean"),
            (f"{s['sorry']}", "unproved steps"), (f"{nsec}", "sections, all 14 chapters"),
            (f"{nrefs}", "cross-references resolved"), ("18", "amendments, each dated"),
            (f"{len(findings_list())}", "findings")]
    tiles = "".join(f'<div class="tile"><b>{v}</b><span>{e(k)}</span></div>' for v, k in nums)
    feats = [
        ("/s/74/", "Section 74", "What it takes to change the Constitution: 75 per cent for s 1, two thirds and six provinces for the Bill of Rights. Checked at every lawful size of the Assembly."),
        ("/s/37/", "Section 37", "The Table of Non-Derogable Rights, row by row, checked against the sections and subsections it names."),
        ("/s/36/", "Section 36", "The limitation clause: law of general application, then the court's weighing. Lean checks the structure, not the verdict."),
        ("/s/6/", "Section 6", "Twelve official languages since 26 June 2026. The Eighteenth Amendment, replayed word for word."),
    ]
    fc = "".join(f'<a class="feature" href="{u}"><span class="kicker">{e(k)}</span><p>{e(t)}</p></a>' for u, k, t in feats)
    top = findings_list()[:3]
    short = ["In force since 26 June 2026, yet the DoJ's 2026 print and website still list eleven languages in s 6(1).",
             "Schedule 6 item 21 cites s 199(3)(a). Section 199(3) has no paragraph (a), and never had one.",
             "The Sixteenth Amendment took effect two weeks before the Fourteenth and Fifteenth."]
    top = [findings_list()[0], findings_list()[2], findings_list()[3]]
    ff = "".join(f'<li><a href="/findings/"><strong>{e(t)}.</strong></a> {e(sh)}</li>' for (t, _, _, _), sh in zip(top, short))
    return f"""
<section class="hero">
  <p class="kicker">The Constitution of the Republic of South Africa, 1996</p>
  <h1>The Constitution,<br>as code a computer can check.</h1>
  <p class="lede">Every section of all fourteen chapters and every schedule, in the official words, written in
  <a href="https://lean-lang.org">Lean 4</a>. Cross-references resolve. The eighteen amendments are dated. The amendment
  majorities, the emergency powers and the limitation clause are modelled and proved. Lean's kernel checks it all on every build.</p>
  <p class="cta"><a class="btn" href="/constitution/">Read the Constitution</a> <a class="btn ghost" href="/findings/">What Lean found</a> <a class="btn ghost" href="/verify/">Verify it yourself</a></p>
</section>
<section class="tiles">{tiles}</section>
<section class="two">
  <div>
    <h2>What it found</h2>
    <ul class="fl">{ff}</ul>
    <p><a href="/findings/">All {len(findings_list())} findings →</a></p>
  </div>
  <div>
    <h2>How to use it</h2>
    <ol class="how">
      <li><strong>Read</strong> any section. You see its words, its Lean definition, the statements about it and every reference in and out.</li>
      <li><strong>Go back in time</strong>: pick a date to see a section as it stood. Where the old words are not yet rebuilt, the site says so.</li>
      <li><strong>Search</strong> the whole text from the box at the top.</li>
      <li><strong>Check</strong> it: clone the repo and run <code>lake build</code>.</li>
    </ol>
  </div>
</section>
<section class="features">{fc}</section>
<section class="method">
  <h2>What “formalised” means here</h2>
  <p>Each provision is a Lean definition: its exact words, its subsections and the references it makes. Each amendment
  Act is a dated list of changes. Statements about the text, such as “every reference resolves” or “only dignity and life
  are beyond derogation in an emergency”, are theorems. Lean will not accept a theorem until its kernel has checked the
  proof. Lean checks structure and consistency. It does not judge what is just or how a court will read the words.</p>
  <p class="muted">The idea comes from Kuber's <a href="https://leanvidhan.kuber.studio">Leanvidhan</a>, which did this for
  India's Constitution. The shared library is <a href="https://github.com/Zaangazowanie/law-lean-core">law-lean-core</a>, and
  the sister project, for <a href="https://bwlean.michaelponcana.com">Botswana</a>, uses it too.</p>
</section>
"""

if __name__ == "__main__":
    build()
