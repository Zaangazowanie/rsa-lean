import RsaLean.Checks.Anchors
/-!
# Section 74: what it takes to amend the Constitution

Section 74 sets three levels of protection.

* **Section 1 and s 74(1) itself**: at least 75 per cent of the members of the National Assembly, and
  at least six of the nine provinces in the National Council of Provinces (s 74(1)).
* **Chapter 2, the Bill of Rights**: two thirds of the Assembly, and six provinces (s 74(2)).
* **Everything else**: two thirds of the Assembly. Six provinces are also needed when the amendment affects
  the Council, alters provincial boundaries, powers, functions or institutions, or amends a provision that
  deals specifically with a provincial matter (s 74(3)).

The words are pinned by `anchor_s74_*` in `RsaLean.Checks.Anchors`. The Assembly has 350 to 400 members
(s 46(1), `anchor_s46_1`), and there are nine provinces (s 103(1)).
-/

namespace RsaLean
open LawLean Threshold

/-- What a Bill amends, as far as s 74 cares. -/
inductive Target where
  /-- s 1 (the founding values) or s 74(1) itself ("Section 1 and this subsection") -/
  | founding
  /-- Chapter 2 -/
  | billOfRights
  /-- any other provision; `provincial` is true when s 74(3)(b)(i)–(iii) applies -/
  | other (provincial : Bool)
  deriving Repr, DecidableEq

structure Requirement where
  /-- share of all members of the National Assembly who must vote in favour -/
  assembly : Threshold
  /-- how many of the nine provinces must vote in favour in the NCOP, if the NCOP must pass it at all -/
  provinces : Option Nat
  deriving Repr, DecidableEq

def requirement : Target → Requirement
  | .founding => ⟨seventyFivePercent, some 6⟩
  | .billOfRights => ⟨twoThirds, some 6⟩
  | .other true => ⟨twoThirds, some 6⟩
  | .other false => ⟨twoThirds, none⟩

/-- Which level protects subsection `path` of the provision `p`. -/
def classify (p : Provision) (path : Key) (provincial : Bool) : Target :=
  if p.key == key!"s1" || (p.key == key!"s74" && (path == key!"1" || path == key!"1.a" || path == key!"1.b"))
  then .founding
  else if p.kind == .section && p.chapter == 2 then .billOfRights
  else .other provincial

def allTargets : List Target := [.founding, .billOfRights, .other true, .other false]

/-- Smallest and largest National Assembly allowed by s 46(1). -/
def assemblyMin : Nat := 350
def assemblyMax : Nat := 400
def provinceCount : Nat := 9

/-! ## Checked statements -/

/-- Section 1 is protected at the founding level. -/
theorem s1_founding : classify s1 0 false = .founding := by decide +kernel

/-- So is s 74(1), the clause that protects s 1: it protects itself. -/
theorem s74_1_protects_itself : classify s74 key!"1" false = .founding := by decide +kernel

/-- But s 74(2), the clause that protects the Bill of Rights, is only protected at the ordinary two-thirds
level: it is "any other provision" under s 74(3). -/
theorem s74_2_ordinary : (requirement (classify s74 key!"2" false)).assembly = twoThirds := by decide +kernel

/-- Every section of Chapter 2 needs two thirds and six provinces. -/
theorem bill_of_rights_needs_ncop :
    part_ch02.all (fun p => p.kind != .section ||
      requirement (classify p 0 false) == ⟨twoThirds, some 6⟩) = true := by decide +kernel

/-- No other section is at the founding level: only s 1 (and s 74(1)). -/
theorem only_s1_founding :
    (constitution.provisions.filter (fun p => classify p 0 false == .founding)).map (·.key) = [key!"s1"] := by
  decide +kernel

/-- 75 per cent is strictly stricter than two thirds, which is strictly stricter than a majority. -/
theorem founding_strictest :
    seventyFivePercent.atLeast twoThirds = true ∧ twoThirds.atLeast seventyFivePercent = false ∧
    twoThirds.atLeast majority = true ∧ majority.atLeast twoThirds = false := by decide +kernel

/-- The founding level is at least as strict as every level, in the Assembly and in the Council. -/
theorem founding_at_least_every_level :
    allTargets.all (fun t => (requirement .founding).assembly.atLeast (requirement t).assembly &&
      match (requirement t).provinces with
      | some k => Nat.ble k 6
      | none => true) = true := by decide +kernel

/-- In a full Assembly of 400: 300 votes to amend s 1, 267 for anything else. -/
theorem votes_in_full_house :
    seventyFivePercent.needed assemblyMax = 300 ∧ twoThirds.needed assemblyMax = 267 := by decide +kernel

/-- In the smallest Assembly allowed (350): 263 and 234. -/
theorem votes_in_smallest_house :
    seventyFivePercent.needed assemblyMin = 263 ∧ twoThirds.needed assemblyMin = 234 := by decide +kernel

/-- For every lawful size of the Assembly (350 to 400), the founding level needs more votes than two thirds,
and two thirds needs more than half the members. -/
theorem levels_differ_at_every_size :
    (List.range 51).all (fun i =>
      let n := assemblyMin + i
      Nat.blt (twoThirds.needed n) (seventyFivePercent.needed n) &&
      Nat.blt (majority.needed n) (twoThirds.needed n)) = true := by decide +kernel

/-- Six of nine provinces is exactly two thirds of the provinces. -/
theorem six_provinces_is_two_thirds : twoThirds.needed provinceCount = 6 := by decide +kernel

/-- A quorum for a Bill is a majority of the members (s 53(1)(a)): 201 in a house of 400. Even if every member
present voted yes, a bare quorum could never amend the Constitution (267 needed). -/
theorem quorum_cannot_amend :
    majority.needed assemblyMax = 201 ∧ Nat.blt (majority.needed assemblyMax) (twoThirds.needed assemblyMax) = true := by
  decide +kernel

/-- `needed` really is the least number of votes that meets each threshold, for every house up to 400. -/
theorem needed_is_least :
    [seventyFivePercent, twoThirds, majority, sixtyPercent].all (·.neededIsLeast assemblyMax) = true := by
  decide +kernel

/-! ## Timing (s 74(5) and (7)) -/

/-- Particulars must be published at least 30 days before introduction, and the Assembly may not vote
within 30 days of introduction: at least 60 days from Gazette to vote. -/
def earliestVote (published : Nat) : Nat := published + 30 + 30

theorem sixty_days (d : Nat) : earliestVote d - d = 60 := by unfold earliestVote; omega

/-! ## Removing a President compared with a vote of no confidence -/

/-- s 89(1) (removal, two thirds of members) is stricter than s 102(2) (no confidence, a majority of
members): 267 against 201 in a full house. -/
theorem removal_stricter_than_no_confidence :
    twoThirds.atLeast majority = true ∧ majority.atLeast twoThirds = false ∧
    twoThirds.needed assemblyMax = 267 ∧ majority.needed assemblyMax = 201 := by decide +kernel

end RsaLean
