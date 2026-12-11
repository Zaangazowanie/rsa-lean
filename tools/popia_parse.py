#!/usr/bin/env python3
"""Parse the Protection of Personal Information Act 4 of 2013 into popia/data/provisions.json.

Source: the Act as published in Government Gazette 37067 of 26 November 2013 (gov.za, English pages), converted with
`pdftotext -layout` into popia/sources/act.txt. Every word comes from that text: page heads, page numbers and the
margin line numbers are removed, ligatures and quotes are put back.

Output per provision: {id, kind, num, chapter, chapterTitle, part, condition, heading, paras: [{label, path, text}]}.
Section 1's definitions are paragraphs of their own, with path "def:<term>".
"""
import json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "popia" / "sources" / "act.txt"
OUT = ROOT / "popia" / "data"

HEAD = re.compile(r"(No\.\s*37067\s+GOVERNMENT GAZETTE|Act No\. 4 of 2013\s+Protection of Personal Information Act)")
LABEL = re.compile(r"^\(([0-9]+[A-Z]?|[a-z]{1,2}|[ivxl]+)\)\s*")
ROMAN = re.compile(r"^[ivxl]+$")
SECTION = re.compile(r"^\s{0,6}(\d{1,3}[A-Z]?)\.\s*(.*)$")

def clean(s):
    s = s.replace("ﬁ", "fi").replace("ﬂ", "fl").replace("‘‘", "“").replace("’’", "”")
    return s

def norm(s):
    s = re.sub(r"\s+", " ", s).strip()
    # words broken at the end of a line: "ex- pedient"
    # ... except "him- or herself", which the Act writes with a hyphen and a space
    return re.sub(r"(\w)- (\w+)", lambda m: m.group(0) if m.group(2) in ("or", "and") else
                  m.group(1) + ("-" if m.group(2)[0].isupper() else "") + m.group(2), s)

def strip_margin(page):
    """Remove the margin line numbers (5, 10, 15 ...). They sit at the end of every fifth line of the page, so the
    line index minus the number is the same for all of them; a number that ends a line of text does not fit."""
    lines = page.split("\n")
    cands = []
    for i, l in enumerate(lines):
        m = re.search(r"\s+(\d{1,2})\s*$", l)
        if m and int(m.group(1)) % 5 == 0 and l[:m.start()].strip() and \
                not re.fullmatch(r"\s*(Condition|Part|CHAPTER|Chapter)\s+\d+\s*", l):
            cands.append((i, int(m.group(1)), m.start()))
    from collections import Counter
    # blank lines are kept by pdftotext, so count only non-blank lines up to each candidate
    idx = {}
    k = 0
    for i, l in enumerate(lines):
        idx[i] = k
        if l.strip():
            k += 1
    offs = Counter()
    for i, n, _ in cands:
        offs[idx[i] - n] += 1
    good = set()
    for i, n, _ in cands:
        o = idx[i] - n
        if any(offs[o + d] >= 2 for d in (-1, 0, 1)) or len(lines[i]) - len(lines[i].rstrip()) > 0 or n in (5,) and False:
            good.add(i)
    out = []
    for i, l in enumerate(lines):
        if i in good:
            l = l[: [c for c in cands if c[0] == i][0][2]]
        out.append(l)
    return "\n".join(out)

def body_lines():
    # the gov.za file carries the English pages; one Afrikaans page (17) slipped in, and is left out
    pages = [p for p in SRC.read_text().split("\f") if "Wet op Beskerming van Persoonlike Inligting" not in p]
    lines = clean("\n".join(strip_margin(p) for p in pages)).split("\n")
    out = []
    for l in lines:
        if HEAD.search(l) or re.fullmatch(r"\s*\d{1,3}\s*", l):
            continue
        out.append(l.rstrip())
    return out

def is_roman_ctx(lab, prev_letter):
    if not ROMAN.match(lab):
        return False
    if lab in ("i", "v", "x", "l") and prev_letter and ord(lab) == ord(prev_letter) + 1:
        return False
    return True

def main():
    lines = body_lines()
    # the body starts at the second "CHAPTER 1" (the first is in the table of contents)
    starts = [i for i, l in enumerate(lines) if l.strip() == "CHAPTER 1"]
    i0 = starts[1]
    sch = next(i for i, l in enumerate(lines) if i > i0 and l.strip() == "SCHEDULE")
    body, schedule = lines[i0:sch], lines[sch:]

    provs, cur = [], None
    chapter, ctitle, part, ptitle, cond, ctitle_cond = 0, "", None, None, None, None
    want = None
    pending = []      # non-empty lines since the last section text: the last is the next section's heading
    blank = True
    for l in body:
        s = l.strip()
        if not s:
            blank = True
            continue
        was_blank, blank = blank, False
        m = re.fullmatch(r"CHAPTER (\d+)", s)
        if m:
            chapter, part, ptitle, cond, want = int(m.group(1)), None, None, None, "chapter"
            if pending and cur is not None:
                cur["raw"].extend(x for x, _ in pending)   # the last lines of the section before
            pending = []
            continue
        if want == "chapter-more":
            if s.isupper():
                ctitle += " " + (s.title() if s.isupper() else s)
                ctitle = re.sub(r"\b(Of|And|The|In|For|To|By|On)\b(?!$)", lambda x: x.group(1).lower(), ctitle)
                continue
            want = None
        if want == "chapter":
            ctitle = s.title() if s.isupper() else s
            ctitle = re.sub(r"\b(Of|And|The|In|For|To|By|On)\b(?!$)", lambda x: x.group(1).lower(), ctitle)
            ctitle = ctitle[0].upper() + ctitle[1:]
            want = "chapter-more"      # titles that wrap onto a second line
            continue
        m = re.fullmatch(r"Part ([A-C])", s)
        if m and len(l) - len(l.lstrip()) > 15:
            part, want = m.group(1), "part"
            if pending and cur is not None:
                cur["raw"].extend(x for x, _ in pending)
            pending = []
            continue
        if want == "part":
            ptitle, want = s, None
            continue
        m = re.fullmatch(r"Condition (\d)", s)
        if m:
            cond, want = int(m.group(1)), "cond"
            if pending and cur is not None:
                cur["raw"].extend(x for x, _ in pending)
            pending = []
            continue
        if want == "cond":
            ctitle_cond, want = s, None
            continue
        # an indented sub-heading under a chapter title ("Prior authorisation" in Chapter 6)
        if len(l) - len(l.lstrip()) >= 25 and len(s.split()) <= 8 and s[:1].isupper() and not re.search(r"[.;:,—]$", s) \
                and not re.fullmatch(r"(Part [A-C]|Condition \d)", s) and not s.startswith("“"):
            continue
        m = SECTION.match(l)
        if m and (not provs or int(re.match(r"\d+", m.group(1)).group(0)) == int(re.match(r"\d+", provs[-1]["num"]).group(0)) + 1):
            # the heading is the last block of left-margin lines after a blank line (it may wrap)
            k = max([i for i, (_, b) in enumerate(pending) if b] or [len(pending) - 1]) if pending else 0
            heading = " ".join(x for x, _ in pending[k:])
            if cur is not None and pending[:k]:
                cur["raw"].extend(x for x, _ in pending[:k])
            pending = []
            cur = {"id": "s" + m.group(1), "kind": "section", "num": m.group(1), "chapter": chapter,
                   "chapterTitle": ctitle, "part": part, "partTitle": ptitle,
                   "condition": cond if chapter == 3 and part == "A" else None,
                   "conditionTitle": ctitle_cond if chapter == 3 and part == "A" else None,
                   "heading": norm(heading), "raw": [m.group(2)]}
            provs.append(cur)
            continue
        # a line at the left margin, not indented: the heading of the next section
        if not l[:1].isspace() and not LABEL.match(s) and not s.startswith("“"):
            pending.append((s, was_blank))
            continue
        if pending and cur is not None:
            cur["raw"].extend(x for x, _ in pending)
            pending = []
        if cur is not None:
            cur["raw"].append(s)
    if pending and cur is not None:
        cur["raw"].extend(x for x, _ in pending)

    for p in provs:
        p["paras"] = paragraphs(p)
        del p["raw"]

    provs.append(schedule_prov(schedule))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "provisions.json").write_text(json.dumps(provs, indent=1, ensure_ascii=False))
    print(f"{sum(p['kind'] == 'section' for p in provs)} sections, last s{provs[-2]['num']}; "
          f"{sum(len(p['paras']) for p in provs)} paragraphs; "
          f"{sum(len(x['text'].split()) for p in provs for x in p['paras'])} words; "
          f"{sum(1 for x in provs[0]['paras'] if x['path'].startswith('def:'))} definitions")

def paragraphs(p):
    paras, buf, stack, prev_letter = [], None, [], None
    for s in p["raw"]:
        # definitions in section 1: “term” means ...
        md = re.match(r"^“([^”]+)”(,| means| has| includes| in relation)", s) if p["num"] == "1" else None
        if md:
            buf = {"label": "", "path": "def:" + md.group(1), "text": s}
            paras.append(buf); stack = []; prev_letter = None
            continue
        labs = []
        while True:
            m = LABEL.match(s)
            if not m:
                break
            labs.append(m.group(1)); s = s[m.end():]
        if labs and buf is not None and re.search(r"\b(sub)?(sections?|paragraphs?|items?|regulations?)\s*$", buf["text"]):
            buf["text"] += " " + "".join(f"({x})" for x in labs) + s
            continue
        if labs:
            base_def = buf["path"] if buf and buf["path"].startswith("def:") else None
            for lab in labs:
                if re.match(r"^\d", lab):
                    stack, prev_letter = [lab], None
                elif len(lab) == 2 and lab[0] == lab[1] and not ROMAN.match(lab):
                    stack = [x for x in stack if not (len(x) == 2 and x[0] == x[1])] + [lab]
                elif is_roman_ctx(lab, prev_letter):
                    keep = [x for x in stack if re.match(r"^\d", x)] + ([prev_letter] if prev_letter else [])
                    stack = keep + [lab]
                else:
                    stack, prev_letter = [x for x in stack if re.match(r"^\d", x)] + [lab], lab
            path = ".".join(stack)
            if base_def:
                path = base_def.split("|")[0] + "|" + path
            buf = {"label": "".join(f"({x})" for x in labs), "path": path, "text": s}
            paras.append(buf)
        elif buf is None:
            buf = {"label": "", "path": "", "text": s}
            paras.append(buf)
        else:
            buf["text"] += " " + s
    for x in paras:
        x["text"] = norm(x["text"])
        if x["path"].startswith("def:") and "|" not in x["path"]:
            x["path"] = "def:" + x["path"][4:]
    return paras

def schedule_prov(lines):
    """Schedule: Laws amended by section 110. The gazette sets it as a three-column table whose columns move from page
    to page, so the rows are taken from the Laws.Africa digitisation of the same gazette (popia/sources/lawlib.html,
    CC BY 4.0), which holds it as a table. One paragraph per law: number and year | short title | extent."""
    import html as h
    t = (ROOT / "popia" / "sources" / "lawlib.html").read_text(errors="replace")
    seg = t[t.find("akn-attachments"):]
    paras = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", seg, flags=re.S):
        cells = [norm(clean(h.unescape(re.sub(r"<[^>]+>", " ", c)))) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, flags=re.S)]
        if len(cells) == 3 and re.match(r"^Act \d+ of \d{4}$", cells[0]):
            paras.append({"label": "", "path": f"law{len(paras) + 1}", "text": " | ".join(cells).replace('"', "“", 1)})
    assert len(paras) == 4, len(paras)
    return {"id": "sch", "kind": "schedule", "num": "", "chapter": 13, "chapterTitle": "Schedule", "part": None,
            "partTitle": None, "condition": None, "conditionTitle": None, "heading": "Laws amended by section 110",
            "paras": paras}

if __name__ == "__main__":
    main()
