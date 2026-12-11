#!/usr/bin/env python3
"""Build data/amendments.json: the 18 amendment Acts, what each changed, and when.

Each change is read from the Act itself (its section headings: "Amendment of section 90 of Act 108 of 1996",
"Substitution of section 54 ...", "Insertion of section 230A ...", "Amendment of Schedule 6 ..."). Dates come from
data/commencement.json (each with its source). The editorial notes of the 2026 print are compared against the Acts
in data/notes_vs_acts.json: a change the Acts make but the print does not note is listed there.
"""
import json, re, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TXT = ROOT / "sources/text"

ACTS = [  # n, file, Act no, year, short title as cited since the Citation of Constitutional Laws Act 5 of 2005
    (1, "1997-035", 35, 1997), (2, "1998-065", 65, 1998), (3, "1998-087", 87, 1998),
    (4, "const4th-1999", 3, 1999), (5, "const5th-1999", 2, 1999), (6, "const6th-2001gg", 34, 2001),
    (7, "const7th-2001gg", 61, 2001), (8, "const8th-2002gg", 18, 2002), (9, "const9th-2002gg", 21, 2002),
    (10, "const10th-2003gg", 2, 2003), (11, "const11th-2003gg", 3, 2003), (12, "const12th-2005gg", None, 2005),
    (13, "const13th-2007gg", 23, 2007), (14, "const14th_2008gg", None, 2008), (15, "const15th_2008gg", None, 2008),
    (16, "const16th_2009gg", None, 2009), (17, "const17th_2013gg36128no72", None, 2012),
    (18, "2023-003-Constitution18thAmendment-gg49041-GoN3730-27Jul2023", 3, 2023),
]
ORD = ["", "First", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh", "Eighth", "Ninth", "Tenth", "Eleventh",
       "Twelfth", "Thirteenth", "Fourteenth", "Fifteenth", "Sixteenth", "Seventeenth", "Eighteenth"]

HEAD = re.compile(r"^\s*(Amendment|Substitution|Insertion|Repeal|Addition|Deletion|Renumbering)\s+of\s+"
                  r"(sections?|Schedules?|items?|Part|heading|Chapter)\s*([0-9]+[A-Z]?(?:\s*(?:,|and)\s*[0-9]+[A-Z]?)*)"
                  r"(.*)$", re.I)

def norm_ws(s):
    return re.sub(r"\s+", " ", s).strip()

def main():
    com = {}
    cp = ROOT / "data/commencement.json"
    if cp.exists():
        for c in json.loads(cp.read_text()):
            com[c["n"]] = c
    out = []
    for n, f, actno, year in ACTS:
        t = (TXT / f"{f}.txt").read_text(encoding="utf-8", errors="replace")
        # only the English text: Acts are printed with a second official language on facing pages
        lines = t.split("\n")
        changes = []
        k = 0
        for l in lines:
            m = HEAD.match(l)
            ma = re.match(r"^\s*(\d+)\s+Amends (section|Schedule) (\d+[A-Z]?)", l)
            if ma:   # DoJ summary format used for the 4th and 5th Amendment Acts
                k += 1
                tgt = ("s" if ma.group(2) == "section" else "sch") + ma.group(3)
                changes.append({"target": tgt, "op": "Amendment", "heading": norm_ws(l), "actSection": k,
                                "summaryOnly": True})
                continue
            if not m:
                continue
            rest = m.group(4)
            # the Constitution, or an earlier amendment Act of it; other laws (e.g. "Repeal of Act 22 of 2002") are
            # not changes to the Constitution text
            if not re.search(r"(Act ?1\s?0\s?8\s?of|Constitution|Act 200 of 1993)", rest) and "Constitution" not in rest:
                continue
            if re.search(r"Act 200 of 1993|previous Constitution", rest):
                continue
            kind = m.group(1).capitalize()
            what = m.group(2).lower()
            nums = re.findall(r"[0-9]+[A-Z]?", m.group(3))
            k += 1
            for num in nums:
                tgt = ("s" if what.startswith("section") else "sch" if what.startswith("schedule")
                       else "item" if what.startswith("item") else what) + num
                if what.startswith("item"):
                    sch = re.search(r"Schedule\s*(\d+[AB]?)", rest)
                    tgt = f"sch{sch.group(1)}" if sch else tgt
                changes.append({"target": tgt, "op": kind, "heading": norm_ws(l), "actSection": k})
        assent = re.search(r"[Aa]ssented\s+to\s+(\d{1,2}\s+\w+\s+\d{4})", t, re.I)
        c = com.get(n, {})
        out.append({
            "n": n, "title": f"Constitution {ORD[n]} Amendment Act" + (f" of {year}" if n >= 12 else f", {year}"),
            "act": f"Act {actno} of {year}" if actno else "no Act number (cited by its short title)", "year": year, "source": f"sources/text/{f}.txt",
            "assent": c.get("assent") or (assent.group(1) if assent else None),
            "commencement": c.get("commencement", []), "notes": c.get("notes", ""),
            "changes": changes,
        })
        print(f"{n:2} {len(changes):3} changes  {', '.join(sorted({x['target'] for x in changes}))[:150]}", file=sys.stderr)
    (ROOT / "data/amendments.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))

if __name__ == "__main__":
    main()
