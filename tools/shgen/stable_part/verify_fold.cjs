// node verify_fold.cjs ORIG.SH NEW.SH : faces in flight / parked-folded / flaps / menu states x 5 loadouts x 6 eyes (split faces matched by their triangles)
const F=require('./flow.cjs');const fs=require('fs');
const [a,b]=process.argv.slice(2);const A=new Uint8Array(fs.readFileSync(a)),B=new Uint8Array(fs.readFileSync(b));
const VP=0x5451ec;const fl={speed:400,g:256,alt:5000,agl:5000};
const loads={none:[],rk:[null,null,['TANK',1],['MK-82',2],['B32',2]],m82:[null,null,['TANK',1],['MK-82',2],['MK-82',2]],m83:[null,null,null,['MK-83',2],['MK-83',2]],rk1:[null,null,null,null,['B32',1]]};
const base={ai:{obj:fl,vars:{_PLgearDown:0}},pP:{obj:{...fl,player:true},vars:{_PLgearDown:0},mem:{[VP]:[200,4]}},
 park:{obj:{speed:0,g:256,alt:17,agl:0},vars:{_PLgearDown:1},clock:600000},park2:{obj:{speed:0,g:256,alt:17,agl:0},vars:{_PLgearDown:1,_PLleftFlap:65535,_PLrightFlap:65535},clock:900000}};
const S={};for(const [k,o] of Object.entries(base))for(const [l,st] of Object.entries(loads))S[k+'_'+l]={...o,obj:{...o.obj,stations:st}};
S.menu={obj:false};
const eyes=[[4000,2500,6000],[-3000,-800,-2000],[200,3000,-500],[-60,20,-300],[-900,300,100],[900,-200,-50]];
let bad=0,tot=0,split=0;const paths={};
for(const [k,o] of Object.entries(S)) for(const eye of eyes){
  const RA=F.run(A,{...o,eye}),RB=F.run(B,{...o,eye});
  if(RB.error||RB.unknown.length||!RB.x86.every(x=>x.ok)){console.log('B ERROR',k,RB.error,RB.unknown.slice(0,3),RB.x86.filter(x=>!x.ok).slice(0,3));bad++;continue;}
  
  // match faces by (color, flags, n pts) with nearest geometry
  const key=f=>f.col+'/'+f.fl+'/'+f.pts.length+'/'+JSON.stringify(f.uv);
  const mB=new Map();for(const f of RB.faces){const kk=key(f);if(!mB.has(kk))mB.set(kk,[]);mB.get(kk).push(f);}
  let worst=0;
  for(const fa of RA.faces){const lb=mB.get(key(fa))||[];let best=1e9;
    for(const fb of lb){let m=0;for(let i=0;i<fa.pts.length;i++){const p=fa.pts[i],q=fb.pts[i];if(!p||!q){m=1e9;break;}m=Math.max(m,Math.hypot(p[0]-q[0],p[1]-q[1],p[2]-q[2]));}best=Math.min(best,m);}
    if(best>1.3&&fa.pts.length>3){const tri=RB.faces.filter(fb=>fb.col===fa.col&&fb.fl===fa.fl&&fb.pts.length===3&&fb.pts.every(q=>fa.pts.some(p=>Math.hypot(p[0]-q[0],p[1]-q[1],p[2]-q[2])<=1.3)));if(tri.length>=fa.pts.length-2){best=0.01;split++;}}
    tot++;worst=Math.max(worst,best);if(best>1.3){bad++;if(bad<15)console.log('moved',k,eye.join(','),fa.o.toString(16),best.toFixed(2));}}
  const wing=new Set(['1e76','1e88']);
  const n=RB.insts.filter(I=>wing.has((I.at>>>0).toString(16))).length;
  paths[k]=(paths[k]||'')+(n?'C':'s')+worst.toFixed(1)+' ';
}
console.log(b,'faces compared',tot,'bad',bad,'matched by triangles',split);for(const [k,v] of Object.entries(paths))console.log(' ',k.padEnd(10),v);
