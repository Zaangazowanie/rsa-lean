import LawLean
import RsaLean.Text.Preamble
import RsaLean.Text.Ch01
import RsaLean.Text.Ch02
import RsaLean.Text.Ch03
import RsaLean.Text.Ch04
import RsaLean.Text.Ch05
import RsaLean.Text.Ch06
import RsaLean.Text.Ch07
import RsaLean.Text.Ch08
import RsaLean.Text.Ch09
import RsaLean.Text.Ch10
import RsaLean.Text.Ch11
import RsaLean.Text.Ch12
import RsaLean.Text.Ch13
import RsaLean.Text.Ch14
import RsaLean.Text.Schedules
import RsaLean.Text.Sch6
import RsaLean.Text.Chapters

/-! The Constitution of the Republic of South Africa, 1996, as one `Code`. Generated. -/

namespace RsaLean
open LawLean

/-- Every provision in order, then the chapter headings. -/
def constitution : Code := ⟨preamble ++ ch01 ++ ch02 ++ ch03 ++ ch04 ++ ch05 ++ ch06 ++ ch07 ++ ch08 ++ ch09 ++ ch10 ++ ch11 ++ ch12 ++ ch13 ++ ch14 ++ schedules ++ sch6 ++ chapters⟩

end RsaLean
