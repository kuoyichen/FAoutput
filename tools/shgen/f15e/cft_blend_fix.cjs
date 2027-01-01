// F15E_9 (2026-12-24): fix-up of Kuoyi's hand-blended conformal tanks (front/rear tapered into the intake wall x=+-16).
// Input = his F15E.SH, or F15E_8 / F15I_6 (same vertex/face layout): his 24 CFT moves are applied first. Usage: node cft_blend_fix.cjs IN.SH OUT.SH
//  - front: tip 731/763 up 1 -> -1, 732/764 up -5 -> -3: the top/outer quads were twisted (best-fit plane off by 1.0 unit),
//    now <= 0.5 like the rest of the model.
//  - rear: ring 748-753 (780-785) all on the wall x=+-16 with no duplicate points (was 2 pairs of identical points and a
//    1-unit sliver cap = thin-face crash risk).
//  - caps 0xc50a/0xc298 (front, now lying in the wall plane, concave) and 0xc525/0xc2b3 (rear sliver) skipped (38 rel16).
// Planes of touched faces are recomputed by core.buildFile. Offsets are F15E_8-based; check the vertex ids before reuse.
const S=require('../f15/core.cjs'),fs=require('fs');
const [,,inF,outF]=process.argv;
const M=S.parseModel(new Uint8Array(fs.readFileSync(inF)));
// Kuoyi's 24 hand-moved CFT points (his F15E.SH vs F15E_8), so the same fix-up runs on F15E_8 / F15I_6 too
const K={"730":[-16,48,-2],"731":[-16,57,1],"732":[-16,54,-5],"733":[-16,51,-9],"734":[-17,48,-10],"735":[-16,48,-10],"744":[-22,-34,-4],"745":[-21,-34,-9],"749":[-16,-44,-2],"750":[-17,-44,-5],"751":[-17,-44,-9],"752":[-16,-44,-11],"762":[16,48,-2],"763":[16,57,1],"764":[16,54,-5],"765":[16,51,-9],"766":[17,48,-10],"767":[16,48,-10],"776":[22,-34,-4],"777":[21,-34,-9],"781":[16,-44,-2],"782":[17,-44,-5],"783":[17,-44,-9],"784":[16,-44,-11]};
const L={731:[-16,57,-1],732:[-16,54,-3],749:[-16,-44,-3],750:[-16,-44,-5],751:[-16,-44,-9],752:[-16,-44,-10]};
const map={}; for(const [k,p] of Object.entries(K)) map[k]=p; for(const [k,p] of Object.entries(L)){map[k]=p; map[+k+32]=[-p[0],p[1],p[2]];}
for(const v of M.verts){const q=map[v.id]; if(q){console.log(v.id,v.p.join(','),'->',q.join(',')); v.p=q.slice();}}
for(const f of M.faces) if([0xc525,0xc2b3,0xc50a,0xc298].includes(f.o)) f.del=true;
const r=S.buildFile(M);fs.writeFileSync(outF,r.bytes);console.log(JSON.stringify(r.report));
