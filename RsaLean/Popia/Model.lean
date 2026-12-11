import RsaLean.Popia.Code
import RsaLean.Popia.Structure
import RsaLean.Popia.Anchors
/-! # POPIA: the rules, modelled

Hand-written. Each model is pinned to the Act's exact words by a theorem in `RsaLean.Popia.Anchors`, so if the text
changed the build would fail and the model would have to be checked again. Lean checks the structure of each rule:
which grounds exist, which conditions cover which sections, which offence carries which penalty. Whether a ground
applies on given facts is for the Regulator or a court; here it is an input.
-/

namespace RsaLean.Popia
open LawLean

/-! ## The eight conditions for lawful processing (s 4(1) and Chapter 3) -/

/-- Section 4(1)(a) to (h), in order, with the sections each condition is "as referred to in"
    (anchors `s4_1_a` … `s4_1_h`). -/
def s4Conditions : List (Nat × String × List Nat) :=
  [(1, "Accountability", [8]), (2, "Processing limitation", [9, 10, 11, 12]),
   (3, "Purpose specification", [13, 14]), (4, "Further processing limitation", [15]),
   (5, "Information quality", [16]), (6, "Openness", [17, 18]),
   (7, "Security safeguards", [19, 20, 21, 22]), (8, "Data subject participation", [23, 24, 25])]

/-- The list in s 4(1) and the headings of Chapter 3 agree: each condition covers exactly the sections printed
    under its heading. -/
theorem s4_matches_chapter3_headings :
    s4Conditions.all (fun (c, _, ss) => ss == (headedUnder.filter (·.2 == c)).map (·.1)) = true := by decide +kernel

/-- Together the eight conditions cover sections 8 to 25, each once. -/
theorem conditions_cover_8_to_25 : s4Conditions.flatMap (·.2.2) = List.range' 8 18 := by decide +kernel

/-- The references the parser read from s 4(1)(b) are sections 9, 10, 11 and 12. -/
theorem s4_1_b_refs :
    (p_s4.refs.filter (fun r => r.fromPath == key!"1.b")).map (·.to) = [key!"s9", key!"s10", key!"s11", key!"s12"] := by
  decide +kernel

/-! ## Grounds for processing, and objection (s 11) -/

/-- Section 11(1)(a) to (f): the only grounds on which personal information may be processed. -/
inductive Ground where
  | consent | contract | legalObligation | dataSubjectInterest | publicLawDuty | legitimateInterest
  deriving DecidableEq, Repr

def Ground.all : List Ground := [.consent, .contract, .legalObligation, .dataSubjectInterest, .publicLawDuty,
  .legitimateInterest]

/-- s 11(3)(a): a data subject may object to processing "in terms of subsection (1)(d) to (f)". -/
def objectable : Ground → Bool
  | .dataSubjectInterest | .publicLawDuty | .legitimateInterest => true
  | _ => false

/-- s 11(1) and (4): processing is lawful on some ground the data subject cannot object to, or on an objectable
    ground they have not objected to. -/
def mayProcess (grounds : List Ground) (objected : Bool) : Bool :=
  grounds.any (fun g => !objectable g || !objected)

/-- With no ground at all, there is no processing. -/
theorem no_ground_no_processing : mayProcess [] false = false := by decide

/-- An objection stops processing that rests only on the responsible party's legitimate interests. -/
theorem objection_stops_legitimate_interest : mayProcess [.legitimateInterest] true = false := by decide

/-- An objection does not stop processing needed for a contract with the data subject, or required by law. -/
theorem objection_does_not_stop_contract_or_law :
    mayProcess [.contract] true = true ∧ mayProcess [.legalObligation] true = true := by decide

/-- Exactly three of the six grounds are open to objection. -/
theorem three_grounds_objectable : (Ground.all.filter objectable).length = 3 := by decide

/-! ## Special personal information (ss 26 to 33) -/

/-- The categories in s 26(a) and (b). -/
inductive Special where
  | religion | race | tradeUnion | politics | health | biometric | criminal
  deriving DecidableEq, Repr

def Special.all : List Special := [.religion, .race, .tradeUnion, .politics, .health, .biometric, .criminal]

/-- The section that lifts the prohibition for each category (anchors `s28_authorises` … `s33_authorises`).
    Section 27 lifts it for all of them on general grounds such as consent. -/
def authorisedBy : Special → Nat
  | .religion => 28 | .race => 29 | .tradeUnion => 30 | .politics => 31 | .health => 32
  | .biometric => 33 | .criminal => 33

/-- Every category has its own authorising section among 28 to 33. -/
theorem every_category_authorised : Special.all.all (fun c => 28 ≤ authorisedBy c && authorisedBy c ≤ 33) = true := by
  decide

/-- Each of sections 28 to 33 authorises at least one category; only section 33 covers two (criminal behaviour and
    biometric information). -/
theorem sections_28_to_33_used :
    (List.range' 28 6).all (fun s => Special.all.any (fun c => authorisedBy c == s)) = true ∧
    (Special.all.filter (fun c => authorisedBy c == 33)).length = 2 := by decide

/-! ## Offences and penalties (ss 59, 100 to 107, 109) -/

/-- s 107(a): ten years (anchor `s107_a`). -/
def tenYears : List (Nat × Nat) := [(100, 0), (103, 1), (104, 2), (105, 1), (106, 1), (106, 3), (106, 4)]
/-- s 107(b): twelve months (anchor `s107_b`). -/
def twelveMonths : List (Nat × Nat) := [(59, 0), (101, 0), (102, 0), (103, 2), (104, 1)]

/-- The longest imprisonment, in months, for an offence. -/
def maxMonths (o : Nat × Nat) : Option Nat :=
  if tenYears.contains o then some 120 else if twelveMonths.contains o then some 12 else none

/-- Every place the Act creates an offence has a penalty in s 107, exactly one, and s 107 names no offence the Act
    does not create. -/
theorem every_offence_one_penalty :
    offencesInText.all (fun o => (tenYears.contains o) != (twelveMonths.contains o)) = true ∧
    (tenYears ++ twelveMonths).all (fun o => offencesInText.contains o) = true ∧
    (tenYears ++ twelveMonths).length = offencesInText.length := by decide

/-- Twelve offences: seven carry up to ten years, five up to twelve months. -/
theorem offence_counts : offencesInText.length = 12 ∧ tenYears.length = 7 ∧ twelveMonths.length = 5 := by decide

/-- Failing to notify the Regulator of processing that needs prior authorisation (s 59) carries twelve months at
    most; obstructing the Regulator (s 100) carries ten years. -/
theorem s59_and_s100 : maxMonths (59, 0) = some 12 ∧ maxMonths (100, 0) = some 120 := by decide

/-- s 109(2)(c): an administrative fine may not exceed R10 million (anchor `s109_cap`), before any adjustment
    under s 109(10). -/
def adminFineCap : Nat := 10000000

/-! ## Direct marketing by electronic communication (s 69) -/

/-- s 69(1) and (3) (anchors `s69_1`, `s69_3_a`, `s69_3_b`, `s69_3_c`). -/
def mayMarket (consent customer contactFromSale ownSimilarProducts optOutOffered : Bool) : Bool :=
  consent || (customer && contactFromSale && ownSimilarProducts && optOutOffered)

/-- Without consent, someone who is not a customer may never be sent electronic direct marketing. -/
theorem no_consent_no_customer : ∀ a b c, mayMarket false false a b c = false := by decide

/-- Being a customer is not enough: the details must come from a sale, the products must be the marketer's own
    similar ones, and the customer must have been offered a free opt-out. -/
theorem customer_needs_all_three :
    mayMarket false true true true false = false ∧ mayMarket false true true false true = false ∧
    mayMarket false true false true true = false ∧ mayMarket false true true true true = true := by decide

/-- Consent alone is enough. -/
theorem consent_suffices : ∀ a b c d, mayMarket true a b c d = true := by decide

/-! ## Transfers outside the Republic (s 72) -/

/-- s 72(1)(a) to (e) (anchors `s72_1`, `s72_1_b`, `s72_1_e`). -/
def mayTransfer (adequateProtection consent contractWithSubject contractInInterest
    forBenefit consentImpracticable wouldConsent : Bool) : Bool :=
  adequateProtection || consent || contractWithSubject || contractInInterest ||
  (forBenefit && consentImpracticable && wouldConsent)

/-- Benefit to the data subject is not enough on its own: consent must also be impracticable to obtain, and likely
    to be given. -/
theorem benefit_alone_not_enough : mayTransfer false false false false true false true = false ∧
    mayTransfer false false false false true true false = false ∧
    mayTransfer false false false false true true true = true := by decide

/-- With none of the five grounds, no transfer. -/
theorem no_ground_no_transfer : ∀ a b, mayTransfer false false false false false a b = false := by decide

end RsaLean.Popia
