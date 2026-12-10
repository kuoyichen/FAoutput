// B17_14.PT: B-17G armament (13 x .50 cal in 9 gun positions + 12 x 500 lb in the bay), max 12 hardpoints like stock PTs
const fs=require('fs'); const r=require('/home/user/FAoutput/tools/pt_core.js'); const P=globalThis.PTCore||r;
// usage: node b17_pt_arm.cjs in.PT out.PT   (then ctName -> "b.BI", bomber AI)
const [src,dst]=process.argv.slice(2);
const pt=P.parse(fs.readFileSync(src,'latin1'));
const S=pt.hp[0];
const gun=(x,up,fwd,slewH,slewP,limH,limP,qty)=>({flags:0x808,x,up,fwd,slewH,slewP,limH,limP,type:'T12_4.JT',wt:0,qty,loc:2,_orig:-1});
const D=182;  // FA angle units per degree
pt.hp=[S,
 gun(0,-12,52, 0,-20*D, 85*D,45*D, 730),        // chin turret, 2 guns x 365
 gun(-11,2,42, -30*D,0, 30*D,30*D, 610),        // left cheek gun
 gun(11,2,42, 30*D,0, 30*D,30*D, 610),          // right cheek gun
 gun(0,21,14, 0,30*D, 180*D,45*D, 750),         // top (Sperry) turret, 2 x 375
 gun(0,16,-45, 180*D,30*D, 30*D,30*D, 500),     // radio-room gun
 gun(0,-14,-58, 0,-45*D, 180*D,45*D, 1000),     // ball turret, 2 x 500
 gun(-11,4,-80, -90*D,0, 30*D,30*D, 600),       // left waist gun
 gun(11,4,-80, 90*D,0, 30*D,30*D, 600),         // right waist gun
 gun(0,3,-158, 180*D,0, 30*D,30*D, 1000),       // tail turret, 2 x 500
 {flags:0x15e4,x:0,up:-10,fwd:-12,slewH:0,slewP:0,limH:0,limP:0,type:'MK82.JT',wt:40,qty:6,loc:3,_orig:-1},   // bay front 6 x 500 lb
 {flags:0x15e4,x:0,up:-10,fwd:-28,slewH:0,slewP:0,limH:0,limP:0,type:'MK82.JT',wt:40,qty:6,loc:3,_orig:-1}];  // bay rear 6 x 500 lb
for (const h of pt.hp) for (const k of ['slewH','slewP','limH','limP']) if (h[k]>32760) h[k]=32760; else if (h[k]<-32760) h[k]=-32760;
fs.writeFileSync(dst,P.serialize(pt),'latin1');
const q=P.parse(fs.readFileSync(dst,'latin1'));
q.hp.forEach((h,k)=>console.log(k,'$'+h.flags.toString(16),h.x,h.up,h.fwd,h.slewH,h.slewP,h.limH,h.limP,h.type,h.wt,h.qty,h.loc));
