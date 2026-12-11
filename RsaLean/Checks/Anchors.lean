import RsaLean.Constitution
/-! The exact words each model in `RsaLean.Model` rests on. If the text ever
changes, these fail and the model has to be checked again. Generated from data/anchors.json. -/

namespace RsaLean
open LawLean

/-- s74: “Section 1 and this subsection may be amended by a Bill passed by—” -/
theorem anchor_s74_1_na : s74.text.has 4 law!"Section 1 and this subsection may be amended by a Bill passed by—" = true := by decide +kernel
/-- s74: “the National Assembly, with a supporting vote of at least 75 per cent of its members; and” -/
theorem anchor_s74_1_75 : s74.text.has 76 law!"the National Assembly, with a supporting vote of at least 75 per cent of its members; and" = true := by decide +kernel
/-- s74: “the National Council of Provinces, with a supporting vote of at least six provinces.” -/
theorem anchor_s74_six : s74.text.has 170 law!"the National Council of Provinces, with a supporting vote of at least six provinces." = true := by decide +kernel
/-- s74: “Chapter 2 may be amended by a Bill passed by—” -/
theorem anchor_s74_2 : s74.text.has 259 law!"Chapter 2 may be amended by a Bill passed by—" = true := by decide +kernel
/-- s74: “the National Assembly, with a supporting vote of at least two thirds of its members; and” -/
theorem anchor_s74_2_23 : s74.text.has 311 law!"the National Assembly, with a supporting vote of at least two thirds of its members; and" = true := by decide +kernel
/-- s74: “Any other provision of the Constitution may be amended by a Bill passed—” -/
theorem anchor_s74_3 : s74.text.has 493 law!"Any other provision of the Constitution may be amended by a Bill passed—" = true := by decide +kernel
/-- s74: “also by the National Council of Provinces, with a supporting vote of at least six provinces, if the amendment—” -/
theorem anchor_s74_3b : s74.text.has 668 law!"also by the National Council of Provinces, with a supporting vote of at least six provinces, if the amendment—" = true := by decide +kernel
/-- s74: “relates to a matter that affects the Council;” -/
theorem anchor_s74_3bi : s74.text.has 785 law!"relates to a matter that affects the Council;" = true := by decide +kernel
/-- s74: “alters provincial boundaries, powers, functions or institutions; or” -/
theorem anchor_s74_3bii : s74.text.has 836 law!"alters provincial boundaries, powers, functions or institutions; or" = true := by decide +kernel
/-- s74: “amends a provision that deals specifically with a provincial matter.” -/
theorem anchor_s74_3biii : s74.text.has 910 law!"amends a provision that deals specifically with a provincial matter." = true := by decide +kernel
/-- s74: “At least 30 days before a Bill amending the Constitution is introduced” -/
theorem anchor_s74_5 : s74.text.has 1127 law!"At least 30 days before a Bill amending the Constitution is introduced" = true := by decide +kernel
/-- s74: “may not be put to the vote in the National Assembly within 30 days of—” -/
theorem anchor_s74_7 : s74.text.has 2292 law!"may not be put to the vote in the National Assembly within 30 days of—" = true := by decide +kernel
/-- s74: “the National Council of Provinces may not pass the Bill or the relevant part unless it has been approved by the legislature or legislatures of the province or provinces concerned.” -/
theorem anchor_s74_8 : s74.text.has 2658 law!"the National Council of Provinces may not pass the Bill or the relevant part unless it has been approved by the legislature or legislatures of the province or provinces concerned." = true := by decide +kernel
/-- s46: “The National Assembly consists of no fewer than 350 and no more than 400 women and men” -/
theorem anchor_s46_1 : s46.text.has 4 law!"The National Assembly consists of no fewer than 350 and no more than 400 women and men" = true := by decide +kernel
/-- s60: “The National Council of Provinces is composed of a single delegation from each province” -/
theorem anchor_s60_1 : s60.text.has 4 law!"The National Council of Provinces is composed of a single delegation from each province" = true := by decide +kernel
/-- s103: “The Republic has the following provinces:” -/
theorem anchor_s103_1 : s103.text.has 4 law!"The Republic has the following provinces:" = true := by decide +kernel
/-- s53: “all questions before the Assembly are decided by a majority of the votes cast.” -/
theorem anchor_s53_1c : s53.text.has 323 law!"all questions before the Assembly are decided by a majority of the votes cast." = true := by decide +kernel
/-- s89: “The National Assembly, by a resolution adopted with a supporting vote of at least two thirds of its members, may remove the President from office only on the grounds of—” -/
theorem anchor_s89_1 : s89.text.has 4 law!"The National Assembly, by a resolution adopted with a supporting vote of at least two thirds of its members, may remove the President from office only on the grounds of—" = true := by decide +kernel
/-- s102: “If the National Assembly, by a vote supported by a majority of its members, passes a motion of no confidence in the President” -/
theorem anchor_s102_2 : s102.text.has 202 law!"If the National Assembly, by a vote supported by a majority of its members, passes a motion of no confidence in the President" = true := by decide +kernel
/-- s36: “The rights in the Bill of Rights may be limited only in terms of law of general application to the extent that the limitation is reasonable and justifiable in an open and democratic society based on human dignity, equality and freedom, taking into account all relevant factors, including—” -/
theorem anchor_s36_1 : s36.text.has 4 law!"The rights in the Bill of Rights may be limited only in terms of law of general application to the extent that the limitation is reasonable and justifiable in an open and democratic society based on human dignity, equality and freedom, taking into account all relevant factors, including—" = true := by decide +kernel
/-- s36: “the nature of the right;” -/
theorem anchor_s36_1a : s36.text.has 299 law!"the nature of the right;" = true := by decide +kernel
/-- s36: “the importance of the purpose of the limitation;” -/
theorem anchor_s36_1b : s36.text.has 328 law!"the importance of the purpose of the limitation;" = true := by decide +kernel
/-- s36: “the nature and extent of the limitation;” -/
theorem anchor_s36_1c : s36.text.has 381 law!"the nature and extent of the limitation;" = true := by decide +kernel
/-- s36: “the relation between the limitation and its purpose; and” -/
theorem anchor_s36_1d : s36.text.has 426 law!"the relation between the limitation and its purpose; and" = true := by decide +kernel
/-- s36: “less restrictive means to achieve the purpose.” -/
theorem anchor_s36_1e : s36.text.has 487 law!"less restrictive means to achieve the purpose." = true := by decide +kernel
/-- s36: “Except as provided in subsection (1) or in any other provision of the Constitution, no law may limit any right entrenched in the Bill of Rights.” -/
theorem anchor_s36_2 : s36.text.has 538 law!"Except as provided in subsection (1) or in any other provision of the Constitution, no law may limit any right entrenched in the Bill of Rights." = true := by decide +kernel
/-- s7: “The rights in the Bill of Rights are subject to the limitations contained or referred to in section 36, or elsewhere in the Bill.” -/
theorem anchor_s7_3 : s7.text.has 292 law!"The rights in the Bill of Rights are subject to the limitations contained or referred to in section 36, or elsewhere in the Bill." = true := by decide +kernel
/-- s37: “A state of emergency may be declared only in terms of an Act of Parliament, and only when—” -/
theorem anchor_s37_1 : s37.text.has 4 law!"A state of emergency may be declared only in terms of an Act of Parliament, and only when—" = true := by decide +kernel
/-- s37: “for no more than 21 days from the date of the declaration, unless the National Assembly resolves to extend the declaration.” -/
theorem anchor_s37_2b_21 : s37.text.has 478 law!"for no more than 21 days from the date of the declaration, unless the National Assembly resolves to extend the declaration." = true := by decide +kernel
/-- s37: “The Assembly may extend a declaration of a state of emergency for no more than three months at a time.” -/
theorem anchor_s37_2b_3m : s37.text.has 602 law!"The Assembly may extend a declaration of a state of emergency for no more than three months at a time." = true := by decide +kernel
/-- s37: “The first extension of the state of emergency must be by a resolution adopted with a supporting vote of a majority of the members of the Assembly.” -/
theorem anchor_s37_2b_first : s37.text.has 705 law!"The first extension of the state of emergency must be by a resolution adopted with a supporting vote of a majority of the members of the Assembly." = true := by decide +kernel
/-- s37: “Any subsequent extension must be by a resolution adopted with a supporting vote of at least 60 per cent of the members of the Assembly.” -/
theorem anchor_s37_2b_later : s37.text.has 852 law!"Any subsequent extension must be by a resolution adopted with a supporting vote of at least 60 per cent of the members of the Assembly." = true := by decide +kernel
/-- s37: “the derogation is strictly required by the emergency; and” -/
theorem anchor_s37_4a : s37.text.has 1515 law!"the derogation is strictly required by the emergency; and" = true := by decide +kernel
/-- s37: “any derogation from this section; or” -/
theorem anchor_s37_5b : s37.text.has 2118 law!"any derogation from this section; or" = true := by decide +kernel
/-- s37: “Section 10 | Human Dignity | Entirely” -/
theorem anchor_s37_table_10 : s37.text.has 2503 law!"Section 10 | Human Dignity | Entirely" = true := by decide +kernel
/-- s37: “Section 11 | Life | Entirely” -/
theorem anchor_s37_table_11 : s37.text.has 2541 law!"Section 11 | Life | Entirely" = true := by decide +kernel
/-- s37: “Section 9 | Equality | With respect to unfair discrimination solely on the grounds of race, colour, ethnic or social origin, sex, religion or language.” -/
theorem anchor_s37_table_9 : s37.text.has 2351 law!"Section 9 | Equality | With respect to unfair discrimination solely on the grounds of race, colour, ethnic or social origin, sex, religion or language." = true := by decide +kernel
/-- s37: “the rights in paragraphs (a) to (o) of subsection (3), excluding paragraph (d)” -/
theorem anchor_s37_table_35_3 : s37.text.has 3099 law!"the rights in paragraphs (a) to (o) of subsection (3), excluding paragraph (d)" = true := by decide +kernel
/-- s37: “no later than 10 days after the date the person was detained” -/
theorem anchor_s37_6e : s37.text.has 4211 law!"no later than 10 days after the date the person was detained" = true := by decide +kernel
/-- s43: “of the national sphere of government is vested in Parliament, as set out in section 44;” -/
theorem anchor_s43 : s43.text.has 50 law!"of the national sphere of government is vested in Parliament, as set out in section 44;" = true := by decide +kernel
/-- s43: “of the provincial sphere of government is vested in the provincial legislatures, as set out in section 104; and” -/
theorem anchor_s43b : s43.text.has 142 law!"of the provincial sphere of government is vested in the provincial legislatures, as set out in section 104; and" = true := by decide +kernel
/-- s43: “of the local sphere of government is vested in the Municipal Councils, as set out in section 156.” -/
theorem anchor_s43c : s43.text.has 258 law!"of the local sphere of government is vested in the Municipal Councils, as set out in section 156." = true := by decide +kernel
/-- s85: “The executive authority of the Republic is vested in the President.” -/
theorem anchor_s85_1 : s85.text.has 4 law!"The executive authority of the Republic is vested in the President." = true := by decide +kernel
/-- s125: “The executive authority of a province is vested in the Premier of that province.” -/
theorem anchor_s125_1 : s125.text.has 4 law!"The executive authority of a province is vested in the Premier of that province." = true := by decide +kernel
/-- s151: “The executive and legislative authority of a municipality is vested in its Municipal Council.” -/
theorem anchor_s151_2 : s151.text.has 141 law!"The executive and legislative authority of a municipality is vested in its Municipal Council." = true := by decide +kernel
/-- s165: “The judicial authority of the Republic is vested in the courts.” -/
theorem anchor_s165_1 : s165.text.has 4 law!"The judicial authority of the Republic is vested in the courts." = true := by decide +kernel
/-- s165: “No person or organ of state may interfere with the functioning of the courts.” -/
theorem anchor_s165_3 : s165.text.has 226 law!"No person or organ of state may interfere with the functioning of the courts." = true := by decide +kernel
/-- s87: “When elected President, a person ceases to be a member of the National Assembly” -/
theorem anchor_s87 : s87.text.has 0 law!"When elected President, a person ceases to be a member of the National Assembly" = true := by decide +kernel
/-- s86: “the National Assembly must elect a woman or a man from among its members to be the President.” -/
theorem anchor_s86_1 : s86.text.has 87 law!"the National Assembly must elect a woman or a man from among its members to be the President." = true := by decide +kernel
/-- s6: “Afrikaans, South African Sign Language, English” -/
theorem anchor_s6_1 : s6.text.has 104 law!"Afrikaans, South African Sign Language, English" = true := by decide +kernel

end RsaLean
