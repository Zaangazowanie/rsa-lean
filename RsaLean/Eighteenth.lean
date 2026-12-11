import RsaLean.Constitution
/-! # The Eighteenth Amendment, replayed word for word

The Constitution Eighteenth Amendment Act, 2023 (Act 3 of 2023, assented to 19 July 2023) makes South
African Sign Language the twelfth official language. It took effect on 26 June 2026 (Proclamation Notice
321 of 2026, Government Gazette 54901). We start from section 6 exactly as printed in the Department of
Justice's 2026 edition, apply the Act's two changes as exact edits, and check that the result is the
section 6 we hold, and that its subsection (1) is word for word what the Act enacts. Generated. -/

namespace RsaLean
open LawLean

/-- Section 6 as printed in the DoJ 2026 edition ("as amended by" the First to Seventeenth Acts). -/
def s6_print2026 : Text := law!"(1) The official languages of the Republic are Sepedi, Sesotho, Setswana, siSwati, Tshivenda, Xitsonga, Afrikaans, English, isiNdebele, isiXhosa and isiZulu.\n(2) Recognising the historically diminished use and status of the indigenous languages of our people, the state must take practical and positive measures to elevate the status and advance the use of these languages.\n(3)(a) The national government and provincial governments may use any particular official languages for the purposes of government, taking into account usage, practicality, expense, regional circumstances and the balance of the needs and preferences of the population as a whole or in the province concerned; but the national government and each provincial government must use at least two official languages.\n(b) Municipalities must take into account the language usage and preferences of their residents.\n(4) The national government and provincial governments, by legislative and other measures, must regulate and monitor their use of official languages. Without detracting from the provisions of subsection (2), all official languages must enjoy parity of esteem and must be treated equitably.\n(5) A Pan South African Language Board established by national legislation must—\n(a) promote, and create conditions for, the development and use of—\n(i) all official languages;\n(ii) the Khoi, Nama and San languages; and\n(iii) sign language; and\n(b) promote and ensure respect for—\n(i) all languages commonly used by communities in South Africa, including German, Greek, Gujarati, Hindi, Portuguese, Tamil, Telegu and Urdu; and\n(ii) Arabic, Hebrew, Sanskrit and other languages used for religious purposes in South Africa."

/-- The two changes made by s 1 of the Eighteenth Amendment Act. -/
def eighteenth_edits : List Edit := [⟨104, law!"Afrikaans, English, isiNdebele", law!"Afrikaans, South African Sign Language, English, isiNdebele"⟩,
  ⟨1353, law!"(i) all official languages;\n(ii) the Khoi, Nama and San languages; and\n(iii) sign language; and\n", law!"(i) all official languages; and\n(ii) the Khoi, Nama and San languages; and\n"⟩]

/-- Replaying the Act on the 2026 print gives section 6 as it stands today. -/
theorem eighteenth_replays : replaysTo eighteenth_edits s6_print2026 s6.text = true := by decide +kernel

/-- Subsection (1) today is exactly the words the Act enacts. -/
theorem s6_1_as_enacted : s6.text.has 0 law!"(1) The official languages of the Republic are Sepedi, Sesotho, Setswana, siSwati, Tshivenda, Xitsonga, Afrikaans, South African Sign Language, English, isiNdebele, isiXhosa and isiZulu." = true := by decide +kernel

/-- The 2026 print of section 6 is not the law in force: it predates the Eighteenth Amendment. -/
theorem print2026_is_out_of_date : s6_print2026.same s6.text = false := by decide +kernel

end RsaLean
