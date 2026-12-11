#!/usr/bin/env python3
"""The words of the floor-crossing Schedules, which the 2026 print no longer carries: data/inserted.json.

Schedule 6A (national and provincial legislatures) was inserted by the Tenth Amendment (Act 2 of 2003) and repealed
by the Fourteenth (2009). Schedule 6B (Municipal Councils) was inserted as "Schedule 6A" by the Eighth Amendment
(Act 18 of 2002), lost its item 9 and became Schedule 6B under the Tenth, and was repealed by the Fifteenth (2009).

Source of the words: the Government's web copies (www.info.gov.za/documents/constitution/1996/96conssec6a.htm and
96conssec6b.htm, last modified 15 October 2004, archived 9 December 2004), saved in sources/raw-2004/. They are
checked word for word against two independent scans: the 2003 consolidation (gov.za a108-96.pdf) and the Acts as
gazetted. Where the web copy has a typing slip the scans agree on, the correction is listed in CORRECTIONS below
with its evidence, and applied.
"""
import html, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "sources" / "raw-2004"
ROMAN = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x"]

def lab(kind, i):
    return f"({'abcdefghijklmnopqrstuvwxyz'[i]})" if kind == "a" else f"({ROMAN[i]})" if kind == "i" else f"({i + 1})"

def to_lines(h):
    """HTML to lines: one per paragraph or list item, list items numbered as printed."""
    out, stack = [], []
    for tok in re.split(r"(<[^>]+>)", h):
        t = tok.lower()
        if t.startswith("<ol"):
            stack.append({"kind": None, "n": 0}); out.append("\n"); continue
        if t.startswith("</ol"):
            stack and stack.pop(); out.append("\n"); continue
        if t.startswith("<li"):
            m = re.search(r'type="?(\w)', t)
            if stack:
                st = stack[-1]
                st["kind"] = st["kind"] or (m.group(1) if m else "1")
                out.append("\n" + lab(st["kind"], st["n"]) + " "); st["n"] += 1
            continue
        if re.match(r"<(p|br|div|tr|h\d)\b", t) or t.startswith("</p"):
            out.append("\n"); continue
        if t.startswith("<b>") or t.startswith("</b>"):
            out.append("\x02"); continue
        if t.startswith("<"):
            continue
        out.append(tok)
    s = html.unescape("".join(out)).replace("\xa0", " ").replace("\t", " ")
    return [re.sub(r"\s+", " ", l).strip() for l in s.split("\n") if l.strip()]

def schedule(fname):
    raw = (RAW / fname).read_bytes().decode("cp1252", errors="replace")
    body = raw[raw.find('<a name="1"></a>') - 40: raw.rfind("[ Top ]")]
    lines = to_lines(body)
    paras = []
    for l in lines:
        if l.startswith("[") and l.endswith("]"):
            continue                      # editorial notes of the web copy
        if re.fullmatch(r"\x02[^\x02]*\x02", l) or (l.startswith("\x02") and l.count("\x02") == 2 and l.endswith("\x02")):
            paras.append({"label": "", "text": l.replace("\x02", "").strip(), "heading": True})
            continue
        l = l.replace("\x02", "").strip()
        if not l or l in ("[ Top ]",):
            continue
        if paras and not paras[-1].get("heading") and not re.match(r"^(\d+\.|\()", l):
            paras[-1]["text"] += " " + l     # a paragraph that continues after a list
        else:
            paras.append({"label": "", "text": l})
    return paras

def text_of(paras):
    return "\n".join(p["text"] for p in paras)

# Typing slips in the 2004 web copies. Each correction is the reading on which both scans agree: the Act as gazetted
# (GG 24597 for Schedule 6A; GG 23527 for Schedule 6B, then numbered 6A) and the 2003 consolidation (a108-96.pdf).
CORRECTIONS = {
    "6A": [
        ("represents not less that 10 per cent", "represents not less than 10 per cent"),
        ("whether that party participated in an election or not, it the members of subdivision leaving",
         "whether that party participated in an election or not, if the members of a subdivision leaving"),
        ("(a) a member of legislature may only once", "(a) a member of a legislature may only once"),
        ("(ii) subdivide into more than one party; and\n", "(ii) subdivide into more than one party; or\n"),
    ],
    "6B": [
        ("ceases to be a member of a Municipal Council it that councillor", "ceases to be a member of a Municipal Council if that councillor"),
        ("nominated that councillor as a member that Council.", "nominated that councillor as a member of that Council."),
        ("ceases to be member of that Council", "ceases to be a member of that Council"),
        ("Retention of Council in event of mergers", "Retention of Council membership in event of mergers"),
        ("(aa) cease to be a member of the original party", "(aa) ceases to be a member of the original party"),
        ("does not become a member of anther party", "does not become a member of another party"),
        ("councilors", "councillors"),
        ("subitem (1) 9a)", "subitem (1)(a)"),
        ("participated in a an election", "participated in an election"),
        ("leaving the original party represented not less than", "leaving the original party represent not less than"),
        ("involved in such merger of subdivision", "involved in such merger or subdivision"),
        ("in 4 (1) (a) (i) of (ii)", "in 4 (1) (a) (i) or (ii)"),
        ("acquired by that councillor, it such councillor", "acquired by that councillor, if such councillor"),
        # the page numbers this paragraph (a), restarting the list; the Act and the consolidation have (c)
        ("(bb) that it has accepted such merger; and\n(a) no party represented", "(bb) that it has accepted such merger; and\n(c) no party represented"),
        ("must be regarded and having been allocated", "must be regarded as having been allocated"),
        ("also applicable in respect or subitem (1)", "also applicable in respect of subitem (1)"),
        ("subitem (1) (a (i) or (ii)", "subitem (1) (a) (i) or (ii)"),
    ],
}

def print_style(t):
    """The 2026 print's typography: “quotes”, em dashes, and "4(1)(a)" without spaces."""
    t = re.sub(r'"([^"]*)"', "“\\1”", t)
    t = re.sub(r"\s*-\s*$", "—", t, flags=re.M)
    t = re.sub(r"\s+-\s+", "— ", t)
    t = re.sub(r"(?<=[\d)])\s+(?=\((?:[a-z]{1,3}|\d{1,2})\))", "", t)
    return t

def clean(which):
    paras = schedule("96conssec6a.htm" if which == "6A" else "96conssec6b.htm")
    lines = []
    for p in paras:
        if p["text"].startswith("Last modified") or "No. 2 of 2003]" in p["text"] or "2 of 2003.]" in p["text"]:
            continue
        lines.append(p["text"].split(" Last modified:")[0])
    t = "\n".join(lines)
    for old, new in CORRECTIONS[which]:
        assert old in t, (which, old)
        t = t.replace(old, new)
    return print_style(t)

ITEM9 = "9. This Schedule may be amended by an Act of Parliament passed in accordance with section 76(1)."

def build():
    provs = {p["id"]: p for p in json.loads((ROOT / "data" / "provisions.json").read_text())}
    today_1a = "\n".join((x["label"] + " " if x["label"] else "") + x["text"] for x in provs["sch1A"]["paras"])
    s6b = clean("6B")
    assert s6b.endswith("9. …………")
    out = {
        "_about": __doc__.strip(),
        "sch6A": {"versions": [{"n": 10, "text": clean("6A"), "src": "info.gov.za 96conssec6a.htm (2004), checked against GG 24597 and a108-96"},
                               {"n": 14, "text": "", "src": "Constitution Fourteenth Amendment Act of 2008, s 6: repealed"}]},
        "sch6B": {"note": "Numbered Schedule 6A until the Tenth Amendment renumbered it on 20 March 2003.",
                  "versions": [{"n": 8, "text": s6b[: -len("9. …………")] + ITEM9,
                                "src": "Act 18 of 2002 (Eighth Amendment), s 2, GG 23527; item 9 as gazetted"},
                               {"n": 10, "text": s6b, "src": "info.gov.za 96conssec6b.htm (2004): item 9 deleted by Act 2 of 2003, s 5"},
                               {"n": 15, "text": "", "src": "Constitution Fifteenth Amendment Act of 2008, s 5: repealed"}]},
        # Act 12 inserted Schedule 1A; Act 13 re-enacted the Eastern Cape and KwaZulu-Natal lists word for word (after
        # the Constitutional Court found their first enactment invalid, Matatiele); Act 16 changed two map references
        "sch1A": {"versions": [{"n": 12, "text": today_1a.replace("Map No. 4 in Notice 1490 of 2008", "Map No. 4 of Schedule 1 to Notice 1998 of 2005")
                                                       .replace("Map No. 5 in Notice 1490 of 2008", "Map No. 5 of Schedule 1 to Notice 1998 of 2005"),
                                "src": "Constitution Twelfth Amendment Act of 2005, s 4, GG 28364"},
                               {"n": 13, "src": "Constitution Thirteenth Amendment Act of 2007, s 1, GG 30597 (checked on the page image)",
                                "same": True},
                               {"n": 16, "text": today_1a, "src": "Constitution Sixteenth Amendment Act of 2009, s 1"}]},
    }
    v13 = out["sch1A"]["versions"]
    v13[1]["text"] = v13[0]["text"]
    (ROOT / "data" / "inserted.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print("inserted: " + ", ".join(f"{k} {len(v['versions'])} versions" for k, v in out.items() if not k.startswith("_")))

if __name__ == "__main__":
    build()
