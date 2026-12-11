#!/usr/bin/env python3
"""Who wrote each word: data/threads.json for the Explore view.

For every paragraph of every provision we record runs of words and who wrote them:
  by = 0 for the Constitution as adopted, or n for the n-th Amendment Act;
  exact = true when we know the very words (a whole paragraph inserted or substituted, or an exact edit);
          false when an Act "amended" the paragraph and we have not yet separated its words from the older ones.
  from / to = the days the words entered and left the text (None = since 4 Feb 1997 / still there).

Sources, in order of precedence:
  1. exact edits we replay in Lean (the Eighteenth Amendment on s 6);
  2. the official notes printed under each changed subsection in the DoJ 2026 edition
     ("[Sub-s. (3) substituted by s. 2 of the Constitution Tenth Amendment Act of 2003 and by ...]");
  3. the changes each amendment Act lists in its own section headings (data/amendments.json), for any change
     the print does not note.
Words that left the text (s 155(6A), Schedules 6A and 6B, s 6(5)(a)(iii)) are counted from the Acts that wrote them.
"""
import json, re, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "data"
T = ROOT / "sources/text"
ORD = {w: i for i, w in enumerate(["", "First", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh", "Eighth",
                                    "Ninth", "Tenth", "Eleventh", "Twelfth", "Thirteenth", "Fourteenth", "Fifteenth",
                                    "Sixteenth", "Seventeenth", "Eighteenth"])}
ORD["Fifteen"] = 15
ORDS = {v: k for k, v in ORD.items() if k and k != "Fifteen"}
OPS = {"amended": "amended", "substituted": "substituted", "inserted": "inserted", "added": "added",
       "deleted": "deleted", "repealed": "repealed", "renumbered": "renumbered", "omitted": "deleted"}

provs = json.loads((D / "provisions.json").read_text())
amends = json.loads((D / "amendments.json").read_text())
e18 = json.loads((D / "eighteenth.json").read_text())

def main_date(a):
    cs = a.get("commencement", [])
    m = next((c for c in cs if re.match(r"(whole|rest)", c.get("scope", ""))), cs[0] if cs else None)
    return m["date"] if m else None

DATE = {a["n"]: main_date(a) for a in amends}

def words(s):
    return len(re.findall(r"\S+", s))

def parse_note(text, after):
    """'[Sub-s. (3) substituted by s. 2 of the Constitution Tenth Amendment Act of 2003 and by ...]'
    -> (paths: list of paths, '' for the whole provision, or None if not a text change; [(op, n), ...])"""
    t = re.sub(r"\s+", " ", text.strip("[]. "))
    m = re.match(r"^(S\.|Sub-s\.?|Sub-ss\.?|Paras?\.?|Pars?\.?|Subparas?\.?|Sub ?items?|Items?|Schedule \w+|Heading|Words?|"
                 r"Demarcation|Reference)\s*((?:\(\w+\)|\s*(?:and|,)\s*)*)", t)
    if not m:
        return None, []
    kind, labs = m.group(1), re.findall(r"\(([^)]+)\)", m.group(2))
    if kind.startswith("Heading"):
        return None, []
    sub = after.split(".")[0] if after and re.match(r"^\d", after) else ""
    item = re.match(r"^(.*item\d+[A-Z]?)", after or "")
    if kind.startswith("S.") or kind.startswith("Schedule") or kind in ("Demarcation", "Reference"):
        paths = [""]
    elif item:
        # in a Schedule the print lays out each item as one paragraph
        paths = [item.group(1)]
    elif kind.startswith("Sub-s"):
        # "Sub-s (c) and (e)" in a section without subsections names paragraphs
        paths = labs or [""]
    elif kind.startswith("Par") or kind.startswith("Subpar"):
        paths = [".".join(([sub] if sub else []) + [l]) for l in labs] or [""]
        if kind.startswith("Subpar") and after and labs:
            stem = ".".join(after.split(".")[:-1]) if len(after.split(".")) > 2 else after
            paths = [stem + "." + l for l in labs]
    else:
        paths = [""]
    events, op = [], None
    for seg in re.finditer(r"(?:(amended|substituted|inserted|added|deleted|repealed|renumbered|omitted)\s+)?by s\.\s*[\w()]+(?:\s*\(\w+\))*\s+"
                           r"(?:of\s+)?(?:the\s+)?Constitution\s+(\w+)\s+Amendment\s+Act", t):
        op = seg.group(1) or op
        n = ORD.get(seg.group(2))
        if n and op:
            events.append((OPS[op], n))
    if not events:
        mm = re.search(r"(amended|substituted|inserted|added|deleted|repealed|omitted)\s+by the Constitution\s+(\w+)\s+Amendment", t)
        if mm and ORD.get(mm.group(2)):
            events.append((OPS[mm.group(1)], ORD[mm.group(2)]))
    return paths, events

def quoted_after(fname, anchor):
    """Words of the text an Act inserts: the quotation that follows `anchor`."""
    t = (T / f"{fname}.txt").read_text(errors="replace")
    i = t.find(anchor)
    if i < 0:
        return 0
    j = t.find("“", i)
    k = t.find("”.", j)
    block = t[j:k]
    # drop running heads and line numbers of the gazette
    block = "\n".join(l for l in block.split("\n") if not re.search(r"GOVERNMENT GAZETTE|Act No\.|No\. \d{4,}", l))
    block = re.sub(r"\s\d{1,2}\s*$", "", block, flags=re.M)
    # count only real words: scan noise such as ".. r..:." is not text
    return len([w for w in re.findall(r"\S+", block) if re.search(r"[A-Za-z]{2}|^\(\w+\)$", w)])

def block(paras, path, at):
    """The paragraphs a note covers: those on `path` (and below it). When a path occurs twice (Schedule 3 numbers
    its items afresh in Part B), take the run that ends at the paragraph the note follows."""
    hits = [i for i, q in enumerate(paras) if path == "" or q["path"] == path or q["path"].startswith(path + ".")]
    if path == "" or at is None or len([i for i in hits if paras[i]["path"] == path]) < 2:
        return [paras[i] for i in hits]
    run, out = [], []
    for i in hits:
        if run and i != run[-1] + 1:
            out.append(run); run = []
        run.append(i)
    out.append(run)
    best = min(out, key=lambda r: (0 if r[0] <= at <= r[-1] + 1 else 1, abs(r[-1] - at)))
    return [paras[i] for i in best]

def build():
    out_provs = []
    known = {}  # (pid, n) -> covered by a note
    for p in provs:
        paras = []
        for x in p["paras"]:
            paras.append({"path": x["path"], "label": x["label"], "runs": [{"w": words(x["text"]), "by": 0, "exact": True}]})
        # notes in the print
        def is_del(note):
            return bool(re.search(r"\b(omitted|deleted|repealed)\b", note["text"])) and not note["text"].startswith("[S")
        for note in sorted(p["notes"], key=is_del):
            paths, events = parse_note(note["text"], note.get("after", ""))
            if paths is None or not events:
                continue
            for op, n in events:
                known[(p["id"], n)] = True
            for path in paths:
                last = [ev for ev in events if ev[0] not in ("deleted", "repealed")]
                dels = [ev for ev in events if ev[0] in ("deleted", "repealed")]
                if dels and path:
                    # a subsection or paragraph that was taken out; the print keeps a "......" placeholder
                    for q in block(paras, path, note.get("at")):
                        if q["path"] == path:
                            hist = q["runs"][0].get("history", []) + [{"op": o, "n": k} for o, k in events]
                            dn = dels[-1][1]
                            before = [h for h in hist if h["op"] not in ("deleted", "repealed") and h["n"] < dn]
                            prior = before[-1]["n"] if before else 0
                            ins = [h for h in hist if h["op"] in ("inserted", "added")]
                            q["runs"] = [{"w": max(1, q["runs"][0]["w"]), "by": prior, "exact": True,
                                          "from": DATE[ins[0]["n"]] if ins else None, "to": DATE[dn],
                                          "history": [h for h in hist if h["n"] < dn or h["op"] in ("deleted", "repealed")]}]
                            q["gone"] = f"taken out by the {ORDS[dels[-1][1]]} Amendment"
                    continue
                if not last:
                    continue
                op, n = last[-1]
                if path == "" and op == "amended":
                    # "S. 47 amended by ...": somewhere in the provision, words not identified; mark the provision, not
                    # every paragraph in it
                    for _, k in events:
                        if not any(x["n"] == k for x in p.get("_touched", [])):
                            p.setdefault("_touched", []).append({"n": k, "op": "amended"})
                    continue
                targets = block(paras, path, note.get("at"))
                for q in targets:
                    exact = op in ("substituted", "inserted", "added")
                    frm = DATE[n] if op in ("inserted", "added") and n == events[0][1] else None
                    if op in ("inserted", "added"):
                        frm = DATE[events[0][1]]
                    q["runs"] = [{"w": sum(r["w"] for r in q["runs"]), "by": n, "exact": exact, "from": frm,
                                  "history": [{"op": o, "n": k} for o, k in events]}]
        out_provs.append({"id": p["id"], "kind": p["kind"], "num": p["num"], "heading": p["heading"],
                          "chapter": p["chapter"], "chapterTitle": p["chapterTitle"], "repealed": p["repealed"],
                          "paras": paras, **({"touched": p.pop("_touched")} if p.get("_touched") else {})})
    byid = {p["id"]: p for p in out_provs}

    # changes an Act makes that the print does not note: the provision is marked as amended in part
    for a in amends:
        for c in a["changes"]:
            if (c["target"], a["n"]) in known or c["target"] not in byid or a["n"] == 18:
                continue
            p = byid[c["target"]]
            if p["repealed"]:
                continue
            if c["op"] in ("Substitution",) and not any(r["by"] for q in p["paras"] for r in q["runs"]):
                for q in p["paras"]:
                    q["runs"] = [{"w": sum(r["w"] for r in q["runs"]), "by": a["n"], "exact": True,
                                  "history": [{"op": "substituted", "n": a["n"]}]}]
            else:
                p.setdefault("touched", []).append({"n": a["n"], "op": c["op"].lower()})

    # the Eighteenth Amendment, word for word
    s6 = byid["s6"]
    for q in s6["paras"]:
        if q["path"] == "1":
            # "... Afrikaans, South African Sign Language, English ..."
            pre = words("The official languages of the Republic are Sepedi, Sesotho, Setswana, siSwati, Tshivenda, "
                        "Xitsonga, Afrikaans,")
            q["runs"] = [{"w": pre, "by": 0, "exact": True},
                         {"w": 4, "by": 18, "exact": True, "from": DATE[18]},
                         {"w": words("English, isiNdebele, isiXhosa and isiZulu."), "by": 0, "exact": True}]
        if q["path"] == "5.a.i":
            q["runs"] = [{"w": 3, "by": 0, "exact": True}, {"w": 1, "by": 18, "exact": True, "from": DATE[18]}]
    # s 6(5)(a)(iii), removed by the Eighteenth
    i = next(k for k, q in enumerate(s6["paras"]) if q["path"] == "5.a.ii")
    s6["paras"].insert(i + 1, {"path": "5.a.iii", "label": "(iii)", "gone": "sign language; and",
                               "runs": [{"w": 3, "by": 0, "exact": True, "to": DATE[18]}]})

    # words that have left the text
    s155 = byid["s155"]
    for q in s155["paras"]:
        if q["path"] == "6A":
            q["runs"] = [{"w": quoted_after("1998-087", "1. Section 155 of the Constitution"), "by": 3, "exact": True,
                          "from": DATE[3], "to": DATE[12]}]
            q["gone"] = "inserted by the Third Amendment, deleted by the Twelfth"
    for sid, fname, anchor, by, frm, to, what in [
        ("sch6B", "const8th-2002gg", "Insertion of Schedule 6A", 8, DATE[8], DATE[15],
         "Floor-crossing in municipal councils. Inserted by the Eighth Amendment (as Schedule 6A), renumbered 6B by "
         "the Tenth, repealed by the Fifteenth."),
        ("sch6A", "const10th-2003gg", "Insertion of Schedule 6A", 10, DATE[10], DATE[14],
         "Floor-crossing in Parliament and the provincial legislatures. Inserted by the Tenth Amendment, repealed by "
         "the Fourteenth."),
    ]:
        w = quoted_after(fname, anchor)
        p = byid[sid]
        p["paras"] = [{"path": "", "label": "", "gone": what, "runs": [{"w": w, "by": by, "exact": True,
                                                                         "from": frm, "to": to}]}]

    for p in out_provs:
        for q in p["paras"]:
            for r in q["runs"]:
                for h in r.get("history", []):
                    h["date"] = DATE[h["n"]]
    total = sum(r["w"] for p in out_provs for q in p["paras"] for r in q["runs"] if not r.get("to"))
    eras = [
        {"label": "1996", "from": 0, "to": 0},
        {"label": "1997–99 · Amendments 1 to 5", "from": 1, "to": 5},
        {"label": "2001–03 · 6 to 11, floor-crossing", "from": 6, "to": 11},
        {"label": "2005–09 · 12 to 16, boundaries and the end of floor-crossing", "from": 12, "to": 16},
        {"label": "2013 · 17, the judiciary", "from": 17, "to": 17},
        {"label": "2026 · 18, Sign Language", "from": 18, "to": 18},
    ]
    am = []
    for a in amends:
        txt = (ROOT / a["source"]).read_text(errors="replace")
        m = re.search(r"To amend the Constitution(.*?)(?:\n\s*\n\s*\n|BE IT ENACTED|B\s+E IT ENACTED)", txt, re.S)
        long = re.sub(r"\s+", " ", ("To amend the Constitution" + m.group(1)) if m else "").strip()
        long = re.sub(r"\s\d{1,2}(?=\s)", "", long)
        long = long.split(" ACT ")[0].split("(English text")[0].strip()
        for a_, b_ in [("Repubiic", "Republic"), ("Constitutionof", "Constitution of"), ("Republicof", "Republic of"),
                       ("so as- to", "so as to"), ("theallocation", "the allocation"), ("introduction,only", "introduction, only"),
                       ("1996,so", "1996, so"), ("ﬁ", "fi"), ("• ", "")]:
            long = long.replace(a_, b_)
        wchanged = sum(r["w"] for p in out_provs for q in p["paras"] for r in q["runs"] if r["by"] == a["n"])
        lt = json.loads((D / "longtitles.json").read_text())[str(a["n"])]
        am.append({"n": a["n"], "title": a["title"], "date": DATE[a["n"]], "assent": a["assent"],
                   "longTitle": lt["longTitle"], "caption": lt["caption"], "words": wchanged,
                   "targets": sorted({c["target"] for c in a["changes"]})})
    out = {"total": total, "commenced": "1997-02-04", "eras": eras, "amendments": am, "provisions": out_provs}
    (D / "threads.json").write_text(json.dumps(out, ensure_ascii=False))
    exact = sum(r["w"] for p in out_provs for q in p["paras"] for r in q["runs"] if r["by"] and r["exact"])
    partial = sum(r["w"] for p in out_provs for q in p["paras"] for r in q["runs"] if r["by"] and not r["exact"])
    print(f"{total} words today; {exact} attributed exactly to an amendment, {partial} in paragraphs amended in part; "
          f"{sum(1 for p in out_provs if p.get('touched'))} provisions touched without a note")
    for a in am:
        print(f"  {a['n']:2} {a['date']} {a['words']:5} words  {a['longTitle'][:110]}")

if __name__ == "__main__":
    build()
