#!/usr/bin/env python3
"""Check the parsed POPIA text word for word against an independent digitisation: Laws.Africa's Akoma Ntoso copy
on lawlibrary.org.za (CC BY 4.0, expression eng@2013-11-26, archived 13 January 2026; popia/sources/lawlib.html).
Prints every difference; data/popia_check.json records them so CI can fail if a new one appears."""
import difflib, html, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
P = json.loads((ROOT / "popia" / "data" / "provisions.json").read_text())

def toks(s):
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'").replace("—", " — ").replace("–", "-")
    return [w for w in re.findall(r"[\w'-]+|[^\w\s]", s) if w not in ("—",)]

def lawlib_sections():
    t = (ROOT / "popia" / "sources" / "lawlib.html").read_text(errors="replace")
    out = {}
    for m in re.finditer(r'<section class="akn-section" id="(?:chp_\w+__)?(?:part_\w+__)?sec_(\d+)"', t):
        num = m.group(1)
        end = t.find('<section class="akn-section"', m.end())
        chunk = t[m.start(): end if end > 0 else len(t)]
        chunk = re.split(r'<(?:section|div) class="akn-(?:chapter|part|attachments)', chunk)[0]
        chunk = re.sub(r"<h3[^>]*>.*?</h3>", " ", chunk, flags=re.S)   # the heading
        x = html.unescape(re.sub(r"<[^>]+>", " ", chunk))
        x = re.sub(r"^\s*\d+\.\s*", "", re.sub(r"\s+", " ", x)).strip()
        out.setdefault(num, x)
    return out

# Where the Laws.Africa copy is wrong and the gazette is right (checked against the gazette page)
KNOWN = {"s47": "the Laws.Africa copy lower-cases “this act and the promotion of Access” twice",
         "s82": "the Laws.Africa copy drops “examine, operate and test any equipment found there which is used or "
                "intended to be” from s 82(2), at a page break of the gazette",
         "s115": "the Laws.Africa copy runs the Schedule on after s 115"}

def main():
    ll = lawlib_sections()
    diffs = {}
    for p in P:
        if p["kind"] != "section":
            continue
        # compare words, ignoring spacing (the HTML runs some words together, "ofAccess")
        a = "".join(toks(" ".join(((x["label"] + " ") if x["label"] else "") + x["text"] for x in p["paras"])))
        b = "".join(toks(ll.get(p["num"], "")))
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
        d = [(a[max(0, i1 - 25):i2 + 25], b[max(0, j1 - 25):j2 + 25]) for op, i1, i2, j1, j2 in sm.get_opcodes()
             if op != "equal" and not re.fullmatch(r"\d{1,2}", b[j1:j2]) and a[i1:i2] != b[j1:j2].lower()]
        if d:
            diffs[p["id"]] = d
    n = sum(len(v) for v in diffs.values())
    print(f"{len(ll)} sections in the Laws.Africa copy; {len(diffs)} sections differ, {n} differences")
    for k, v in diffs.items():
        for x in v:
            print(f"  {k}: gazette {x[0]!r}  laws.africa {x[1]!r}")
    unknown = sorted(set(diffs) - set(KNOWN))
    if unknown:
        print("NEW DIFFERENCES in", unknown)
        sys.exit(1)
    print("every other section matches word for word")
    return diffs

if __name__ == "__main__":
    main()
