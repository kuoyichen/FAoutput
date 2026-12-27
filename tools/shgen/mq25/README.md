# MQ-25A Stingray (MQ25.SH / _MQ25.PIC / MQ25.PT)

Kuoyi 2026-12-27: new aircraft (FA has none), built from scratch with ww2auto; left wing carries the KA-6D buddy
refueling pod drawn in the SH (same pod, hose and KC-130 behaviour as SH/KA6D.SH), right wing a pylon + drop tank.

* Spec `tools/shgen/ww2auto/specs/MQ25.py`, PT `ww2auto/pt/MQ25.json` (base PT/KA6D.PT, estimated real data) +
  `pt/MQ25_env.cjs` (landing-feel rule, slow mode: real stall 200 fps kept, PLANE[31] = 0.3 x stall).
* `bash build.sh N [OUTROOT]` -> OUTROOT/MQ25/vN (default /mnt/project-files/mq25): ww2auto make.sh (static at rest,
  fold_static, hook, PT, preview / overlay / check, shadow MQ25_S, wrecks MQ25_A..D + _MQ25W.PIC), zero_area_fix,
  then `buddy_pod.py --always --split 1,15,-105` (pod at x -30, top -5, fwd -9 on the left pylon, PT hp 3 = its fuel).
* New generator options: `ROOT_FLOW` (ww2auto / u2_core: flow root `F0 push PLANE push thunk ret`, PLANE = gosub
  model + F0 jump back to root+18) so buddy_pod.py's flow-root mode can draw the pod before / after the plane;
  buddy_pod.py follows the u2_core `38` trailer jump, works without an f18_stores SUB (`--always` only) and takes
  `--split nx,nu,d` (tilted eye plane for wing pods).  Without these options old builds are byte-identical
  (KA6D_3 md5 d2773d83, F23 generator output checked).
* Test: `python3 tools/shgen/buddy_pod_test.py /tmp/ww2auto/MQ25/nopod.SH --st 3 --at=-30,-5,-9 --always`.
* Unmanned: no canopy / pilot (CK = None).  Ailerons sit on the folding panel -> painted, not moving (ww2auto fold
  rule, as F9F); inner flaps and the all-moving V tails (ruddervators) move, static at rest.
