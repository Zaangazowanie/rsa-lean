"""The POPIA pages of the site, under /popia/. Called by tools/build_site.py, which passes its page helpers."""
import json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "popia" / "data"
GH = "https://github.com/Zaangazowanie/rsa-lean"
P = json.loads((D / "provisions.json").read_text())
BYID = {p["id"]: p for p in P}
COM = json.loads((D / "commencement.json").read_text())
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
EXTERNAL = re.compile(r"^\s*(?:\([^)]*\)\s*)*(?:,?\s*(?:and|or|to)\s+\(?[\w()]+\)?\s*)*,?\s*(of|in)\s+(the\s+)?"
                      r"(Promotion of Access|Constitution|[A-Z][\w’']+( [A-Z][\w’']+)* Act|Act No|that Act|previous)")

def nice(d):
    y, m, dd = d.split("-")
    return f"{int(dd)} {MONTHS[int(m) - 1]} {y}"

def url(pid):
    return "/popia/schedule/" if pid == "sch" else f"/popia/s/{pid[1:]}/"

def label(pid):
    return "Schedule" if pid == "sch" else f"s {pid[1:]}"

# when each section took effect
START = {}
for ins in COM["instruments"]:
    units = [tuple(u) for u in ins["units"]]
    for a, b in ins.get("range", []):
        units += [(k, 0) for k in range(a, b + 1)]
    for s, sub in units:
        START.setdefault(s, []).append((sub, ins))

ERA = {"2014-04-11": "c1", "2020-07-01": "c2", "2021-06-30": "c3"}

def start_html(num):
    n = int(num)
    if n not in START:
        return ('<p>Named by no commencement proclamation. Section 115 is the section the proclamations are made under; '
                '<a href="/popia/findings/#f1">see the finding</a>.</p>')
    parts = []
    for sub, ins in sorted(START[n], key=lambda x: x[0]):
        what = f"Subsection ({sub})" if sub else "In force"
        parts.append(f'<li class="{ERA[ins["day"]]}"><i></i>{what} from {nice(ins["day"])} '
                     f'<span><a href="{ins["url"]}">{ins["what"]}</a>, {ins["gazette"]}</span></li>')
    extra = ""
    if n == 58:
        a = COM["applicability"][0]
        extra = (f'<p class="note">{a["what"]}: from 1 February 2022, by Information Regulator '
                 f'<a href="{a["notices"][1]["url"]}">Notice 560 of 2021</a>, which moved the date of '
                 f'<a href="{a["notices"][0]["url"]}">Notice 297</a> (1 July 2021). gov.za still gives 1 July 2021.</p>')
    return f'<ul class="who">{"".join(parts)}</ul>{extra}'

def linkify(t, e):
    out, last = [], 0
    for m in re.finditer(r"\b(sections?) (\d{1,3})\b", t):
        if EXTERNAL.match(t[m.end():m.end() + 90]) or f"s{m.group(2)}" not in BYID:
            continue
        out.append(e(t[last:m.start()]))
        out.append(f'<a href="{url("s" + m.group(2))}">{e(m.group(0))}</a>')
        last = m.end()
    out.append(e(t[last:]))
    return "".join(out)

def depth(x):
    path = x["path"]
    if not path or path.startswith("def:") and "|" not in path:
        return 0
    if "|" in path:
        return 1 + path.split("|")[1].count(".")
    labs = re.findall(r"\(([^)]+)\)", x["label"])
    if labs and re.match(r"^\d", labs[0]):
        return 0
    return max(0, path.count("."))

def text_html(p, e):
    out = []
    for x in p["paras"]:
        d = min(depth(x), 3)
        anchor = ""
        if x["path"].startswith("def:") and "|" not in x["path"]:
            term = x["path"][4:]
            anchor = f' id="def-{re.sub(r"[^a-z0-9]+", "-", term.lower())}"'
            body = re.sub(r"^“([^”]+)”", lambda m: f"<dfn>“{e(m.group(1))}”</dfn>", linkify(x["text"], e).replace("&quot;", '"'))
        else:
            body = linkify(x["text"], e)
            if x["path"] and not x["path"].startswith("def:"):
                anchor = f' id="p-{x["path"].replace(".", "-")}"'
        if p["id"] == "sch":
            law_, title, extent = (x["text"].split(" | ") + ["", ""])[:3]
            out.append(f'<section class="schrow"><h3>{e(law_)} · {e(title)}</h3><p>{linkify(extent, e)}</p></section>')
            continue
        out.append(f'<p class="d{d}"{anchor}>' + (f'<span class="lab">{e(x["label"])}</span> ' if x["label"] else "") + body + "</p>")
    return "\n".join(out)

FINDINGS = [
    ("f1", "No proclamation names section 115",
     "POPIA took effect in pieces, by two proclamations made under section 115: section 1, Part A of Chapter 5 and "
     "sections 112 and 113 on 11 April 2014; most of the Act on 1 July 2020; sections 110 and 114(4) on 30 June 2021. "
     "Lean proves that the proclamations name every section from 1 to 114 exactly once, nothing outside the Act, and "
     "never section 115, “Short title and commencement”, the section they are made under.",
     ["every_section_once", "s115_never_named", "nothing_extra"]),
    ("f2", "gov.za gives the wrong date for section 58(2)",
     "Section 58(2) bars processing that needs prior authorisation until the Regulator has decided. Section 114(3) let "
     "the Regulator decide when it starts to apply to processing already under way. The Regulator first set 1 July "
     "2021 (Notice 297), then moved it to 1 February 2022 (Notice 560, Government Gazette 44761). The government's own "
     "POPIA page still lists 1 July 2021.", ["s58_2_later_than_govza_says"]),
    ("f3", "The Regulator came six years before the rules",
     "The Information Regulator (Part A of Chapter 5) was established from 11 April 2014. The conditions it enforces "
     "(sections 8 to 25) took effect on 1 July 2020, with a year to comply, to 1 July 2021.",
     ["regulator_first", "grace_period", "s114_split"]),
    ("f4", "Every offence has exactly one penalty",
     "The Act creates twelve offences. Section 107 gives each exactly one maximum: seven carry up to ten years in "
     "prison (such as obstructing the Regulator, or selling account numbers), five up to twelve months (such as "
     "failing to notify processing that needs prior authorisation). No offence is left without a penalty, and none "
     "is given two. Separately, the Regulator may impose an administrative fine of up to R10 million.",
     ["every_offence_one_penalty", "offence_counts", "s59_and_s100"]),
    ("f5", "An objection can stop some processing but not all",
     "A data subject may object to processing that rests on legitimate interests or a public duty (s 11(1)(d) to "
     "(f)), and the processing must then stop. Processing needed for a contract with them, or required by law, cannot "
     "be stopped by objecting.", ["objection_stops_legitimate_interest", "objection_does_not_stop_contract_or_law",
                                  "three_grounds_objectable"]),
    ("f6", "Being a customer is not enough for marketing by SMS or e-mail",
     "Electronic direct marketing needs consent, or an existing customer whose details came from a sale, for the "
     "marketer's own similar products, with a free opt-out offered. Missing any one of the three, it is unlawful.",
     ["customer_needs_all_three", "no_consent_no_customer", "consent_suffices"]),
    ("f7", "The eight conditions match the Act's own headings",
     "Section 4(1) lists the eight conditions for lawful processing and the sections each one is in. Chapter 3 prints "
     "them as headings over those sections. The two agree exactly, and together cover sections 8 to 25 once each.",
     ["s4_matches_chapter3_headings", "conditions_cover_8_to_25", "s4_1_b_refs"]),
    ("f8", "A widely used copy of the Act drops words",
     "The text here is the gazetted Act, checked word for word against the Laws.Africa digitisation on "
     "lawlibrary.org.za. They agree everywhere except three places where that copy is wrong: it leaves out "
     "“examine, operate and test any equipment found there which is used or intended to be” from section 82(2), "
     "lower-cases two words in section 47, and runs the Schedule on after section 115.", []),
]

SHORT = [
    "The proclamations that brought POPIA into force cover every section once, except section 115, which neither names.",
    "The Regulator moved the date to 1 February 2022; the government's POPIA page still says 1 July 2021.",
    "The Information Regulator was set up in 2014; the rules it enforces only started on 1 July 2020.",
    "Twelve offences, each with exactly one maximum penalty: seven up to ten years, five up to twelve months.",
    "Objecting stops processing based on legitimate interests, but not processing needed for a contract or required by law.",
    "Without consent, marketing by SMS or e-mail needs a customer from a sale, own similar products and a free opt-out.",
    "Section 4's list of the eight conditions and Chapter 3's headings agree exactly, covering sections 8 to 25.",
    "The Laws.Africa copy leaves words out of section 82(2); the gazette has them.",
]

def build(page, write, e, stmts, out, numbers):
    pst = [s for s in stmts if s["popia"]]
    names = {s["name"] for s in pst}
    by = {}
    for st in pst:
        ids = set(re.findall(r"\bp_(s\d+|sch)\b", st["stmt"]))
        m = re.match(r"(s\d+|sch)_", st["name"]) or re.match(r"anchor_(s\d+)_", st["name"])
        if m:
            ids.add(m.group(1))
        for i in ids:
            by.setdefault(i, []).append(st)
    inbound = {}
    for p in P:
        for r in p.get("refs", []):
            if r["ok"] and r["to"] in BYID and r["to"] != p["id"]:
                inbound.setdefault(r["to"], set()).add(p["id"])
    sub = '<p class="subnav"><a href="/popia/">POPIA</a> · <a href="/popia/read/">Read</a> · <a href="/popia/checks/">Checks</a> · <a href="/popia/findings/">Findings</a></p>'
    nsec = sum(p["kind"] == "section" for p in P)
    nref = sum(1 for p in P for r in p.get("refs", []) if r["ok"])

    # ---- landing
    grid = []
    chaps = {}
    for p in P:
        if p["kind"] == "section":
            chaps.setdefault((p["chapter"], p["chapterTitle"]), []).append(p)
    for (c, t), ps in chaps.items():
        cells = []
        for p in ps:
            n = int(p["num"])
            cls = "c0" if n not in START else ERA[min(i["day"] for _, i in START[n])]
            split = " split" if n in START and len({i["day"] for _, i in START[n]}) > 1 else ""
            cells.append(f'<a class="cell {cls}{split}" href="{url(p["id"])}" title="s {n}. {e(p["heading"])}">{n}</a>')
        grid.append(f'<div class="grow"><p><span>Chapter {c}</span> {e(t)}</p><div class="cells">{"".join(cells)}</div></div>')
    finds = "".join(f'<li><span class="fn">{i + 1}</span><div><a href="/popia/findings/#{fid}">{e(t)}</a><p>{e(SHORT[i])}</p></div></li>'
                    for i, (fid, t, x, _) in enumerate(FINDINGS))
    starts = [("s11", "Section 11", "The six grounds for processing, and the right to object."),
              ("s26", "Section 26", "Special personal information: what may not be processed."),
              ("s22", "Section 22", "Telling the Regulator and people when data leaks."),
              ("s69", "Section 69", "Marketing by SMS, e-mail and automated calls."),
              ("s72", "Section 72", "Sending personal information abroad."),
              ("s107", "Section 107", "Penalties.")]
    body = f"""
<section class="intro narrow wide">
  {sub}
  <h1>POPIA, in Lean</h1>
  <p class="lede">The Protection of Personal Information Act 4 of 2013, word for word as gazetted, written as code a
  computer checks. Every cross-reference resolves, the dates each part took effect come from the proclamations, and the
  core rules (the eight conditions, the grounds for processing, special information, marketing, transfers abroad,
  offences and penalties) are modelled and proved.</p>
  <p class="facts">{nsec} sections and a Schedule · {nref} cross-references, all resolved · {numbers['theorems']}
  statements checked · {numbers['sorry']} left unproved · no amending Act to date</p>
</section>
<section class="narrow wide">
  <h2>What checking it turned up</h2>
  <ol class="finds">{finds}</ol>
  <p class="meta"><a href="/popia/findings/">The findings in full, with the Lean proofs</a></p>
</section>
<section class="narrow wide">
  <h2>When each section took effect</h2>
  <p class="how">Each square is a section. Its colour says when it took effect. Click one to read it.</p>
  <ul class="legend"><li class="c1"><i></i>11 April 2014</li><li class="c2"><i></i>1 July 2020</li>
  <li class="c3"><i></i>30 June 2021</li><li class="c0"><i></i>named by no proclamation</li>
  <li class="split-l"><i></i>split across two dates</li></ul>
  <div class="grid">{"".join(grid)}</div>
</section>
<section class="narrow wide twocol">
  <div>
    <h2>Good places to start</h2>
    <ul class="starts">{"".join(f'<li><a href="{url(i)}">{e(k)}</a> {e(t)}</li>' for i, k, t in starts)}</ul>
    <p class="meta"><a href="/popia/read/">The whole Act</a> · <a href="/popia/checks/">Every checked statement</a></p>
  </div>
  <div>
    <h2>Sources</h2>
    <p>The Act as published in Government Gazette 37067 (26 November 2013), from
    <a href="https://www.gov.za/sites/default/files/gcis_document/201409/3706726-11act4of2013protectionofpersonalinforcorrect.pdf">gov.za</a>,
    checked word for word against the <a href="https://lawlibrary.org.za/akn/za/act/2013/4/eng@2013-11-26">Laws.Africa
    copy</a>, which records no amendment to the Act. Commencement: Proclamation R. 25 of 2014 and Proclamation R. 21 of
    2020; section 58(2): Information Regulator Notices 297 and 560 of 2021. A formal model of the text, not legal advice.</p>
  </div>
</section>
"""
    write("/popia/", page("POPIA in Lean · RSA Lean", body, "The Protection of Personal Information Act, formalised in Lean.", "/popia/"))

    # ---- read
    toc = []
    for (c, t), ps in chaps.items():
        items = "".join(f'<li><a href="{url(p["id"])}"><span class="num">{p["num"]}</span> {e(p["heading"])}</a></li>' for p in ps)
        toc.append(f'<section class="chap"><h2>{c}. {e(t)}</h2><ol class="toc">{items}</ol></section>')
    toc.append('<section class="chap"><h2>Schedule</h2><ol class="toc"><li><a href="/popia/schedule/">Laws amended by section 110</a></li></ol></section>')
    write("/popia/read/", page("POPIA: contents · RSA Lean", f'<div class="narrow wide">{sub}<h1>Protection of Personal Information Act, 2013</h1>'
          f'<p class="lede">Act 4 of 2013. Twelve chapters, {nsec} sections and a Schedule.</p><div class="cols">{"".join(toc)}</div></div>', path="/popia/read/"))

    # ---- sections
    order = [p["id"] for p in P]
    for k, pid in enumerate(order):
        p = BYID[pid]
        name = "Schedule" if pid == "sch" else f"Section {p['num']}"
        crumbs = f'<a href="/popia/read/">POPIA</a> · Chapter {p["chapter"]}, {e(p["chapterTitle"])}' if pid != "sch" else '<a href="/popia/read/">POPIA</a>'
        if p.get("part"):
            crumbs += f' · Part {p["part"]}, {e(p.get("partTitle") or "")}'
        if p.get("condition"):
            crumbs += f' · Condition {p["condition"]}, {e(p["conditionTitle"])}'
        sts = by.get(pid, [])
        refs_out = sorted({r["to"] for r in p.get("refs", []) if r["ok"] and r["to"] in BYID and r["to"] != pid}, key=lambda x: int(x[1:]) if x[1:].isdigit() else 999)
        ro = ('<section><h3>Refers to</h3><ul class="inline">' + "".join(f'<li><a href="{url(x)}">{label(x)}</a></li>' for x in refs_out) + "</ul></section>") if refs_out else ""
        ri = sorted(inbound.get(pid, []), key=lambda x: int(x[1:]) if x[1:].isdigit() else 999)
        rih = ('<section><h3>Referred to by</h3><ul class="inline">' + "".join(f'<li><a href="{url(x)}">{label(x)}</a></li>' for x in ri) + "</ul></section>") if ri else ""
        stb = (f'<section><h3>Checked <span class="n">{len(sts)}</span></h3>' + "".join(
            f'<div class="stmt"><a href="/popia/checks/#{s["name"]}"><code>{e(s["name"])}</code></a> <span class="about">{e(s["doc"][:140])}</span></div>'
            for s in sts[:14]) + (f'<p class="note">and {len(sts) - 14} more</p>' if len(sts) > 14 else "") + "</section>") if sts else ""
        when = f'<section><h3>Took effect</h3>{start_html(p["num"])}</section>' if pid != "sch" else ""
        lean = (f'<section><h3>In Lean</h3><pre><code>def p_{pid} : Provision where\n  key  := key!"{pid}"\n  kind := .{p["kind"]}\n'
                f'  refs := [ {len([r for r in p.get("refs", []) if r["ok"]])} references ]\n  text := law!"…"</code></pre>'
                f'<a class="src" href="{GH}/tree/main/RsaLean/Popia">RsaLean/Popia</a></section>')
        prev_l = f'<a href="{url(order[k-1])}">← {label(order[k-1])}</a>' if k > 0 else "<span></span>"
        next_l = f'<a href="{url(order[k+1])}">{label(order[k+1])} →</a>' if k + 1 < len(order) else "<span></span>"
        body = f"""
<div class="twopane">
  <article class="prov">
    <p class="crumbs">{crumbs}</p>
    <h1><span class="num">{name}</span>{e(p['heading'])}</h1>
    <div class="text">{text_html(p, e)}</div>
    <nav class="pn">{prev_l}{next_l}</nav>
  </article>
  <aside class="pane">{when}{stb}{ro}{rih}{lean}</aside>
</div>"""
        write(url(pid), page(f"POPIA {name}. {p['heading']} · RSA Lean", body, f"POPIA {name}, {p['heading']}.", url(pid)))

    # ---- checks
    groups = {}
    for st in pst:
        groups.setdefault(st["file"].split("/")[-1].replace(".lean", ""), []).append(st)
    titles = {"Model": "The rules, modelled", "Commencement": "When each section took effect", "Refs": "Cross-references",
              "Anchors": "The exact words each model rests on"}
    secs = []
    for g in ["Model", "Commencement", "Refs", "Anchors"] + [g for g in groups if g not in titles]:
        if g in groups:
            secs.append(f'<section id="{g.lower()}"><h2>{e(titles.get(g, g))} <span class="n">{len(groups[g])}</span></h2>' + "".join(
                f'<details class="stmt" id="{s["name"]}"><summary><span class="tick">✓</span><span class="sdoc"><code>{e(s["name"])}</code> {e(s["doc"])}</span></summary>'
                f'<pre><code>{e(s["stmt"])}</code></pre><a class="src" href="{GH}/blob/main/{s["file"]}#L{s["line"]}">{s["file"]} line {s["line"]}</a></details>'
                for s in groups[g]) + "</section>")
    write("/popia/checks/", page("POPIA: checked statements · RSA Lean", f'<div class="narrow">{sub}<h1>{len(pst)} checked statements</h1>'
          f'<p class="lede">Each is proved in Lean 4 and checked by the kernel on every build. None is left unproved.</p>' + "".join(secs) + "</div>", path="/popia/checks/"))

    # ---- findings
    fl = []
    for i, (fid, t, x, proofs) in enumerate(FINDINGS):
        pr = ", ".join(f'<a href="/popia/checks/#{n}"><code>{e(n)}</code></a>' for n in proofs if n in names)
        fl.append(f'<li id="{fid}"><h2>{e(t)}</h2><p>{e(x)}</p>' + (f'<p class="meta">Proved by {pr}.</p>' if pr else "") + "</li>")
    write("/popia/findings/", page("POPIA: findings · RSA Lean", f'<div class="narrow">{sub}<h1>Findings</h1><p class="lede">What building '
          f'the model of POPIA turned up. None of this is a legal opinion.</p><ol class="findings">{"".join(fl)}</ol></div>', path="/popia/findings/"))
    missing = [n for _, _, _, ps in FINDINGS for n in ps if n not in names]
    assert not missing, missing
    return len(order)
