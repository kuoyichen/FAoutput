# Ship wrecks like stock WASP_A (Kuoyi 2026-12-15)
Stock WASP_A.SH is WASP.SH's own hull with a burnt texture. Our wrecks do the same:
- essex_build-based ships (ESSEX, SHOK, KAGA, INVINC, ELIZ, KUZN):
  `python3 ship_wreck.py ../invincible/<x>_build.py <NAME> ../../../PIC/_<NAME>.PIC outdir`
  (SHIP_WRECK hook in essex_build.lod_blob -> wreck_remap: two ~100 vu zones of the flight deck at 33%/68% of its length
  get u16 UVs into two new 256x128 burnt tiles under the PIC; base image sampled from the original deck). ESSEX drops its
  5" barrels in the wreck (rel16 room). Texture _<NAME>_A.PIC, or _<NAME6>W.PIC if that breaks 8.3 (INVINC -> _INVINCW).
- ww2cv carriers: CV_WRECK=1 (cv_make.sh does it), same painting; hi-res camo ships also get soot on their unique side strips.
Not done: ARLE / TICON (not flight-deck ships; they keep their _A wrecks).
