#!/usr/bin/env python3
"""Cross-references in POPIA: every "section 11(1)(a)", "sections 9 to 12", "subsection (2)", "paragraph (b)" and
"Chapter 3" in the text, resolved against the Act. A reference followed by "of the Promotion of Access to Information
Act", "of the Constitution" or another Act's name is external and only listed. Adds "refs" to popia/data/provisions.json.
"""
import json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
F = ROOT / "popia" / "data" / "provisions.json"

EXTERNAL = re.compile(r"^\s*(?:\([^)]*\)\s*)*(?:,?\s*(?:and|or|to)\s+\(?[\w()]+\)?\s*)*,?\s*(of|in)\s+(the\s+)?"
                      r"(Promotion of Access|Constitution|[A-Z][\w’']+( [A-Z][\w’']+)* Act|Act No|that Act|the said Act|"
                      r"previous|National|Electronic|Public|Criminal|Magistrates|Banks|Financial|Companies)")
NUM = r"\d{1,3}[A-Z]?"
LABS = r"(?:\((?:\d+[A-Z]?|[a-z]{1,2}|[ivxl]+)\))*"

def paths_of(p):
    s = set()
    for x in p["paras"]:
        if x["path"] and not x["path"].startswith("def:"):
            parts = x["path"].split(".")
            for j in range(1, len(parts) + 1):
                s.add(".".join(parts[:j]))
    return s

def labs(t):
    return ".".join(re.findall(r"\(([^)]+)\)", t))

def main():
    P = json.loads(F.read_text())
    byid = {p["id"]: p for p in P}
    paths = {p["id"]: paths_of(p) for p in P}
    total = bad = ext = 0
    for p in P:
        refs = []
        if p["id"] == "sch":
            # the Schedule quotes amendments to other Acts: its references are theirs, not POPIA's
            p["refs"] = []
            continue
        for x in p["paras"]:
            t = x["text"]
            here_sub = x["path"].split(".")[0] if x["path"] and re.match(r"^\d", x["path"]) else ""
            # sections, singly or in lists and ranges: "sections 11(3) and (4), 12, 15 and 18", "sections 9 to 12"
            for m in re.finditer(rf"\bsections?\s+({NUM}{LABS}(?:\s*(?:,|and|or|to)\s*(?:{NUM}{LABS}|{LABS[:-1]}+))*)", t):
                if p["id"] == "sch":
                    break
                rest = t[m.end():m.end() + 90]
                is_ext = bool(EXTERNAL.match(rest))
                items, last_sec = [], None
                for it in re.finditer(rf"(to\s+)?({NUM})?({LABS})", m.group(1)):
                    rng, num, lb = it.group(1), it.group(2), it.group(3)
                    if not num and not lb:
                        continue
                    if num:
                        if rng and last_sec and re.fullmatch(r"\d+", last_sec) and re.fullmatch(r"\d+", num):
                            for k in range(int(last_sec) + 1, int(num) + 1):
                                items.append((str(k), "", m.group(0)))   # "sections 9 to 12": each is quoted by the range
                        else:
                            items.append((num, labs(lb), it.group(0).strip()))
                        last_sec = num
                    elif last_sec:
                        # "(3)(a) to (d)", "11(3) and (4)": a bare label replaces the deepest labels of the one before
                        prev = items[-1][1].split(".") if items and items[-1][1] else []
                        new = labs(lb).split(".")
                        keep = prev[:max(0, len(prev) - len(new))]
                        items.append((last_sec, ".".join(keep + new), it.group(0).strip()))
                for num, path, raw in items:
                    total += 1
                    r = {"fromPath": x["path"], "to": "s" + num, "path": path, "raw": m.group(0) if len(items) == 1 else raw}
                    if is_ext:
                        r.update(ok=None, why="another Act"); ext += 1
                    elif r["to"] not in byid:
                        r.update(ok=False, why=f"no section {num}")
                    elif path and path not in paths[r["to"]]:
                        r.update(ok=False, why=f"s {num} has no ({path.replace('.', ')(')})")
                    else:
                        r.update(ok=True, why="")
                    if r["ok"] is False:
                        bad += 1
                    refs.append(r)
            # "subsection (2)" and "paragraph (b)" without a section: this section
            for m in re.finditer(rf"\b(sub)?(sections?|paragraphs?)\s+({LABS[:-1]}+)", t):
                if m.group(2).startswith("section") and not m.group(1):
                    continue
                pre = t[max(0, m.start() - 12):m.start()]
                if re.search(r"section\s+\d", t[m.start():m.end()]) or re.search(rf"\d{LABS}\s*$", pre):
                    continue
                rest = t[m.end():m.end() + 90]
                if EXTERNAL.match(rest) or re.match(r"\s*of\s+(that|this)\s+section", rest) and False:
                    continue
                if re.match(r"\s*of\s+section", rest):
                    continue            # "paragraph (a) of section 11": counted with the section
                lb = labs(m.group(3))
                path = lb if m.group(1) or not here_sub else here_sub + "." + lb
                if not m.group(1) and lb and re.match(r"^\d", lb):
                    path = lb
                total += 1
                ok = path in paths[p["id"]] or p["id"] == "sch"
                r = {"fromPath": x["path"], "to": p["id"], "path": path, "raw": m.group(0), "ok": ok,
                     "why": "" if ok else f"{p['id']} has no ({path.replace('.', ')(')})"}
                if not ok:
                    bad += 1
                refs.append(r)
            for m in re.finditer(r"\bChapter\s+(\d{1,2})\b", t):
                rest = t[m.end():m.end() + 60]
                if EXTERNAL.match(rest):
                    continue
                total += 1
                n = int(m.group(1))
                ok = any(q["chapter"] == n for q in P if q["kind"] == "section")
                refs.append({"fromPath": x["path"], "to": f"ch{n}", "path": "", "raw": m.group(0), "ok": ok,
                             "why": "" if ok else f"no Chapter {n}"})
                bad += 0 if ok else 1
        p["refs"] = refs
    F.write_text(json.dumps(P, indent=1, ensure_ascii=False))
    print(f"{total} references: {total - bad - ext} resolve, {bad} do not, {ext} to other Acts")
    for p in P:
        for r in p["refs"]:
            if r["ok"] is False:
                print(f"  {p['id']}({r['fromPath']}) -> {r['to']} {r['path']!r}: {r['why']}  [{r['raw']}]")

if __name__ == "__main__":
    main()
