# RSA Lean

**The Constitution of the Republic of South Africa, 1996, as code a computer can check.** Written in Lean 4.

Site: <https://rsalean.michaelponcana.com>

Every section of all 14 chapters and every schedule is here, in the official words, with its cross-references
and the 18 amendment Acts as dated changes. Lean's kernel checks the statements. If one fails, the build
fails.

*This is a formal model of the text. It is not legal advice.*

See [the site](https://rsalean.michaelponcana.com) for the numbers, findings and the browsable Constitution.

## What is checked

- **Cross-references.** Every reference in the text resolves to a section, subsection, paragraph,
  schedule or chapter that exists and is in force, and is quoted from the text (`RsaLean/Checks/Refs.lean`).
- **The Eighteenth Amendment** (South African Sign Language), replayed word for word on the 2026 print
  (`RsaLean/Eighteenth.lean`).
- **The amendment history**: numbered, dated, every change names a real provision, and the history of any
  section "as at" a date is well defined (`RsaLean/Checks/History.lean`).
- **Section 74 majorities** (`RsaLean/Model/Amending.lean`), **the s 37 Table of Non-Derogable Rights**
  (`Model/Emergency.lean`), **the s 36 limitation structure** (`Model/Limitation.lean`) and **the separation
  of powers** (`Model/Powers.lean`). Each model is pinned to the exact words by `Checks/Anchors.lean`.

## Build it

```bash
curl https://elan.lean-lang.org/elan-init.sh -sSf | sh   # installs Lean
git clone https://github.com/Zaangazowanie/rsa-lean && cd rsa-lean
lake build
```

No Mathlib is needed. The shared kernel is [law-lean-core](https://github.com/Zaangazowanie/law-lean-core),
which the Botswana project also uses.

## How the data flows

`sources/text/*.txt` holds the official PDFs as extracted text (`data/sources.json` lists every URL and the
retrieval date). Then:
1. `tools/parse_edition.py` parses them into `data/provisions.json`.
2. `tools/refs.py` extracts and resolves the cross-references.
3. `tools/amendments.py` reads what each amending Act changes.
4. `tools/gen_lean.py` writes `RsaLean/Text/*`, `RsaLean/Checks/Refs.lean` and the other generated files.

Don't edit the generated files. CI regenerates them and fails if they differ.

## Licence

The code is MIT. The text of the Constitution and of the amending Acts is official public text of the
Republic of South Africa, published by the Department of Justice and Constitutional Development and the
Government Printer. It is reproduced here word for word, for reference.

The method of packing words into one number for fast kernel checks comes from
[Leanvidhan](https://github.com/Kuberwastaken/leanvidhan), Kuber's Lean formalisation of India's Constitution
(Apache-2.0). No code was copied.
