#!/usr/bin/env python3
"""Parse the official DoJ 2026 edition of the Constitution (pdftotext -layout output) into data/provisions.json.

Input : sources/text/constitution-2026-edition.txt  (DoJ 30th-anniversary print, amended to the 17th Amendment)
Output: data/provisions.json  one record per section / schedule:
        {id, kind, num, chapter, chapterTitle, part, heading, paras:[{label, path, text}], notes:[...], repealed}

Nothing here is hand-edited text: every word comes from the official print. Layout noise (page numbers, running
headers) is removed; the bracketed editorial notes ("[S. 54 substituted by s. 3 of ...]") are kept apart as notes.
"""
import json, re, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "sources/text/constitution-2026-edition.txt"
OUT = ROOT / "data/provisions.json"

RUNNING = re.compile(r"^\s*(Chapter \d+: .*|Schedule \d+[AB]?: .*|Schedule \d+[AB]?|Preamble|Index|Annexure [A-Z])\s*$")
PAGENO = re.compile(r"^\s*\d{1,3}\s*$")
CHAPTER = re.compile(r"^\s*CHAPTER (\d+)\s*$")
SCHEDULE = re.compile(r"^\s*SCHEDULE (\d+[AB]?)\s*$")
SECTION = re.compile(r"^(\d{1,3}[A-Z]?)\.(\s+(.*))?$")
LABEL = re.compile(r"^\(([0-9]+[A-Z]?|[a-z]{1,2}[A-Z]?|[ivxl]+)\)\s*")
ROMAN = re.compile(r"^[ivxl]+$")

def is_roman_ctx(lab, prev_letter):
    """'(i)' is a roman numeral unless it continues a lettered run (...(g), (h), (i))."""
    if not ROMAN.match(lab):
        return False
    if lab in ("i", "v", "x", "l") and prev_letter and ord(lab) == ord(prev_letter) + 1:
        return False
    return True

def norm(s):
    s = s.replace("—", "—").replace("ﬁ", "fi").replace("ﬂ", "fl").replace("’", "’")
    s = re.sub(r"\s+", " ", s).strip()
    # a word broken over two lines: keep a real hyphen ("co-ordination", "Non-Derogable"), drop a soft one
    # ("Constitu- tion")
    def join(m):
        a, b = m.group(1), m.group(2)
        if b[:1].isupper() or a.lower().split()[-1] in ("co", "non", "waste", "self", "re", "pre", "sub", "ex", "well", "by"):
            return f"{a}-{b}"
        return a + b
    return re.sub(r"(\w+)- (\w+)", join, s)

def main():
    lines = SRC.read_text(encoding="utf-8").split("\n")
    # the body starts at the second PREAMBLE (the first is in the table of contents)
    starts = [i for i, l in enumerate(lines) if l.strip() == "PREAMBLE"]
    body = lines[starts[-1]:]
    # the index at the back is not part of the text
    end = next((i for i, l in enumerate(body) if l.strip() in ("INDEX", "Index") and i > 6000), len(body))
    body = body[:end]

    provs = []
    cur = None
    chapter, chapter_title, part = 0, "Preamble", None
    want_title = None   # 'chapter' or 'schedule' while waiting for the title line
    in_note = False
    last_sec = 0

    def new(kind, num, heading):
        nonlocal cur
        cur = {"id": ("s" if kind == "section" else "sch" if kind == "schedule" else "pre") + num,
               "kind": kind, "num": num, "chapter": chapter, "chapterTitle": chapter_title, "part": part,
               "heading": heading, "raw": [], "notes": []}
        provs.append(cur)

    new("preamble", "", "Preamble")
    pending = []  # non-empty lines since last section start (the last one may be the next section's heading)

    i = 0
    while i < len(body):
        l = body[i].rstrip()
        i += 1
        if not l.strip() or PAGENO.match(l) or RUNNING.match(l):
            if not l.strip() and cur is not None:
                cur["raw"].append("")
            # a running head that wraps: "Schedule 4: Functional Areas of Concurrent National and" /
            # "Provincial Legislative Competence", both centred
            if l.strip() and RUNNING.match(l) and ":" in l and i < len(body) and body[i].strip() \
                    and len(body[i]) - len(body[i].lstrip()) >= 15 and not re.match(r"^\s*(SCHEDULE|CHAPTER)\b", body[i]):
                i += 1
            continue
        m = CHAPTER.match(l)
        if m and l.strip().startswith("CHAPTER") and len(l) - len(l.lstrip()) > 10:
            chapter, part, want_title = int(m.group(1)), None, "chapter"
            continue
        m = SCHEDULE.match(l)
        if m and len(l) - len(l.lstrip()) > 10:
            chapter, part = 15, None
            new("schedule", m.group(1), "")
            want_title = "schedule"
            continue
        if want_title:
            t = norm(l)
            if want_title == "chapter":
                chapter_title = re.sub(r"(?<!^)\b(Of|And|The|In|For)\b", lambda m: m.group(1).lower(),
                                       t.title()) if t.isupper() else t
            else:
                cur["chapterTitle"] = "Schedules"
                if t.startswith("["):          # repealed schedule: the title line is the editorial note
                    cur["notes"].append(t); cur["heading"] = "(repealed)"; cur["repealedSchedule"] = True
                    in_note = not t.endswith("]") and not t.endswith("].")
                    want_title = None
                    continue
                cur["heading"] = t
                # titles that wrap onto a second centred line
                while i < len(body) and body[i].strip() and len(body[i]) - len(body[i].lstrip()) >= 15 \
                        and not re.match(r"^\s*Part [A-Z]\s*$", body[i]):
                    cur["heading"] += " " + norm(body[i]); i += 1
            want_title = None
            continue
        s = l.strip()
        # bracketed editorial notes; may run over several lines
        if in_note or (s.startswith("[") and cur is not None and cur["kind"] != "preamble"):
            if s.startswith("["):
                cur["notes"].append(s)
                cur["raw"].append(f"\x00NOTE{len(cur['notes']) - 1}")
            else:
                cur["notes"][-1] += " " + s
            in_note = not s.endswith("]") and not s.endswith("].")
            continue
        if l.strip() == "Table of Non-Derogable Rights" and cur["id"] == "s37":
            # the Table in s 37(5)(c) is printed in three columns; read it by column, one row per section
            rows, row = [], None
            while i < len(body) and not re.match(r"^\s*\(6\)", body[i]):
                r = body[i].rstrip(); i += 1
                if not r.strip() or PAGENO.match(r) or RUNNING.match(r) or "Section" in r[:22] and "title" in r \
                        or r.strip() in ("number",) or re.fullmatch(r"\s*1\s+2\s+3\s*", r):
                    continue
                num, title, ext = r[:12].strip(), r[12:38].strip(), r[38:].strip()
                if num.isdigit():
                    row = [num, title, ext]; rows.append(row)
                elif row:
                    if title:
                        row[1] = (row[1][:-1] if row[1].endswith("-") else row[1] + " ") + title
                    if ext:
                        row[2] += " " + ext
            cur["raw"].append("TABLE OF NON-DEROGABLE RIGHTS")
            cur["table"] = [{"section": n, "title": norm(t), "extent": norm(x)} for n, t, x in rows]
            continue
        m = SECTION.match(l)
        if m and chapter <= 14 and chapter >= 1:
            num = m.group(1)
            n = int(re.match(r"\d+", num).group(0))
            if last_sec <= n <= last_sec + 3:
                # heading = last non-empty raw line of the previous provision
                raw = cur["raw"]
                markers = []   # note markers stay with the provision they belong to
                while raw and (not raw[-1].strip() or raw[-1].startswith("\x00")):
                    x = raw.pop()
                    if x.startswith("\x00"):
                        markers.insert(0, x)
                heading = norm(raw.pop()) if raw else ""
                # headings that wrap: earlier lines also at column 0 belong to the heading
                while raw and raw[-1].strip() and not raw[-1][:1].isspace() and not SECTION.match(raw[-1]) \
                        and len(raw[-1].strip()) > 3 and not raw[-1].startswith("\x00"):
                    heading = norm(raw.pop()) + " " + heading
                # a centred part heading just before (e.g. "General Financial Matters")
                while raw and not raw[-1].strip():
                    raw.pop()
                def titled(x):
                    ws = x.split()
                    return all(w[:1].isupper() for w in ws if len(w) > 3) and x[:1].isupper()
                if raw and len(raw[-1]) - len(raw[-1].lstrip()) >= 12 and len(raw[-1].split()) <= 8 \
                        and not re.search(r"[.;:,—]$", raw[-1].strip()) and titled(raw[-1].strip()):
                    part = norm(raw.pop())
                raw.extend(markers)
                new("section", num, heading)
                last_sec = n
                rest = m.group(3) or ""
                if rest.strip():
                    cur["raw"].append(rest)
                continue
        cur["raw"].append(l)

    # build paragraphs with label paths
    for p in provs:
        paras, stack, prev_letter = [], [], None
        if p["kind"] == "section":
            lines_ = [x for x in p["raw"]]
        else:
            lines_ = p["raw"]
        buf = None
        annex = ""
        for l in lines_:
            s = l.strip()
            if not s:
                continue
            if s == "TABLE OF NON-DEROGABLE RIGHTS":
                paras.append({"label": "", "path": "", "text": "Table of Non-Derogable Rights"})
                for row in p["table"]:
                    paras.append({"label": "", "path": "", "table": True,
                                  "text": f"Section {row['section']} | {row['title']} | {row['extent']}"})
                buf = None
                continue
            mn = re.fullmatch(r"\x00NOTE(\d+)", s)
            if mn:
                p.setdefault("noteAt", {})[mn.group(1)] = (buf["path"] if buf else "", len(paras) - 1)
                continue
            ma = re.fullmatch(r"ANNEXURE ([A-Z])", s)
            if ma and p["kind"] == "schedule":
                annex = "annex" + ma.group(1) + "."
                buf = {"label": "", "path": annex.rstrip("."), "text": f"Annexure {ma.group(1)}"}
                paras.append(buf)
                continue
            # a line may carry several labels: "(3) (a) The national ..."
            labs = []
            while True:
                m = LABEL.match(s)
                if not m:
                    break
                labs.append(m.group(1))
                s = s[m.end():]
            # "subject to subsection\n(2), a matter": a label that continues a cross-reference is not a new paragraph
            if labs and buf is not None and re.search(r"\b(sub)?(sections?|paragraphs?|items?)\s*$", buf["text"]) \
                    and p["kind"] == "section":
                buf["text"] += " " + "".join(f"({x})" for x in labs) + s
                continue
            if labs and p["kind"] != "section":
                # Schedules keep their labels in the running text: "20. (1) ... (2) ..."
                s = "".join(f"({x})" for x in labs) + " " + s
                labs = []
            if labs and p["kind"] == "section":
                for lab in labs:
                    if re.match(r"^\d", lab):
                        stack, prev_letter = [lab], None
                    elif is_roman_ctx(lab, prev_letter):
                        stack = [x for x in stack if not ROMAN.match(x) or x in "abcdefghjkmnopqrstuwyz"][:2]
                        # keep subsection + paragraph, replace subparagraph
                        base = [x for x in stack if re.match(r"^\d", x)] + ([prev_letter] if prev_letter else [])
                        stack = base + [lab]
                    else:
                        base = [x for x in stack if re.match(r"^\d", x)]
                        stack, prev_letter = base + [lab], lab[0] if len(lab) == 1 else lab[-1]
                buf = {"label": "".join(f"({x})" for x in labs), "path": ".".join(stack), "text": s}
                paras.append(buf)
            elif buf is None or (p["kind"] != "section" and re.match(r"^\d+[A-Z]?\.\s", s)):
                buf = {"label": "", "path": "", "text": s}
                m = re.match(r"^(\d+[A-Z]?)\.\s", s)
                if m and p["kind"] == "schedule":
                    buf["path"] = annex + "item" + m.group(1)
                paras.append(buf)
            else:
                buf["text"] += " " + s
        for x in paras:
            x["text"] = norm(x["text"])
        p["paras"] = paras
        at = p.pop("noteAt", {})
        p["notes"] = [{"text": n, "after": at.get(str(k), ("", -1))[0],
                       **({"at": at[str(k)][1]} if str(k) in at and at[str(k)][1] >= 0 else {})}
                      for k, n in enumerate(p["notes"])]
        p["repealed"] = bool(paras) and all(re.fullmatch(r"\.{3,}|…+|\.\s?\.\s?\.+", x["text"]) for x in paras) \
            or (not paras and p["kind"] == "section") or bool(p.pop("repealedSchedule", False))
        del p["raw"]

    # official chapter titles (the print wraps some of them over two lines); checked against the parsed first words
    titles = {0: "Preamble", 1: "Founding Provisions", 2: "Bill of Rights", 3: "Co-operative Government",
              4: "Parliament", 5: "The President and National Executive", 6: "Provinces", 7: "Local Government",
              8: "Courts and Administration of Justice", 9: "State Institutions Supporting Constitutional Democracy",
              10: "Public Administration", 11: "Security Services", 12: "Traditional Leaders", 13: "Finance",
              14: "General Provisions", 15: "Schedules"}
    for p in provs:
        parsed = p["chapterTitle"].lower().split()[:2]
        assert titles[p["chapter"]].lower().split()[:2] == parsed, (p["id"], p["chapterTitle"])
        p["chapterTitle"] = titles[p["chapter"]]
        if p["kind"] == "schedule" and p["heading"].isupper():
            p["heading"] = p["heading"].title()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(provs, indent=1, ensure_ascii=False))
    secs = [p for p in provs if p["kind"] == "section"]
    print(f"{len(secs)} sections, {sum(p['kind']=='schedule' for p in provs)} schedules, "
          f"{sum(len(p['notes']) for p in provs)} notes, {sum(p['repealed'] for p in provs)} repealed/empty",
          file=sys.stderr)
    nums = [int(re.match(r"\d+", p["num"]).group(0)) for p in secs]
    missing = sorted(set(range(1, 244)) - set(nums))
    if missing:
        print("MISSING section numbers:", missing, file=sys.stderr)

if __name__ == "__main__":
    main()
