// node verify.cjs ORIG.SH NEW.SH TARGETS.json c4hex,c4hex...  : compare drawn faces in many states
const F=require('./flow.cjs');const fs=require('fs');
const [a,b,tj,list]=process.argv.slice(2);
const A=new Uint8Array(fs.readFileSync(a)),B=new Uint8Array(fs.readFileSync(b));
const tg=new Set((list||'').split(',').filter(Boolean).map(x=>parseInt(x,16)));
const VR=0x5451e8,VP=0x5451ec;const fl={speed:400,g:256,alt:5000,agl:5000};
const S={
 ai:{obj:fl,vars:{_PLgearDown:0}}, aiG:{obj:{...fl,g:1024},vars:{_PLgearDown:0}}, aiGs:{obj:{...fl,g:258},vars:{_PLgearDown:0}},
 p0:{obj:{...fl,player:true},vars:{_PLgearDown:0}},
 pPs:{obj:{...fl,player:true},vars:{_PLgearDown:0},mem:{[VP]:[8,4]}},
 pP:{obj:{...fl,player:true},vars:{_PLgearDown:0},mem:{[VP]:[200,4]}},
 pPn:{obj:{...fl,player:true},vars:{_PLgearDown:0},mem:{[VP]:[-150>>>0,4]}},
 pR:{obj:{...fl,player:true},vars:{_PLgearDown:0},mem:{[VR]:[200,4]}},
 pRn:{obj:{...fl,player:true},vars:{_PLgearDown:0},mem:{[VR]:[-256>>>0,4]}},
 pY:{obj:{...fl,player:true},vars:{_PLgearDown:0,_PLrudder:1}},
 pYm:{obj:{...fl,player:true},vars:{_PLgearDown:0,_PLrudder:65535}},
 park:{obj:{speed:0,g:256,alt:17,agl:0},vars:{_PLgearDown:1},clock:600000},
 menu:{obj:false},
};
const eyes=[[4000,2500,6000],[-3000,-800,-2000],[200,3000,-500],[-60,20,-300]];
const TOL=+(process.env.VERIFY_TOL||1.3);  // ww2auto: gull / dihedral ailerons snap up to ~1.5 units (VERIFY_TOL)
let bad=0,tot=0;const paths={};
for(const [k,o] of Object.entries(S)) for(const eye of eyes){
  const RA=F.run(A,{...o,eye}),RB=F.run(B,{...o,eye});
  if(RB.error||RB.unknown.length||!RB.x86.every(x=>x.ok)){console.log('B ERROR',k,RB.error,RB.unknown.slice(0,3),RB.x86.filter(x=>!x.ok).slice(0,3));bad++;continue;}
  const key=f=>f.o+'#'+f.pts.length;
  const mA=new Map();for(const f of RA.faces){const kk=key(f);if(!mA.has(kk))mA.set(kk,[]);mA.get(kk).push(f);}
  const mB=new Map();for(const f of RB.faces){const kk=key(f);if(!mB.has(kk))mB.set(kk,[]);mB.get(kk).push(f);}
  if(RA.faces.length!==RB.faces.length){console.log('count',k,RA.faces.length,RB.faces.length);bad++;}
  for(const [kk,la] of mA){const lb=mB.get(kk)||[];if(la.length!==lb.length){console.log('missing',k,kk,la.length,lb.length);bad++;continue;}
    // match each A face to the closest B face of the same record
    for(const fa of la){let best=1e9;for(const fb of lb){let m=0;fa.pts.forEach((p,i)=>{const q=fb.pts[i];if(!p||!q){m=1e9;return;}m=Math.max(m,Math.hypot(p[0]-q[0],p[1]-q[1],p[2]-q[2]));});best=Math.min(best,m);}
      tot++; if(best>TOL){bad++; if(bad<12) console.log('moved',k,eye.join(','),fa.o.toString(16),best.toFixed(2));}}
  }
  // which path each target took in B
  const chain=i=>{const s=[];while(i>0){s.push(RB.insts[i].at);i=RB.insts[i].parent;}return s;};
  const chainA=i=>{const s=[];while(i>0){s.push(RA.insts[i].at);i=RA.insts[i].parent;}return s;};
  for(const t of tg){const offs=new Set(RA.faces.filter(f=>chainA(f.inst).includes(t)).map(f=>f.o));
    const fb=RB.faces.filter(f=>offs.has(f.o));const par=RA.faces.find(f=>chainA(f.inst).includes(t));
    const depthA=par?chainA(par.inst).indexOf(t):0; // number of C4s below the target in A
    const dyn=fb.some(f=>chain(f.inst).length>chainA(par.inst).length-1);
    paths[k]=paths[k]||{};paths[k][t.toString(16)]=offs.size?(dyn?'C4':'static'):'-';}
}
console.log(b,'faces compared',tot,'bad',bad);
const P={};for(const [k,v] of Object.entries(paths)) P[k]=Object.values(v).join('');
console.log('paths', JSON.stringify(paths));
process.exit(bad?1:0);
