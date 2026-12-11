#!/usr/bin/env python3
"""The Constitution as it took effect on 4 February 1997: data/base1996.json.

Source: the Government of South Africa's own web copy (www.gov.za/constitution/1996/96cons*.htm), as captured by
the Internet Archive in October 1999 to November 1999 (one page in 2000). Those pages carry the text as adopted on
8 May 1996 and amended on 11 October 1996, without any later Amendment Act: for example Schedule 6 item 22 has no
subitem (2), which the First Amendment (Act 35 of 1997) added. tools/rebuild.py checks this, section by section,
against the 2026 print: every provision no Act has touched must read the same, word for word.

Output: {provision id: [{label, text}]}. The pages render paragraph letters as HTML list items, so those labels
are restored from the list type; tools/rebuild.py checks every label against the 2026 print.
"""
import html, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "sources" / "raw-1996"

ROMAN = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv", "xvi", "xvii",
         "xviii", "xix", "xx", "xxi", "xxii", "xxiii", "xxiv", "xxv"]

def label(kind, i):
    if kind == "a":
        return "(" + "abcdefghijklmnopqrstuvwxyz"[i] + ")" if i < 26 else f"(a{i})"
    if kind == "i":
        return f"({ROMAN[i]})"
    if kind == "A":
        return "(" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[i] + ")"
    return f"({i + 1})"

def pages():
    files = ["gov96.html"] + [f"96cons{i}.htm" for i in range(1, 15)] + [f"96conssec{i}.htm" for i in range(1, 8)]
    return [(f, (RAW / f).read_bytes().decode("cp1252", errors="replace")) for f in files if (RAW / f).exists()]

def listify(h):
    """Replace <ol>/<li> by printed labels. Returns HTML without list tags."""
    out, stack = [], []
    toks = re.split(r"(<[^>]+>)", h)
    for i, tok in enumerate(toks):
        t = tok.lower()
        if t.startswith("<ol"):
            m = re.search(r"type=\"?(\w)", t)
            stack.append({"kind": m.group(1) if m else "1", "n": 0})
            continue
        if t.startswith("</ol"):
            if stack:
                stack.pop()
            continue
        if t.startswith("<li"):
            # does this item hold only a nested list?
            rest = "".join(toks[i + 1:i + 4]).lower()
            if re.match(r"\s*<ol", rest) and stack:
                continue
            if stack:
                st = stack[-1]
                out.append("\n" + label(st["kind"], st["n"]) + " ")
                st["n"] += 1
            continue
        out.append(tok)
    return "".join(out)

def clean(h):
    h = listify(h)
    h = re.sub(r"(?is)<a [^>]*href=\"#top\"[^>]*>.*?</a>", " ", h)
    h = re.sub(r"(?is)<h\d[^>]*>(.*?)</h\d>", lambda m: "\n\x02" + re.sub(r"<[^>]+>", " ", m.group(1)) + "\x02\n", h)
    h = re.sub(r"(?is)<b>(.*?)</b>", lambda m: "\x02" + m.group(1) + "\x02", h)
    h = re.sub(r"(?i)<(p|br|div|tr|h\d)[^>]*>", "\n", h)
    h = re.sub(r"<[^>]+>", " ", h)
    t = html.unescape(h).replace("\xa0", " ").replace("\ufffd", "—").replace("\xad", "—")
    t = re.sub(r"[ \t]+", " ", t)
    return t

LAB = re.compile(r"^\(([0-9]+[A-Z]?|[a-z]{1,2}[A-Z]?|[ivxl]+|[A-Z])\)\s*")

def paras(t, kind):
    """Plain text with line breaks -> [{label, text}] the way the print lays them out."""
    out = []
    for line in t.split("\n"):
        line = line.strip()
        if not line:
            continue
        if re.fullmatch(r"(\x02[^\x02]*\x02\s*)+", line):
            if kind != "schedule":
                continue  # a heading; the 2026 print runs a Schedule's item headings on after the item before
            if not out:
                out.append({"label": "", "text": re.sub(r"\s+", " ", line.replace("\x02", "")).strip()})
                continue
            out[-1]["text"] = (out[-1]["text"] + " " + re.sub(r"\s+", " ", line.replace("\x02", "")).strip()).strip()
            continue
        line = re.sub(r"\s+", " ", line.replace("\x02", "")).strip()
        if not line:
            continue
        if kind == "section":
            line = re.sub(r"^\d{1,3}[A-Z]?\.\s+", "", line) if not out else line
        labs = []
        while True:
            m = LAB.match(line)
            if not m:
                break
            labs.append(m.group(1))
            line = line[m.end():]
        # "(b) (b) text": a label the page prints itself, after the list item's own number
        dedup = []
        for x in labs:
            if not dedup or dedup[-1] != x:
                dedup.append(x)
        labs = dedup
        if out and labs and kind == "section" and re.search(r"\b(sub)?(sections?|paragraphs?|items?)\s*$", out[-1]["text"]):
            # "in terms of subsection" / "(1)": a cross-reference broken over two lines, not a new paragraph
            out[-1]["text"] += " " + "".join(f"({x})" for x in labs) + (" " + line if line and line[0].isalnum() else line)
            continue
        if out and labs and not out[-1]["text"]:
            # a label alone on its line belongs to the next one: "(3)" then "(a) ..." is "(3)(a) ..."
            out[-1]["label"] += "".join(f"({x})" for x in labs)
            out[-1]["text"] = line
            continue
        if labs or not out or (kind == "schedule" and re.match(r"^\d+[A-Z]?\.\s", line)):
            out.append({"label": "".join(f"({x})" for x in labs), "text": line})
        else:
            out[-1]["text"] = (out[-1]["text"] + " " + line).strip()
    return out

def build():
    out = {}
    for f, h in pages():
        # drop the site navigation table before the content and the "Table of contents" footer after it
        i = h.find("msnavigation--></table>")
        h = h[i + 23:] if i >= 0 else h
        j = h.rfind('<a href="96cons.htm#top"')
        h = h[:j] if j >= 0 else h
        if f.startswith("96cons") and not f.startswith("96conssec"):
            parts = re.split(r"(?i)<a name=\"(\d+[A-Z]?)\"></a>", h)
            for i in range(1, len(parts), 2):
                out["s" + parts[i]] = parts[i + 1]
        elif f.startswith("96conssec"):
            n = f[len("96conssec"):-4]
            out["sch" + n] = h
        else:
            i = h.find('name="PREAMBLE"')
            out["pre"] = h[h.find(">", i) + 1:] if i >= 0 else h
    res = {}
    for k, h in out.items():
        res[k] = paras(clean(h), "schedule" if k.startswith("sch") else "preamble" if k == "pre" else "section")
    # a section starts at its number: drop anything before "N." (a heading the page did not set in bold)
    for k, v in res.items():
        if re.fullmatch(r"s\d+[A-Z]?", k) and v:
            num = k[1:]
            first = v[0]
            m = re.search(r"(?:^|\s)" + re.escape(num) + r"\s?\.\s*", first["text"][:200])
            if m and not first["label"]:
                rest = first["text"][m.end():]
                labs = []
                while True:
                    mm = LAB.match(rest)
                    if not mm:
                        break
                    labs.append(mm.group(1)); rest = rest[mm.end():]
                v[0] = {"label": "".join(f"({x})" for x in labs), "text": rest}
            if v[0]["label"] == "" and not v[0]["text"] and len(v) > 1:
                v.pop(0)
    # Schedule 6 opens with a list of its item headings; the Schedule itself starts at item 1
    for k, v in res.items():
        if k.startswith("sch"):
            i = next((n for n, x in enumerate(v) if re.match(r"^1\.\s", x["text"])), None)
            if i:
                res[k] = v[i:]
    return res

if __name__ == "__main__":
    r = build()
    (ROOT / "data" / "base1996.json").write_text(json.dumps(r, indent=1, ensure_ascii=False))
    print(len(r), "provisions;", sum(len(x["text"].split()) for v in r.values() for x in v), "words")
