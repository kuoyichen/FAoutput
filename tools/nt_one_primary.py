"""Ship NT rule (Kuoyi 2026-12-09, with FA_MT1 multi-target EXE): exactly ONE primary weapon
hardpoint, every other weapon hardpoint secondary (flag bit 0x2 set: $8->$a, $c->$e, $808->$80a).
Secondary hardpoints aim and fire on their own target (FA_MT1 spreads them over several
targets); the primary fires at the unit's main target. Sensor/ECM hardpoints (.SEE/.ECM) are
left alone. Keeps CRLF and everything else byte-for-byte.
usage: python3 tools/nt_one_primary.py IN.NT OUT.NT PRIMARY_HP_INDEX
"""
import re, sys
src, dst, prim = sys.argv[1], sys.argv[2], int(sys.argv[3])
t = open(src, 'rb').read().decode('latin1')
names = dict(re.findall(r':defaultTypeName(\d+)\s+string "([^"]*)"', t))
assert names.get(str(prim), '').upper().endswith('.JT'), f'hp {prim} is not a weapon: {names.get(str(prim))}'
def fix(m):
    i, flag = m.group(1), int(m.group(3), 16)
    if not names.get(i, '').upper().endswith('.JT'):
        return m.group(0)
    flag = flag & ~2 if int(i) == prim else flag | 2
    return f'{m.group(1)}{m.group(2)}${flag:x}'
t2 = re.sub(r'(?<=;-------- hardpoint )(\d+)([^\n]*\n\s+word )\$([0-9a-fA-F]+)', fix, t)
open(dst, 'wb').write(t2.encode('latin1'))
for i, f in re.findall(r';-------- hardpoint (\d+)[^\n]*\n\s+word (\$\w+)', t2):
    print(i, f, names.get(i))
