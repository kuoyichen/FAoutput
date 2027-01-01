# F-14 stabilators slid outboard (2026-12-19, F14.SH only)
Kuoyi (cockpit rear view): the stab root edge runs too far into the fuselage; "整片尾翼應該再往外移（翼根離機身遠一點）".
`tools/shgen/f14_stab_root.py SH/F14.SH OUT N --all` adds N to |x| of all six main-LOD stab vertices (pivot x 0, so the
whole stab slides outboard, shape and pivot unchanged; tails 3 units forward kept).
- F14_20.SH: +1 (root x 22..23, tip 50)
- F14_21.SH: +2 (root x 23..24, tip 51)
- F14_22.SH: +3 (root x 24..25, tip 52)
Body side at stab level: x 22 (fwd -21..-32) -> 21.2 (fwd -45). test_sh_flow exact, sh_empty82 OK. Other F-14s untouched.
