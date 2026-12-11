#!/usr/bin/env python3
"""Rebuild the words of every amended provision as they stood on every day since 4 February 1997.

Inputs
  data/base1996.json   the text as it took effect (tools/base1996.py, from the Government's own 1999 web copy)
  data/provisions.json today's text (the DoJ 2026 print; s 6 after the Eighteenth Amendment comes from gen_lean)
  data/threads.json    which Act changed which subsection, from the notes printed under each one
  data/amendments.json the Acts, their dates and the provisions each one changes
  data/act_steps.json  hand-checked intermediate wordings, for words one Act wrote and a later Act changed again
                       (taken from the quoted text of the Acts themselves; see that file)

Method
  Both texts are split into words and punctuation and compared word for word. Every difference is assigned to the
  Act whose note covers the subsection it falls in. A difference in a subsection no Act touched is a difference of
  print, not of law (a hyphen, a comma, a page layout); those are listed in data/print_variants.json and the 1996
  wording is written in today's typography, so that the replay below contains only the Acts' own changes.
  Applying the differences Act by Act, in the order the Acts took effect, gives one version per Act. The edits that
  turn each version into the next are written to Lean (tools/gen_lean.py), where the kernel checks that the chain
  runs from the 1996 text to today's text.

Output: data/versions.json
  {pid: {"versions": [{"n": act or 0, "date": day, "text": ptext}], "steps": [{"n", "edits": [{pos, old, new}]}],
         "runs": {path: [{"w", "by"}]}}}  plus "variants" and "unresolved".
"""
import difflib, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "data"
T = ROOT / "sources" / "text"

# Acts that change an expression "wherever it occurs": the print notes these only once, at the front
GLOBAL = [(2, "Human Rights Commission", "South African Human Rights Commission")]  # Act 65 of 1998, s 4

PIECE = re.compile(r"\w+(?:['’]\w+)*|[^\w\s]")

def key_of(p):
    if p == "•":
        return "•"
    p = p.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    return "—" if p in ("-", "–", "—", "\xad") else p

def stream(paras, kind):
    """[(key, display, space_before)] with one marker per paragraph."""
    out = []
    for i, x in enumerate(paras):
        lab = x["label"]
        text = x["text"]
        if kind != "section" and lab:
            # Schedules: the print keeps labels in the running text
            text, lab = lab + " " + text, ""
        out.append(("¶" + (lab if kind == "section" else ""), lab, i > 0))
        for w in text.split():
            for j, p in enumerate(PIECE.findall(w)):
                out.append((key_of(p), p, j == 0))
    return out

def render(toks):
    """Back to the Lean text format: one paragraph per line, "label text"."""
    lines, cur = [], None
    for k, d, sp in toks:
        if k.startswith("¶"):
            if cur is not None:
                lines.append(cur)
            cur = [d, ""]
            continue
        cur[1] += (" " if sp and cur[1] else "") + d
    if cur is not None:
        lines.append(cur)
    return "\n".join((l + " " if l else "") + t for l, t in lines)

def ptext(paras):
    return "\n".join((x["label"] + " " if x["label"] else "") + x["text"] for x in paras)

def edits_between(a, b):
    """Byte edits, applied in order, that turn string a into string b (positions in the text as it then stands)."""
    sa, sb = re.split(r"(\s+)", a), re.split(r"(\s+)", b)
    sm = difflib.SequenceMatcher(None, sa, sb, autojunk=False)
    out, shift = [], 0
    pos_a = [0]
    for s in sa:
        pos_a.append(pos_a[-1] + len(s.encode()))
    groups = [g for g in sm.get_opcodes() if g[0] != "equal"]
    # merge hunks that are only one separator apart, so each edit reads as a phrase
    merged = []
    for g in groups:
        if merged and g[1] - merged[-1][2] <= 1:
            merged[-1] = ("replace", merged[-1][1], g[2], merged[-1][3], g[4])
        else:
            merged.append(g)
    for op, i1, i2, j1, j2 in merged:
        old, new = "".join(sa[i1:i2]), "".join(sb[j1:j2])
        out.append({"pos": pos_a[i1] + shift, "old": old, "new": new})
        shift += len(new.encode()) - len(old.encode())
    t = a.encode()
    for e in out:
        assert t[e["pos"]:e["pos"] + len(e["old"].encode())] == e["old"].encode()
        t = t[:e["pos"]] + e["new"].encode() + t[e["pos"] + len(e["old"].encode()):]
    assert t.decode() == b
    return out

def strip_trailing_heading(paras, heads):
    """The 1999 pages sometimes run the next heading on after a section's last words ("... took effect. Provincial
    Legislatures"). Drop a known heading from the end of the last paragraph."""
    if not paras:
        return paras
    last = paras[-1]["text"]
    for h in sorted(heads, key=len, reverse=True):
        if last.endswith(" " + h) and len(last) > len(h) + 2:
            return paras[:-1] + [{"label": paras[-1]["label"], "text": last[: -len(h) - 1]}]
    return paras

def authorship(vs, paras):
    """{paragraph index: [{w, by}]}: each word of the last version, and the Act whose step put it there."""
    def words(t):
        return [(li, w) for li, line in enumerate(t.split("\n")) for w in line.split()]
    cur = [(li, w, 0) for li, w in words(vs[0]["text"])]
    for v in vs[1:]:
        nxt = words(v["text"])
        sm = difflib.SequenceMatcher(None, [w for _, w, _ in cur], [w for _, w in nxt], autojunk=False)
        new = []
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op == "equal":
                new += [(nxt[j][0], nxt[j][1], cur[i][2]) for i, j in zip(range(i1, i2), range(j1, j2))]
            else:
                new += [(nxt[j][0], nxt[j][1], v["n"]) for j in range(j1, j2)]
        cur = new
    runs = {}
    for li, w, by in cur:
        lab = paras[li]["label"] if li < len(paras) else ""
        if not re.search(r"\w", w) or (lab and w == lab and not runs.get(str(li))):
            continue
        rl = runs.setdefault(str(li), [])
        if rl and rl[-1]["by"] == by:
            rl[-1]["w"] += 1
        else:
            rl.append({"w": 1, "by": by})
    return runs

def act_words(n, fname):
    try:
        t = (T / f"{fname}.txt").read_text(errors="replace")
    except FileNotFoundError:
        return set()
    return {w.lower() for w in re.findall(r"[A-Za-z]{3,}", t)}

def main():
    base = json.loads((D / "base1996.json").read_text())
    provs = json.loads((D / "provisions.json").read_text())
    threads = json.loads((D / "threads.json").read_text())
    amends = json.loads((D / "amendments.json").read_text())
    e18 = json.loads((D / "eighteenth.json").read_text())
    steps_hand = json.loads((D / "act_steps.json").read_text()) if (D / "act_steps.json").exists() else {}
    DATE = {a["n"]: a["date"] for a in threads["amendments"]}
    SRC = {a["n"]: pathlib.Path(a["source"]).stem for a in amends}
    WORDS = {n: act_words(n, f) for n, f in SRC.items()}
    th = {p["id"]: p for p in threads["provisions"]}
    by_target = {}
    for a in amends:
        for c in a["changes"]:
            by_target.setdefault(c["target"], set()).add(a["n"])

    heads = {p["heading"] for p in provs} | {p["chapterTitle"] for p in provs} | {p.get("part") or "" for p in provs}
    heads = {h for h in heads if h and len(h) > 3}
    out, variants, unresolved = {}, [], []
    for p in provs:
        pid = p["id"]
        acts_here = sorted(by_target.get(pid, set()) - {18}, key=lambda n: (DATE[n] or "9999", n))
        if pid not in base:
            continue  # inserted by an Act (Schedule 1A, s 230A, Schedules 6A and 6B): no 1996 text
        kind = p["kind"]
        bparas = strip_trailing_heading(base[pid], heads)
        A = stream(bparas, kind)
        today_paras = p["paras"]
        printed = ptext(today_paras)
        # the law as enacted: today's print with its slips put right (data/act_steps.json "slips")
        slips = steps_hand.get("slips", {}).get(pid, [])
        law = printed
        for sl in slips:
            for old_s, new_s in sl["edits"]:
                assert law.count(new_s) == 1, (pid, new_s)
                law = law.replace(new_s, old_s)
        law_paras = [dict(x) for x in today_paras]
        if slips:
            lines = law.split("\n")
            assert len(lines) == len(law_paras), pid
            for x, line in zip(law_paras, lines):
                x["text"] = line[len(x["label"]) + 1:] if x["label"] else line
        B = stream(law_paras, kind)
        assert render(B) == law, pid
        hand = steps_hand.get("provisions", {}).get(pid)
        hand_idx = set()
        if hand:
            for spec in hand["paths"]:
                path, _, occ = spec.partition("#")
                hits = [i for i, x in enumerate(today_paras) if x["path"] == path or (path and x["path"].startswith(path + "."))
                        or (path == "*")]
                if occ:
                    same = [i for i, x in enumerate(today_paras) if x["path"] == path]
                    hits = [same[int(occ) - 1]] + [i for i in hits if today_paras[i]["path"].startswith(path + ".")]
                hand_idx.update(hits)
        # which today-paragraph each token of B is in, and which Acts the print says changed it
        para_of, k = [], -1
        for t in B:
            if t[0].startswith("¶"):
                k += 1
            para_of.append(k)
        tp = th[pid]
        # an Act noted against the provision as a whole ("Schedule 6 amended by ...") covers any subsection, unless the
        # print also notes exactly which subsections it changed
        para_acts = {h["n"] for q in tp["paras"] for r in q["runs"] for h in r.get("history", [])} | \
                    {r["by"] for q in tp["paras"] for r in q["runs"] if r["by"]}
        prov_acts = {h["n"] for h in tp.get("touched", [])} - para_acts
        def acts_for(pi):
            q = tp["paras"][pi] if pi < len(tp["paras"]) else None
            got = set(prov_acts)
            if q:
                for r in q["runs"]:
                    for h in r.get("history", []):
                        got.add(h["n"])
                    if r["by"]:
                        got.add(r["by"])
            return got - {18}
        sm = difflib.SequenceMatcher(None, [x[0] for x in A], [x[0] for x in B], autojunk=False)
        hunks = []
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op == "equal":
                hunks.append({"eq": True, "a": (i1, i2), "b": (j1, j2)})
                continue
            pis = {para_of[j] for j in range(j1, j2)} or {para_of[min(j1, len(B) - 1)]}
            if j1 == j2 and j1 > 0:
                pis.add(para_of[j1 - 1])
            if pis & hand_idx:
                hunks.append({"eq": False, "a": (i1, i2), "b": (j1, j2), "act": "hand",
                              "old": " ".join(x[1] for x in A[i1:i2]), "new": " ".join(x[1] for x in B[j1:j2]),
                              "paths": sorted(tp["paras"][pi]["path"] for pi in pis if pi < len(tp["paras"]))})
                continue
            cands = set().union(*[acts_for(pi) for pi in pis])
            if not cands and acts_here and not tp["paras"]:
                cands = set(acts_here)
            olds = " ".join(x[1] for x in A[i1:i2])
            news = " ".join(x[1] for x in B[j1:j2])
            h = {"eq": False, "a": (i1, i2), "b": (j1, j2), "old": olds, "new": news,
                 "paths": sorted(tp["paras"][pi]["path"] for pi in pis if pi < len(tp["paras"]))}
            if not cands:
                for n, g_old, g_new in GLOBAL:
                    ctx = " ".join(x[1] for x in B[max(0, j1 - 8):j2 + 8])
                    extra = g_new.replace(g_old, "").split()
                    if g_new in ctx and not olds.strip() and set(news.split()) <= set(g_new.split()) and \
                            all(w in news.split() for w in extra):
                        cands = {n}
                        h["global"] = True
            # layout, not law: in a Schedule any difference that leaves the letters alone (labels, bullets, dashes);
            # in a section only dashes, brackets and spacing (a comma or a semicolon an Act changes is law)
            letters = (lambda x: re.sub(r"[^A-Za-z0-9]", "", x)) if kind != "section" else \
                      (lambda x: re.sub(r"[^A-Za-z0-9,;:.]", "", x))
            heading_only = kind != "section" and all(tp["paras"][pi]["path"] == "" for pi in pis if pi < len(tp["paras"])) \
                and not olds.strip()
            if not cands or not re.sub(r"[•\s]", "", olds + news) or letters(olds) == letters(news) or heading_only:
                # no Act touched this subsection, or only bullets differ: print, not law
                h["act"] = None
                variants.append({"pid": pid, "old": olds, "new": news, "paths": h["paths"]})
            elif len(cands) == 1:
                h["act"] = next(iter(cands))
            else:
                # the Act whose own text quotes these words
                ws = {w.lower() for w in re.findall(r"[A-Za-z]{3,}", news or olds)}
                score = {n: len(ws & WORDS.get(n, set())) / max(1, len(ws)) for n in cands}
                best = sorted(cands, key=lambda n: -score[n])
                if len(best) > 1 and score[best[0]] == score[best[1]]:
                    # equally quoted: the later Act wrote today's words
                    best = sorted(cands, key=lambda n: DATE[n] or "9999", reverse=True)
                    unresolved.append({"pid": pid, "old": olds, "new": news, "candidates": sorted(cands),
                                       "chose": best[0], "paths": h["paths"]})
                h["act"] = best[0]
            hunks.append(h)
        # versions: 1996 wording in today's typography, then one per Act in the order they took effect
        hsteps = hand["steps"] if hand else []
        whole = {st["n"] for st in hsteps if st.get("to_today")}
        def version(upto):
            toks = []
            hand_new = bool(whole & upto)
            for h in hunks:
                if h["eq"] or h["act"] is None or (h["act"] in upto) or (h["act"] == "hand" and hand_new):
                    toks.extend(B[h["b"][0]:h["b"][1]])
                else:
                    toks.extend(A[h["a"][0]:h["a"][1]])
            text = render(toks)
            if not hand_new:
                for st in hsteps:
                    if st["n"] in upto:
                        for old_s, new_s in st.get("edits", []):
                            if text.count(old_s) != 1:
                                raise SystemExit(f"{pid}: the step for Act {st['n']} expects these words "
                                                 f"{text.count(old_s)} times, not once:\n{old_s}\n--- in ---\n{text}")
                            text = text.replace(old_s, new_s)
            return text
        used = {h["act"] for h in hunks if not h["eq"] and h["act"] not in (None, "hand")} | {st["n"] for st in hsteps}
        order = sorted(used, key=lambda n: (DATE[n] or "9999", n))
        silent = [n for n in acts_here if n not in order]
        vs, done = [{"n": 0, "date": "1997-02-04", "text": version(set())}], set()
        for n in order:
            done.add(n)
            vs.append({"n": n, "date": DATE[n], "text": version(done)})
        assert vs[-1]["text"] == law, (pid, vs[-1]["text"], law)
        steps = [{"n": vs[i + 1]["n"], "edits": edits_between(vs[i]["text"], vs[i + 1]["text"])} for i in range(len(vs) - 1)]
        if pid == "s6":
            vs.append({"n": 18, "date": DATE[18], "text": e18["after"]})
            steps.append({"n": 18, "edits": e18["edits"]})
        slip = {"print": printed, "edits": edits_between(law, printed), "notes": [x["note"] for x in slips]} if slips else None
        # who wrote each word of today's text: follow every word through the chain of versions
        runs = authorship(vs, law_paras)
        if len(vs) > 1 or silent or slip:
            out[pid] = {"versions": vs, "steps": steps, "runs": runs, "silent": silent, "slip": slip,
                        "hunks": [{k: v for k, v in h.items() if k not in ("a", "b", "eq")} for h in hunks if not h["eq"]]}
    # provisions an Act inserted (Schedules 1A, 6A and 6B): their words from the Acts (tools/inserted.py)
    ins = json.loads((D / "inserted.json").read_text()) if (D / "inserted.json").exists() else {}
    for pid, spec in ins.items():
        if pid.startswith("_"):
            continue
        p = next(x for x in provs if x["id"] == pid)
        today = ptext(p["paras"])
        vs = [{"n": v["n"], "date": DATE[v["n"]], "text": v["text"], "src": v["src"]} for v in spec["versions"]]
        assert vs[-1]["text"] == today, pid
        steps = [{"n": vs[0]["n"], "edits": edits_between("", vs[0]["text"])}] + \
                [{"n": vs[i + 1]["n"], "edits": edits_between(vs[i]["text"], vs[i + 1]["text"])} for i in range(len(vs) - 1)]
        lines = vs[-1]["text"].split("\n") if vs[-1]["text"] else []
        out[pid] = {"versions": vs, "steps": steps, "inserted": True, "note": spec.get("note"),
                    "runs": authorship(vs, [{"label": "", "text": l} for l in lines]) if lines else {},
                    "silent": [], "slip": None, "hunks": []}
    res = {"provisions": out, "variants": variants, "unresolved": unresolved}
    (D / "versions.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print(f"{len(out)} amended provisions rebuilt; {sum(len(v['steps']) for v in out.values())} steps; "
          f"{len(variants)} print variants; {len(unresolved)} unresolved; "
          f"silent (Act changed it but no words differ end to end): "
          f"{ {k: v['silent'] for k, v in out.items() if v['silent']} }")

if __name__ == "__main__":
    main()
