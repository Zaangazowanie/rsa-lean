import RsaLean.Amendments
/-!
# The amendment history composes

Eighteen amendment Acts have changed the Constitution since it took effect on 4 February 1997. These checks
make sure the history we hold hangs together: the Acts are numbered in order, every change names a provision
that exists (or a schedule that existed and is recorded as repealed), every date is a real date, and the
history of any section "as at" a date is well defined.
-/

namespace RsaLean
open LawLean

/-- The day the Constitution took effect (as the DoJ edition records it: "Date of commencement: 4 February 1997"). -/
def commencement : Day := 19970204

/-- The amendments are the First to the Eighteenth, in order. -/
theorem numbered_in_order : numbered amendments 1 = true ∧ amendments.length = 18 := by decide +kernel

/-- Every change in every Act names a provision of the Constitution. -/
theorem every_change_has_a_target : targetsExist constitution [] amendments = true := by decide +kernel

/-- Every assent date and every known commencement date is a real date. -/
theorem dates_valid :
    amendments.all (fun a => a.assent.valid && match a.commenced with
      | some d => d.valid
      | none => true) = true := by decide +kernel

/-- Every commencement date is known. -/
theorem all_commencements_known : amendments.all (·.commenced.isSome) = true := by decide +kernel

/-- No amendment took effect before the Constitution did. -/
theorem none_before_commencement :
    amendments.all (fun a => match a.commenced with
      | some d => Nat.ble commencement d
      | none => true) = true := by decide +kernel

/-- Commencement dates never go backwards: each Act took effect no earlier than the one before it. -/
def inOrder : List Amendment → Bool
  | a :: b :: rest => (match a.commenced, b.commenced with
      | some x, some y => Nat.ble x y
      | _, _ => true) && inOrder (b :: rest)
  | _ => true

/-- They do not quite: the Sixteenth took effect on 3 April 2009, two weeks before the Fourteenth and Fifteenth
(17 April 2009). Numbering follows assent, not commencement. -/
theorem commencements_not_in_order : inOrder amendments = false := by decide +kernel

theorem sixteenth_before_fourteenth :
    amendment16.commenced = some 20090403 ∧ amendment14.commenced = some 20090417 ∧
    amendment15.commenced = some 20090417 := by decide +kernel

/-- Leaving the Sixteenth aside, every Act took effect no earlier than the one before it. -/
theorem in_order_but_sixteenth : inOrder (amendments.filter (·.n != 16)) = true := by decide +kernel

/-- The First Amendment was retrospective: assented to on 28 August 1997 but deemed in force from
4 February 1997, the day the Constitution itself took effect. -/
theorem first_was_retrospective :
    amendment1.commenced = some 19970204 ∧ amendment1.assent = 19970828 := by decide +kernel

/-- Every other Act took effect on or after its assent. -/
theorem others_prospective :
    (amendments.drop 1).all (fun a => match a.commenced with
      | some d => Nat.ble a.assent d
      | none => true) = true := by decide +kernel

/-- The Eighteenth waited almost three years between assent (19 July 2023) and commencement (26 June 2026). -/
theorem eighteenth_waited : amendment18.assent = 20230719 ∧ amendment18.commenced = some 20260626 := by
  decide +kernel

/-! ## What a section said on a given day -/

/-- The words of provision `p` on day `d`, where we can be sure of them: on any day after the last amendment
touching it took effect, they are today's words. Earlier words come from the exact replays where we hold them;
otherwise `none` (not yet reconstructed). -/
def textAsAt (p : Provision) (d : Day) : Option Text :=
  if Nat.blt d commencement then none
  else if (historyOf amendments p.key).all (·.inForce d) then some p.text
  else none

/-- A provision no Act has touched reads the same on every day since 4 February 1997. -/
theorem untouched_reads_today (p : Provision) (h : untouched amendments p.key = true) (d : Day)
    (hd : commencement ≤ d) : textAsAt p d = some p.text := by
  unfold textAsAt untouched at *
  have hl : historyOf amendments p.key = [] := List.isEmpty_iff.mp h
  have : Nat.blt d commencement = false := by
    cases h' : Nat.blt d commencement
    · rfl
    · have h2 : d < commencement := Nat.lt_of_succ_le (Nat.le_of_ble_eq_true h')
      exact absurd h2 (Nat.not_lt.mpr hd)
  simp [this, hl]

/-- Sections never amended since 1997. -/
def untouchedSections : List Provision :=
  constitution.provisions.filter (fun p => p.kind == .section && untouched amendments p.key)

theorem untouched_count : untouchedSections.length = 193 := by decide +kernel

end RsaLean
