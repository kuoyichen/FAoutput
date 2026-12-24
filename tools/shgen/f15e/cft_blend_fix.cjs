// F15E_9 (2026-12-24): fix-up of Kuoyi's hand-blended conformal tanks (front/rear tapered into the intake wall x=+-16).
// Input = his C:\Temp\FAoutput\F15\F15E.SH (F15E_8 + 24 CFT points moved). Usage: node cft_blend_fix.cjs IN.SH OUT.SH
//  - front: tip 731/763 up 1 -> -1, 732/764 up -5 -> -3: the top/outer quads were twisted (best-fit plane off by 1.0 unit),
//    now <= 0.5 like the rest of the model.
//  - rear: ring 748-753 (780-785) all on the wall x=+-16 with no duplicate points (was 2 pairs of identical points and a
//    1-unit sliver cap = thin-face crash risk).
//  - caps 0xc50a/0xc298 (front, now lying in the wall plane, concave) and 0xc525/0xc2b3 (rear sliver) skipped (38 rel16).
// Planes of touched faces are recomputed by core.buildFile. Offsets are F15E_8-based; check the vertex ids before reuse.
const S=require('../f15/core.cjs'),fs=require('fs');
const [,,inF,outF]=process.argv;
const M=S.parseModel(new Uint8Array(fs.readFileSync(inF)));
const L={731:[-16,57,-1],732:[-16,54,-3],749:[-16,-44,-3],750:[-16,-44,-5],751:[-16,-44,-9],752:[-16,-44,-10]};
const map={}; for(const [k,p] of Object.entries(L)){map[k]=p; map[+k+32]=[-p[0],p[1],p[2]];}
for(const v of M.verts){const q=map[v.id]; if(q){console.log(v.id,v.p.join(','),'->',q.join(',')); v.p=q.slice();}}
for(const f of M.faces) if([0xc525,0xc2b3,0xc50a,0xc298].includes(f.o)) f.del=true;
const r=S.buildFile(M);fs.writeFileSync(outF,r.bytes);console.log(JSON.stringify(r.report));
