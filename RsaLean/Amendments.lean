import RsaLean.Eighteenth
/-! The amendment Acts as dated changes. Generated from data/amendments.json; every date carries its source there. `commenced = none` means we have not yet found the proclamation. -/

namespace RsaLean
open LawLean

/-- Constitution First Amendment Act, 1997 (Act 35 of 1997). -/
def amendment1 : Amendment where
  n := 1
  actNo := 35
  year := 1997
  assent := 19970828
  commenced := some 19970204
  changes := [{ target := key!"s90", op := .amend, actSection := 1 },
    { target := key!"sch2", op := .amend, actSection := 2 },
    { target := key!"sch6", op := .amend, actSection := 3 }]

/-- Constitution Second Amendment Act, 1998 (Act 65 of 1998). -/
def amendment2 : Amendment where
  n := 2
  actNo := 65
  year := 1998
  assent := 19980928
  commenced := some 19981007
  changes := [{ target := key!"s159", op := .amend, actSection := 1 },
    { target := key!"s178", op := .amend, actSection := 2 },
    { target := key!"s196", op := .amend, actSection := 3 },
    { target := key!"sch6", op := .amend, actSection := 4 },
    { target := key!"s181", op := .amend, actSection := 4 },
    { target := key!"s184", op := .amend, actSection := 4 },
    { target := key!"s185", op := .amend, actSection := 4 },
    { target := key!"s193", op := .amend, actSection := 4 },
    { target := key!"sch6", op := .amend, actSection := 4 }]

/-- Constitution Third Amendment Act, 1998 (Act 87 of 1998). -/
def amendment3 : Amendment where
  n := 3
  actNo := 87
  year := 1998
  assent := 19981020
  commenced := some 19981030
  changes := [{ target := key!"s157", op := .amend, actSection := 1 }]

/-- Constitution Fourth Amendment Act, 1999 (Act 3 of 1999). -/
def amendment4 : Amendment where
  n := 4
  actNo := 3
  year := 1999
  assent := 19990317
  commenced := some 19990319
  changes := [{ target := key!"s108", op := .amend, actSection := 1 },
    { target := key!"sch3", op := .amend, actSection := 2 }]

/-- Constitution Fifth Amendment Act, 1999 (Act 2 of 1999). -/
def amendment5 : Amendment where
  n := 5
  actNo := 2
  year := 1999
  assent := 19990317
  commenced := some 19990319
  changes := [{ target := key!"s49", op := .amend, actSection := 1 },
    { target := key!"s221", op := .amend, actSection := 2 }]

/-- Constitution Sixth Amendment Act, 2001 (Act 34 of 2001). -/
def amendment6 : Amendment where
  n := 6
  actNo := 34
  year := 2001
  assent := 20011120
  commenced := some 20011121
  changes := [{ target := key!"s51", op := .amend, actSection := 1 },
    { target := key!"s52", op := .amend, actSection := 2 },
    { target := key!"s54", op := .substitute, actSection := 3 },
    { target := key!"s58", op := .amend, actSection := 4 },
    { target := key!"s64", op := .amend, actSection := 5 },
    { target := key!"s86", op := .amend, actSection := 6 },
    { target := key!"s93", op := .substitute, actSection := 7 },
    { target := key!"s110", op := .amend, actSection := 8 },
    { target := key!"s111", op := .amend, actSection := 9 },
    { target := key!"s128", op := .amend, actSection := 10 },
    { target := key!"s167", op := .amend, actSection := 11 },
    { target := key!"s168", op := .amend, actSection := 12 },
    { target := key!"s174", op := .amend, actSection := 13 },
    { target := key!"s175", op := .amend, actSection := 14 },
    { target := key!"s176", op := .amend, actSection := 15 },
    { target := key!"s178", op := .amend, actSection := 16 },
    { target := key!"s230A", op := .insert, actSection := 17 },
    { target := key!"sch2", op := .substitute, actSection := 18 },
    { target := key!"sch3", op := .amend, actSection := 19 },
    { target := key!"sch6", op := .amend, actSection := 20 }]

/-- Constitution Seventh Amendment Act, 2001 (Act 61 of 2001). -/
def amendment7 : Amendment where
  n := 7
  actNo := 61
  year := 2001
  assent := 20011207
  commenced := some 20020426
  changes := [{ target := key!"s73", op := .amend, actSection := 1 },
    { target := key!"s77", op := .substitute, actSection := 2 },
    { target := key!"s120", op := .substitute, actSection := 3 },
    { target := key!"s216", op := .amend, actSection := 4 },
    { target := key!"s217", op := .amend, actSection := 5 },
    { target := key!"s221", op := .amend, actSection := 6 },
    { target := key!"s226", op := .amend, actSection := 7 },
    { target := key!"s228", op := .amend, actSection := 8 },
    { target := key!"s230", op := .substitute, actSection := 9 }]

/-- Constitution Eighth Amendment Act, 2002 (Act 18 of 2002). -/
def amendment8 : Amendment where
  n := 8
  actNo := 18
  year := 2002
  assent := 20020619
  commenced := some 20020620
  changes := [{ target := key!"s157", op := .amend, actSection := 1 },
    { target := key!"sch6A", op := .insert, actSection := 2 }]

/-- Constitution Ninth Amendment Act, 2002 (Act 21 of 2002). -/
def amendment9 : Amendment where
  n := 9
  actNo := 21
  year := 2002
  assent := 20020619
  commenced := some 20020620
  changes := [{ target := key!"s61", op := .amend, actSection := 1 },
    { target := key!"s62", op := .amend, actSection := 2 },
    { target := key!"sch3", op := .amend, actSection := 3 }]

/-- Constitution Tenth Amendment Act, 2003 (Act 2 of 2003). -/
def amendment10 : Amendment where
  n := 10
  actNo := 2
  year := 2003
  assent := 20030319
  commenced := some 20030320
  changes := [{ target := key!"s46", op := .amend, actSection := 1 },
    { target := key!"s106", op := .amend, actSection := 2 },
    { target := key!"sch6A", op := .amend, actSection := 3 },
    { target := key!"sch6A", op := .insert, actSection := 4 }]

/-- Constitution Eleventh Amendment Act, 2003 (Act 3 of 2003). -/
def amendment11 : Amendment where
  n := 11
  actNo := 3
  year := 2003
  assent := 20030409
  commenced := some 20030711
  changes := [{ target := key!"s76", op := .amend, actSection := 1 },
    { target := key!"s100", op := .amend, actSection := 2 },
    { target := key!"s103", op := .amend, actSection := 3 },
    { target := key!"s139", op := .substitute, actSection := 4 }]

/-- Constitution Twelfth Amendment Act of 2005 (no Act number (cited by its short title)). -/
def amendment12 : Amendment where
  n := 12
  actNo := 0
  year := 2005
  assent := 20051222
  commenced := some 20060301
  changes := [{ target := key!"s103", op := .substitute, actSection := 1 },
    { target := key!"s155", op := .amend, actSection := 2 },
    { target := key!"s157", op := .amend, actSection := 3 },
    { target := key!"sch1A", op := .insert, actSection := 4 }]

/-- Constitution Thirteenth Amendment Act of 2007 (Act 23 of 2007). -/
def amendment13 : Amendment where
  n := 13
  actNo := 23
  year := 2007
  assent := 20071213
  commenced := some 20071214
  changes := [{ target := key!"sch1A", op := .amend, actSection := 1 }]

/-- Constitution Fourteenth Amendment Act of 2008 (no Act number (cited by its short title)). -/
def amendment14 : Amendment where
  n := 14
  actNo := 0
  year := 2008
  assent := 20090106
  commenced := some 20090417
  changes := [{ target := key!"s61", op := .amend, actSection := 1 },
    { target := key!"s62", op := .amend, actSection := 2 },
    { target := key!"s105", op := .amend, actSection := 3 },
    { target := key!"s106", op := .amend, actSection := 4 },
    { target := key!"sch3", op := .amend, actSection := 5 },
    { target := key!"sch6A", op := .repeal, actSection := 6 }]

/-- Constitution Fifteenth Amendment Act of 2008 (no Act number (cited by its short title)). -/
def amendment15 : Amendment where
  n := 15
  actNo := 0
  year := 2008
  assent := 20090106
  commenced := some 20090417
  changes := [{ target := key!"s46", op := .amend, actSection := 1 },
    { target := key!"s47", op := .amend, actSection := 2 },
    { target := key!"s157", op := .amend, actSection := 3 },
    { target := key!"s158", op := .amend, actSection := 4 },
    { target := key!"sch6B", op := .repeal, actSection := 5 }]

/-- Constitution Sixteenth Amendment Act of 2009 (no Act number (cited by its short title)). -/
def amendment16 : Amendment where
  n := 16
  actNo := 0
  year := 2009
  assent := 20090325
  commenced := some 20090403
  changes := [{ target := key!"sch1A", op := .amend, actSection := 1 }]

/-- Constitution Seventeenth Amendment Act of 2012 (no Act number (cited by its short title)). -/
def amendment17 : Amendment where
  n := 17
  actNo := 0
  year := 2012
  assent := 20130201
  commenced := some 20130823
  changes := [{ target := key!"s165", op := .amend, actSection := 1 },
    { target := key!"s166", op := .amend, actSection := 2 },
    { target := key!"s167", op := .amend, actSection := 3 },
    { target := key!"s168", op := .amend, actSection := 4 },
    { target := key!"s169", op := .substitute, actSection := 5 },
    { target := key!"s170", op := .substitute, actSection := 6 },
    { target := key!"s172", op := .amend, actSection := 7 },
    { target := key!"s173", op := .substitute, actSection := 8 },
    { target := key!"s175", op := .substitute, actSection := 9 },
    { target := key!"s178", op := .amend, actSection := 10 }]

/-- Constitution Eighteenth Amendment Act of 2023 (Act 3 of 2023). -/
def amendment18 : Amendment where
  n := 18
  actNo := 3
  year := 2023
  assent := 20230719
  commenced := some 20260626
  changes := [{ target := key!"s6", op := .amend, actSection := 1, edits := eighteenth_edits }]

def amendments : List Amendment := [amendment1, amendment2, amendment3, amendment4, amendment5, amendment6, amendment7, amendment8, amendment9, amendment10, amendment11, amendment12, amendment13, amendment14, amendment15, amendment16, amendment17, amendment18]

end RsaLean
