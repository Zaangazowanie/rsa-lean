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
def constitution : Code := ⟨part_preamble ++ part_ch01 ++ part_ch02 ++ part_ch03 ++ part_ch04 ++ part_ch05 ++ part_ch06 ++ part_ch07 ++ part_ch08 ++ part_ch09 ++ part_ch10 ++ part_ch11 ++ part_ch12 ++ part_ch13 ++ part_ch14 ++ part_schedules ++ part_sch6 ++ chapters⟩

end RsaLean
