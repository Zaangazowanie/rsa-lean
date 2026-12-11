import RsaLean.Model.Emergency
/-!
# Section 36: the limitation of rights

A right in the Bill of Rights may be limited only by a *law of general application*, and only if the
limitation is *reasonable and justifiable in an open and democratic society based on human dignity, equality
and freedom*, taking into account all relevant factors, including five that s 36(1) names. Otherwise no law
may limit a right, unless another provision of the Constitution allows it (s 36(2)).

Lean cannot decide whether a limitation is reasonable and justifiable: that is the court's weighing. The model
takes the court's answer as an input and checks the structure around it: which conditions are necessary, which
are not enough on their own, and that the list of factors is open.
-/

namespace RsaLean

/-- The factors s 36(1) names (pinned by `anchor_s36_1a` to `anchor_s36_1e`). -/
inductive Factor where
  | natureOfRight | importanceOfPurpose | natureAndExtent | relationToPurpose | lessRestrictiveMeans
  /-- s 36(1) says "all relevant factors, including": others count too -/
  | other (name : String)
  deriving Repr, DecidableEq

def namedFactors : List Factor :=
  [.natureOfRight, .importanceOfPurpose, .natureAndExtent, .relationToPurpose, .lessRestrictiveMeans]

/-- A limitation of a right, described by the facts that matter to s 36. -/
structure Limitation where
  /-- made by a law of general application -/
  generalApplication : Bool
  /-- the court's finding: reasonable and justifiable in an open and democratic society … -/
  justifiable : Bool
  /-- the factors the court took into account -/
  considered : List Factor
  /-- another provision of the Constitution authorises it (s 36(2): "or in any other provision") -/
  otherProvision : Bool
  deriving Repr

/-- The court considered at least every named factor. -/
def Limitation.weighedProperly (l : Limitation) : Bool := namedFactors.all (l.considered.contains ·)

/-- s 36: valid if (1) is satisfied, with every named factor weighed, or if another provision allows it. -/
def Limitation.valid (l : Limitation) : Bool :=
  (l.generalApplication && l.justifiable && l.weighedProperly) || l.otherProvision

/-- No law of general application and no other provision: invalid, however reasonable it looks. -/
theorem needs_general_application (l : Limitation) (h1 : l.generalApplication = false)
    (h2 : l.otherProvision = false) : l.valid = false := by
  simp [Limitation.valid, h1, h2]

/-- A law of general application is not enough on its own: the court must also find it justifiable. -/
theorem general_application_not_enough (l : Limitation) (h1 : l.justifiable = false)
    (h2 : l.otherProvision = false) : l.valid = false := by
  simp [Limitation.valid, h1, h2]

/-- Five factors are named. -/
theorem five_factors : namedFactors.length = 5 := by decide

/-- The list is open: a limitation weighed on the five named factors plus another relevant one still counts
as properly weighed. -/
theorem factors_open :
    (Limitation.mk true true (namedFactors ++ [.other "public health"]) false).valid = true := by decide

/-- Leaving out any one named factor means the weighing is incomplete. -/
theorem every_factor_matters :
    namedFactors.all (fun f =>
      !(Limitation.mk true true (namedFactors.erase f) false).weighedProperly) = true := by decide

/-- s 7(3) ties the whole Bill of Rights to s 36: "subject to the limitations contained or referred to in
section 36" (pinned by `anchor_s7_3`); s 7 refers to s 36, and that reference resolves. -/
theorem s7_refers_to_s36 : s7.refs.any (fun r => r.to == key!"s36" && constitution.resolves r) = true := by
  decide +kernel

end RsaLean
