"""Every .reloc entry must sit on a push imm32 / absolute dword whose value is an address inside the SH image."""
import sys, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools', 'shgen'))
import f22_cs
from sh_subdivide import pe_sections
d = open(sys.argv[1], 'rb').read(); pe, opt, secs = pe_sections(d)
code = next(s for s in secs if s['name'] == 'CODE'); c = d[code['ro']:code['ro'] + code['vs']]
img = max(s['va'] + s['vs'] for s in secs)
bad = []
R = sorted(f22_cs.relocs_of(d))
for o in R:
    v = struct.unpack_from('<I', c, o)[0] if 0 <= o <= len(c) - 4 else None
    if v is None or not (0x1000 <= v < img): bad.append((hex(o), v and hex(v)))
print(sys.argv[1], 'relocs', len(R), 'bad', bad[:10]); sys.exit(1 if bad else 0)
