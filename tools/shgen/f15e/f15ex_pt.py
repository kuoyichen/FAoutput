#!/usr/bin/env python3
"""F15EX.PT (Kuoyi 2026-12-25): F-15EX Eagle II = PT/F15E.PT (same f15e stations) with the newest US weapons and no tanks.
JT names follow skill/FA_JT_weapons.MD (several files are another weapon than the name says):
  hp3 gun        M61.JT     M61A1 20 mm (512 rounds as the F-15E)
  hp4 centreline GBU29.JT   GBU-31 JDAM x1
  hp5 CFT        GAU13.JT   GBU-39 SDB x4 rack, 4 racks (16 SDB)
  hp6 wing       GBU29.JT   GBU-31 JDAM x2 (instead of the F500 tanks)
  hp7 inner rail AIM9X.JT   AIM-9X x2
  hp8 outer rail MK12.JT    AIM-120D x2
usage: f15ex_pt.py PT/F15E.PT OUT.PT"""
import sys
t = open(sys.argv[1], 'rb').read().decode('latin1').replace('\r\n', '\n')
REP = [('string "F-15E"\n', 'string "F-15EX"\n'), ('string "F-15E Strike Eagle"', 'string "F-15EX Eagle II"'),
       ('string "F15E.PT"', 'string "F15EX.PT"'), ('string "f15e.SH"', 'string "f15ex.SH"')]
TN = {3: ('GSH30.JT', 'M61.JT'), 5: ('PAVEWAY.JT', 'GAU13.JT'), 6: ('F500.GAS', 'GBU29.JT'), 7: ('AIM9M.JT', 'AIM9X.JT'), 8: ('AIM120.JT', 'MK12.JT')}
for a, b in REP:
    assert t.count(a) == 1, a; t = t.replace(a, b)
for k, (a, b) in TN.items():
    s = ':defaultTypeName%d\n\tstring "%s"' % (k, a)
    assert t.count(s) == 1, s; t = t.replace(s, ':defaultTypeName%d\n\tstring "%s"' % (k, b))
open(sys.argv[2], 'wb').write(t.replace('\n', '\r\n').encode('latin1'))
print(sys.argv[2])
