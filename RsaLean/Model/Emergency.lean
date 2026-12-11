import RsaLean.Model.Amending
/-!
# Section 37: states of emergency and the Table of Non-Derogable Rights

A state of emergency lasts at most 21 days unless the National Assembly extends it, for at most three months
at a time. The first extension needs a majority of the members; every later one needs 60 per cent
(s 37(2)(b)). Emergency laws may depart from the Bill of Rights only as far as s 37(4) allows, and never
from the rights in the Table, to the extent the Table gives (s 37(5)(c)), nor from s 37 itself
(s 37(5)(b)).

The Table is written out below row by row, and each row is checked against the Constitution: the section
exists, is in Chapter 2, and has every subsection the Table names.
-/

namespace RsaLean
open LawLean Threshold

inductive Extent where
  | entirely
  /-- only the parts listed, as subsection paths of that section -/
  | parts (paths : List Key)
  /-- protected in a way the Table describes in words (e.g. the grounds for s 9) -/
  | described (words : Text)
  deriving Repr, DecidableEq

structure Row where
  section_ : Key
  title : String
  extent : Extent
  deriving Repr, DecidableEq

/-- The paragraphs (a) to (o) of s 35(3), excluding (d). -/
def s35_3_protected : List Key :=
  [key!"3.a", key!"3.b", key!"3.c", key!"3.e", key!"3.f", key!"3.g", key!"3.h", key!"3.i", key!"3.j",
   key!"3.k", key!"3.l", key!"3.m", key!"3.n", key!"3.o"]

/-- The Table of Non-Derogable Rights in s 37(5)(c). -/
def table : List Row := [
  ⟨key!"s9", "Equality", .described law!"With respect to unfair discrimination solely on the grounds of race, colour, ethnic or social origin, sex, religion or language."⟩,
  ⟨key!"s10", "Human Dignity", .entirely⟩,
  ⟨key!"s11", "Life", .entirely⟩,
  ⟨key!"s12", "Freedom and Security of the person", .parts [key!"1.d", key!"1.e", key!"2.c"]⟩,
  ⟨key!"s13", "Slavery, servitude and forced labour", .described law!"With respect to slavery and servitude"⟩,
  ⟨key!"s28", "Children", .parts [key!"1.d", key!"1.e", key!"1.g.i", key!"1.g.ii", key!"1.i"]⟩,
  ⟨key!"s35", "Arrested, detained and accused persons",
    .parts ([key!"1.a", key!"1.b", key!"1.c", key!"2.d"] ++ s35_3_protected ++ [key!"4", key!"5"])⟩
]

/-- A row is sound when its section is a Bill of Rights section of this Constitution and every subsection it
names exists in that section. -/
def Row.sound (r : Row) : Bool :=
  match constitution.find? r.section_ with
  | some p => p.kind == .section && p.chapter == 2 && !p.repealed &&
      match r.extent with
      | .parts ps => ps.all (p.paths.contains ·)
      | _ => true
  | none => false

/-- Every row of the Table points at a real Bill of Rights section, and at real subsections of it. -/
theorem table_sound : table.all Row.sound = true := by decide +kernel

/-- The Table has seven rows. -/
theorem table_rows : table.length = 7 := by decide +kernel

/-- Exactly two rights can never be touched in an emergency, to any extent: dignity (s 10) and life (s 11). -/
theorem entirely_protected :
    (table.filter (·.extent == .entirely)).map (·.section_) = [key!"s10", key!"s11"] := by decide +kernel

/-- s 35(3)(d), the right to a trial without unreasonable delay, is the one fair-trial paragraph left out. -/
theorem fair_trial_gap : s35.paths.contains key!"3.d" = true ∧ s35_3_protected.contains key!"3.d" = false := by
  decide +kernel

/-- The rights sections of the Bill of Rights are ss 9 to 35 (s 7, 8 frame them, ss 36 to 39 are general). -/
def rightsSections : List Key := (List.range 27).map fun i => Key.ofString ("s" ++ toString (i + 9))

/-- 20 of the 27 rights sections are not in the Table at all: in an emergency they can be departed from,
subject to the limits of s 37(4). -/
theorem twenty_rights_derogable :
    (rightsSections.filter fun k => !(table.any (·.section_ == k))).length = 20 := by decide +kernel

/-- The limitation clause (s 36) is not in the Table, but s 37 protects itself: s 37(5)(b) forbids "any
derogation from this section" (pinned by `anchor_s37_5b`). -/
theorem s36_not_in_table : (table.any (·.section_ == key!"s36")) = false := by decide +kernel

/-! ## How long an emergency can last -/

/-- The longest a declaration runs without the Assembly: 21 days. -/
def initialDays : Nat := 21
/-- Each extension is for at most three months. -/
def extensionMonths : Nat := 3

/-- The vote each extension needs: the first a majority of members, the rest 60 per cent. -/
def extensionThreshold : Nat → Threshold
  | 0 => majority
  | _ + 1 => sixtyPercent

/-- Every later extension is harder than the first. -/
theorem later_extensions_harder (k : Nat) :
    (extensionThreshold (k + 1)).atLeast (extensionThreshold 0) = true ∧
    (extensionThreshold 0).atLeast (extensionThreshold (k + 1)) = false := by
  simp only [extensionThreshold]; decide +kernel

/-- In a full house: 201 votes for the first extension, 240 for each one after. -/
theorem extension_votes :
    (extensionThreshold 0).needed assemblyMax = 201 ∧ (extensionThreshold 1).needed assemblyMax = 240 := by
  decide +kernel

/-- s 37(6)(e): a court must review a detention within 10 days. -/
def reviewDays : Nat := 10

end RsaLean
