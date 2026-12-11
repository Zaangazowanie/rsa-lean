import RsaLean.Model.Limitation
/-!
# Separation of powers

Who holds which power, in which sphere of government:

| | national | provincial | local |
|---|---|---|---|
| legislative | Parliament (s 43(a)) | provincial legislatures (s 43(b)) | Municipal Councils (s 43(c)) |
| executive | the President (s 85(1)) | the Premier (s 125(1)) | the Municipal Council (s 151(2)) |
| judicial | the courts (s 165(1)) | the courts | the courts |

Each cell is pinned by an anchor to the exact words. From the table Lean checks that legislative and executive
power sit with different organs nationally and provincially, that at local level the Constitution itself puts
both in one organ, and that the courts hold no other power.
-/

namespace RsaLean
open LawLean Threshold

inductive Branch where | legislative | executive | judicial
  deriving Repr, DecidableEq

inductive Sphere where | national | provincial | local
  deriving Repr, DecidableEq

inductive Organ where
  | parliament | provincialLegislature | municipalCouncil | president | premier | courts
  deriving Repr, DecidableEq

def vestedIn : Branch → Sphere → Organ
  | .legislative, .national => .parliament        -- s 43(a)
  | .legislative, .provincial => .provincialLegislature  -- s 43(b)
  | .legislative, .local => .municipalCouncil     -- s 43(c)
  | .executive, .national => .president           -- s 85(1)
  | .executive, .provincial => .premier           -- s 125(1)
  | .executive, .local => .municipalCouncil       -- s 151(2)
  | .judicial, _ => .courts                       -- s 165(1)

/-- The section that vests each power, as a provision of this Constitution. -/
def source : Branch → Sphere → Provision
  | .legislative, _ => s43
  | .executive, .national => s85
  | .executive, .provincial => s125
  | .executive, .local => s151
  | .judicial, _ => s165

def branches : List Branch := [.legislative, .executive, .judicial]
def spheres : List Sphere := [.national, .provincial, .local]

/-- Nationally and provincially, law-making and executive power are held by different organs. -/
theorem legislature_not_executive :
    vestedIn .legislative .national ≠ vestedIn .executive .national ∧
    vestedIn .legislative .provincial ≠ vestedIn .executive .provincial := by decide

/-- In local government the Constitution deliberately puts both powers in one organ: the Municipal Council. -/
theorem local_fuses_powers : vestedIn .legislative .local = vestedIn .executive .local := by decide

/-- The courts hold judicial power in every sphere, and no legislative or executive power anywhere. -/
theorem courts_only_judge :
    spheres.all (fun s => vestedIn .judicial s == .courts) = true ∧
    (spheres.all fun s => [Branch.legislative, .executive].all fun b => vestedIn b s != .courts) = true := by
  decide

/-- Every cell of the table rests on a real section of this Constitution, in force. -/
theorem sources_in_force :
    (branches.all fun b => spheres.all fun s => constitution.has (source b s).key && !(source b s).repealed) = true := by
  decide +kernel

/-! ## Checks and balances between Parliament and the President -/

/-- The President is elected by the National Assembly from among its members (s 86(1)), and on election stops
being a member (s 87): the anchors `anchor_s86_1` and `anchor_s87` pin both rules. Parliament can remove the
President in two ways, and removal on grounds (s 89) is harder than a no-confidence vote (s 102). -/
theorem removal_harder_than_no_confidence :
    twoThirds.atLeast majority = true ∧ majority.atLeast twoThirds = false := by decide

/-- No person or organ of state may interfere with the courts (s 165(3), `anchor_s165_3`); their orders bind
all organs of state (s 165(5)). The judicial authority section is in Chapter 8. -/
theorem judiciary_in_chapter_8 : s165.chapter = 8 := by decide

end RsaLean
