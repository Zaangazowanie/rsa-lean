#!/usr/bin/env python3
"""Extract every cross-reference from data/provisions.json and resolve it.

Adds to each provision `refs`: [{from, to, path, raw, ok, why}]
  to   : target provision id (s36, sch6, ch2) or the same provision for "subsection (3)"
  path : the subsection path inside the target, e.g. "1.c" for section 36(1)(c); "" for the whole provision
  ok   : the target exists and, if a path is given, the target has that subsection/paragraph
External references (to the previous Constitution, to other Acts) are recorded in data/external_refs.json and
not checked: they are not part of this text.
"""
import json, re, pathlib, collections, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
P = ROOT / "data/provisions.json"

SEC = r"\d{1,3}[A-Z]?"
SUBS = r"(?:\((?:\d+[A-Z]?|[a-z]{1,2}|[ivxl]+)\))*"
EXTERNAL = re.compile(r"^[^.;]{0,40}?\bof (the )?(previous Constitution|Constitution of the Republic of South Africa, 1993|"
                      r"that Act|this Act|the [A-Z][\w ,()-]{0,80}Act\b|Act \d|the Local Government Transition Act|"
                      r"the [A-Z][a-z]+ (Amendment )?Act)")

def path_of(sub):
    labs = re.findall(r"\(([^)]+)\)", sub or "")
    return ".".join(labs)

def main():
    provs = json.loads(P.read_text())
    ids = {p["id"]: p for p in provs}
    paths = {p["id"]: {x["path"] for x in p["paras"] if x["path"]} for p in provs}
    # every prefix of a path is also addressable: 28(1) exists if 28(1)(d) exists
    for k, v in paths.items():
        for x in list(v):
            parts = x.split(".")
            for j in range(1, len(parts)):
                v.add(".".join(parts[:j]))
    chapters = {p["chapter"] for p in provs if p["kind"] == "section"}
    external = []
    allrefs = []
    for p in provs:
        refs = []
        for para in p["paras"]:
            t = para["text"]
            def add(to, path, raw, pos, rng=None):
                tail = t[pos:pos + 300]
                kind = None
                if raw.lower().startswith("subsection"):
                    pass   # "subsection (2)" always means this section
                elif re.match(r"^[^.;]{0,250}?\bof the previous Constitution", tail) or \
                        (EXTERNAL.match(tail) and not re.match(r"^[^.;]{0,40}?of the new Constitution", tail)):
                    kind = "other law"
                elif re.match(r"^[^.;]{0,120}?as (that|the) section reads in Annexure", tail):
                    kind = "Annexure B version"
                elif para["path"].startswith("annex"):
                    kind = "inside an annexure (transitional text)"
                if kind:
                    external.append({"from": p["id"], "fromPath": para["path"], "kind": kind, "raw": raw,
                                     "context": t[max(0, pos - 80):pos + 100]})
                    return
                if to.startswith("s") and to not in ids:
                    ok, why = False, "no such section"
                elif to.startswith("sch") and to not in ids:
                    ok, why = False, "no such schedule"
                elif to.startswith("ch"):
                    ok, why = int(to[2:]) in chapters, "" if int(to[2:]) in chapters else "no such chapter"
                elif path and path not in paths.get(to, set()):
                    ok, why = False, f"{to} has no ({path.replace('.', ')(')})"
                else:
                    ok, why = True, ""
                if ok and ids.get(to, {}).get("repealed"):
                    ok, why = False, "points at a repealed provision"
                r = {"from": p["id"], "fromPath": para["path"], "to": to, "path": path, "raw": raw, "ok": ok, "why": why}
                refs.append(r)
            # "section 155(6)(a) and (7)", "sections 74 and 76", "sections 76(1)(a) to (e)"
            for m in re.finditer(rf"\b[Ss]ections? ({SEC})({SUBS})((?:\s*(?:,|and|or|to)\s*(?:{SEC}{SUBS}|{SUBS[:-1]}+))*)", t):
                first, sub, more = m.group(1), m.group(2), m.group(3) or ""
                add("s" + first, path_of(sub), m.group(0), m.end())
                for mm in re.finditer(rf"(?:,|and|or|to)\s*({SEC})?({SUBS})", more):
                    if mm.group(1):
                        first, sub = mm.group(1), mm.group(2)
                        add("s" + mm.group(1), path_of(mm.group(2)), m.group(0), m.end())
                    elif mm.group(2) and sub:
                        # sibling of the first: "155(6)(a) and (7)" -> 155(7); "(1)(a) to (e)" -> (1)(e)
                        base = path_of(sub).split(".")
                        new = path_of(mm.group(2)).split(".")
                        if re.match(r"^\d", new[0]):
                            add("s" + first, ".".join(new), m.group(0), m.end())
                        else:
                            add("s" + first, ".".join(base[:-1] + new) if len(base) > 1 else ".".join(base + new),
                                m.group(0), m.end())
            # internal "subsection (3)", "subsections (1) and (2)"
            # a row of the s 37 Table ("Section 28 | Children | With respect to subsection (1)(d) ...") cites
            # subsections of the section named in its first column
            row = re.match(r"^Section (\d+) \|", t) if para.get("table") else None
            home = ("s" + row.group(1)) if row else p["id"]
            if p["kind"] == "section":
                for m in re.finditer(r"\bsubsections? ((?:\(\d+[A-Z]?\)(?:\([a-z]+\))*)(?:\s*(?:,|and|or|to)\s*\(\d+[A-Z]?\)(?:\([a-z]+\))*)*)(?! of)", t):
                    for mm in re.finditer(r"(\(\d+[A-Z]?\)(?:\([a-z]+\))*)", m.group(1)):
                        add(home, path_of(mm.group(1)), m.group(0), m.end())
            for m in re.finditer(r"\bSchedules? (\d+[AB]?)((?:\s*(?:,|and|or)\s*\d+[AB]?)*)", t):
                add("sch" + m.group(1), "", m.group(0), m.end())
                for mm in re.finditer(r"(\d+[AB]?)", m.group(2) or ""):
                    add("sch" + mm.group(1), "", m.group(0), m.end())
            for m in re.finditer(r"\bChapters? (\d{1,2})\b((?:\s*(?:,|and|or)\s*\d{1,2})*)", t):
                add("ch" + m.group(1), "", m.group(0), m.end())
                for mm in re.finditer(r"(\d{1,2})", m.group(2) or ""):
                    add("ch" + mm.group(1), "", m.group(0), m.end())
        # dedupe identical (to, path, fromPath)
        seen, out = set(), []
        for r in refs:
            k = (r["to"], r["path"], r["fromPath"])
            if k not in seen:
                seen.add(k); out.append(r)
        p["refs"] = out
        allrefs += out
    P.write_text(json.dumps(provs, indent=1, ensure_ascii=False))
    (ROOT / "data/external_refs.json").write_text(json.dumps(external, indent=1, ensure_ascii=False))
    bad = [r for r in allrefs if not r["ok"]]
    print(f"{len(allrefs)} internal references, {len(bad)} unresolved, {len(external)} external (not checked)",
          file=sys.stderr)
    for r in bad:
        print(f"  {r['from']}({r['fromPath']}) -> {r['to']} {r['path']!r}: {r['why']}  [{r['raw']}]", file=sys.stderr)

if __name__ == "__main__":
    main()
