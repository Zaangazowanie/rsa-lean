#!/usr/bin/env python3
"""Count what Kuber's Leanvidhan counts: lines of Lean, statements checked (theorems), and sorries."""
import pathlib, re, json
root = pathlib.Path(__file__).resolve().parent.parent
files = sorted(root.glob("RsaLean/**/*.lean")) + [root / "RsaLean.lean"]
lines = sum(len(f.read_text().splitlines()) for f in files)
src = "\n".join(f.read_text() for f in files)
theorems = len(re.findall(r"^theorem ", src, re.M))
sorries = len(re.findall(r"\bsorry\b", src))
nd = len(re.findall(r"native_decide", src))
out = {"files": len(files), "lines": lines, "theorems": theorems, "sorry": sorries, "native_decide": nd}
print(json.dumps(out))
