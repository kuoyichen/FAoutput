// usage: node scan_rest.cjs [SH ...]   (no args = every SH named by a repo PT/ file)
// Lists every C4 part that is still DRAWN through C4 in level flight (AI, 1 G, gear up, all controls neutral)
// and which control variable moves it. Rule: [fa-static-at-rest-rule] = moving parts must be static at rest.
const fs=require('fs'),path=require('path');
const R=path.join(__dirname,'..','..','..');
const F=require('./flow.cjs');const {S}=require('./states.cjs');
const shs={};for(const f of fs.readdirSync(R+'/SH'))shs[f.toUpperCase()]=f;
let list=process.argv.slice(2).map(s=>s.toUpperCase());
if(!list.length){const set=new Set();for(const p of fs.readdirSync(R+'/PT')){if(!/\.PT$/i.test(p))continue;
  const m=fs.readFileSync(R+'/PT/'+p,'latin1').match(/:shape\s*\r?\n\s*string\s+"([^"]+)"/i);if(m)set.add(m[1].toUpperCase());}list=[...set].sort();}
const fl={speed:400,g:256,alt:5000,agl:5000};const b={_PLgearDown:0};
const VR=0x5451e8,VP=0x5451ec;
const ST={pitch:{p:1,mem:{[VP]:[200,4]}},roll:{p:1,mem:{[VR]:[200,4]}},G:{g:1024},rudder:{v:{_PLrudder:1}},
 canard:{v:{_PLcanardPos:8000}},swing:{v:{_PLswingWing:8000}},vt:{v:{_PLvtAngle:8192}},vtOn:{v:{_PLvtOn:1}},
 bay:{v:{_PLbayOpen:1,_PLbayDoorPos:16000}},flap:{v:{_PLleftFlap:8000,_PLrightFlap:8000}},brake:{v:{_PLbrake:1}},park:{park:1}};
for(const s of list){const f=shs[s];if(!f){console.log(s,'not in SH/');continue;}
 const u8=new Uint8Array(fs.readFileSync(R+'/SH/'+f));const run=o=>F.run(u8,o);
 const base=run({obj:fl,vars:b});const L=[];
 base.insts.slice(1).forEach((I,i)=>{const nf=base.faces.filter(x=>x.inst===i+1).length;if(nf)L.push({at:I.at,pos:I.pos.join(','),rot:I.rot.join(','),nf});});
 if(!L.length)continue;
 const by={};for(const [k,o] of Object.entries(ST)){const r=o.park?run(S.park):run({obj:{...fl,player:!!o.p,g:o.g||256},vars:{...b,...(o.v||{})},mem:o.mem});
  by[k]=new Map(r.insts.slice(1).map(I=>[I.at,I.rot.join(',')]));}
 for(const e of L){const d=Object.keys(ST).filter(k=>by[k].has(e.at)&&by[k].get(e.at)!==e.rot);
  console.log(s.padEnd(11),e.at.toString(16).padEnd(5),('pos '+e.pos).padEnd(17),('rest '+e.rot).padEnd(16),'faces',String(e.nf).padEnd(4),d.length?'moves with: '+d.join(','):'(fixed C4, no control moves it)');}}
