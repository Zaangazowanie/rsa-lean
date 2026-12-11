import LawLean
import RsaLean.Popia.Text1
import RsaLean.Popia.Text2
import RsaLean.Popia.Text3

/-! The Protection of Personal Information Act 4 of 2013 as one `Code`. Generated. -/

namespace RsaLean.Popia
open LawLean

def ch1 : Provision := ⟨key!"ch1", .chapter, 1, [], [], false, law!"Definitions and Purpose"⟩
def ch2 : Provision := ⟨key!"ch2", .chapter, 2, [], [], false, law!"Application Provisions"⟩
def ch3 : Provision := ⟨key!"ch3", .chapter, 3, [], [], false, law!"Conditions for Lawful Processing of Personal Information"⟩
def ch4 : Provision := ⟨key!"ch4", .chapter, 4, [], [], false, law!"Exemption From Conditions for Processing of Personal Information"⟩
def ch5 : Provision := ⟨key!"ch5", .chapter, 5, [], [], false, law!"Supervision"⟩
def ch6 : Provision := ⟨key!"ch6", .chapter, 6, [], [], false, law!"Prior Authorisation"⟩
def ch7 : Provision := ⟨key!"ch7", .chapter, 7, [], [], false, law!"Codes of Conduct"⟩
def ch8 : Provision := ⟨key!"ch8", .chapter, 8, [], [], false, law!"Rights of Data Subjects Regarding Direct Marketing by Means of Unsolicited Electronic Communications, Directories and Automated Decision Making"⟩
def ch9 : Provision := ⟨key!"ch9", .chapter, 9, [], [], false, law!"Transborder Information Flows"⟩
def ch10 : Provision := ⟨key!"ch10", .chapter, 10, [], [], false, law!"Enforcement"⟩
def ch11 : Provision := ⟨key!"ch11", .chapter, 11, [], [], false, law!"Offences, Penalties and Administrative Fines"⟩
def ch12 : Provision := ⟨key!"ch12", .chapter, 12, [], [], false, law!"General Provisions"⟩
def chapters : List Provision := [ch1, ch2, ch3, ch4, ch5, ch6, ch7, ch8, ch9, ch10, ch11, ch12]
/-- Every section in order, the Schedule, then the chapter headings. -/
def popia : Code := ⟨part_text1 ++ part_text2 ++ part_text3 ++ chapters⟩

end RsaLean.Popia
