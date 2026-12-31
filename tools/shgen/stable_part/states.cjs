const F=require('./flow.cjs');const fs=require('fs');
const VR=0x5451e8,VP=0x5451ec;
const fl={speed:400,g:256,alt:5000,agl:5000};
const S={
 ai:{obj:fl,vars:{_PLgearDown:0}},
 aiG:{obj:{...fl,g:1024},vars:{_PLgearDown:0}},
 p0:{obj:{...fl,player:true},vars:{_PLgearDown:0}},
 pP:{obj:{...fl,player:true},vars:{_PLgearDown:0},mem:{[VP]:[200,4]}},
 pR:{obj:{...fl,player:true},vars:{_PLgearDown:0},mem:{[VR]:[200,4]}},
 pY:{obj:{...fl,player:true},vars:{_PLgearDown:0,_PLrudder:1}},
 pYm:{obj:{...fl,player:true},vars:{_PLgearDown:0,_PLrudder:65535}},
 pF:{obj:{...fl,player:true},vars:{_PLgearDown:0,_PLleftFlap:65535,_PLrightFlap:65535}},   // ww2auto FLAP (2026-12-17)
 pC:{obj:{...fl,player:true},vars:{_PLgearDown:0,_PLcanardPos:8000}},   // canard / TV paddles (2026-12-31 F22 ATF F29 F31)
 pV:{obj:{...fl,player:true},vars:{_PLgearDown:0,_PLvtAngle:8192}},    // F35B swivel nozzle, V22 nacelles (2026-12-31)
 park:{obj:{speed:0,g:256,alt:17,agl:0},vars:{_PLgearDown:1},clock:600000},
};
const CTL=['ai','aiG','p0','pP','pR','pY','pYm','pF','pC','pV'];
function survey(u8){const O={};for(const [k,o] of Object.entries(S)) O[k]=F.run(u8,o);
 const m=new Map();
 for(const [k,R] of Object.entries(O)) R.insts.slice(1).forEach((I,i)=>{if(!m.has(I.at))m.set(I.at,{at:I.at,pos:I.pos,nf:0,rots:{},parent:R.insts[I.parent].at});const e=m.get(I.at);e.rots[k]=I.rot.join(',');e.nf=Math.max(e.nf,R.faces.filter(f=>f.inst===i+1).length);});
 for(const e of m.values()){const ctl=CTL.map(k=>e.rots[k]).filter(Boolean);e.ctl=new Set(ctl).size>1;e.fold=!!(e.rots.ai&&e.rots.park&&e.rots.ai!==e.rots.park);}
 return {O,m};}
module.exports={survey,S};
if(require.main===module){
for(const fn of process.argv.slice(2)){
 const {m}=survey(new Uint8Array(fs.readFileSync(fn)));
 console.log('==',fn);
 for(const e of m.values()) if(e.ctl||e.fold) console.log(' ',(e.ctl?'CTL ':'')+(e.fold?'PARK ':''),e.at.toString(16),'par',e.parent.toString(16),'pos',e.pos.join(','),'nf',e.nf,Object.entries(e.rots).map(([k,v])=>k+':'+v).join(' '));
}}
