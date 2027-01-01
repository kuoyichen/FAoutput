// RNWY4M.SH: main runway only, cut from the smallest stock fixed-wing airfield RNWY4.SH (Kuoyi 2026-12-18:
// "找一個最小的正式機場，只留下他的主跑道，截掉滑行道等其他設施" -- for Midway / small spaces; DTSTRP is helicopter/VTOL only).
// Keeps the runway (LOD0 faces 0-4, threshold marks, centre dashes, the 4 edge markers; LOD1 runway face), deletes
// taxiways and apron, moves the origin to the runway centre, and rewrites the F2 table: solid 0x24 box = runway,
// runway points 0x11/0x12/0x28/0x29 kept, taxi points on a lane 280 ft right of the centreline, parking spots
// 0x19-0x22 in a row 280 ft left. Usage: node make.cjs IN.SH OUT.SH
const fs=require("fs"), T=__dirname+"/../../";
function loadUMD(file, req){const m={exports:{}};new Function("module","exports","require","self",fs.readFileSync(T+file,"utf8"))(m,m.exports,req||(x=>{throw new Error(x)}),undefined);return m.exports;}
const X86=loadUMD("sh_x86.js"), Flow=loadUMD("sh_flow.js",()=>X86); globalThis.SHFlow=Flow;
const Core=loadUMD("sh_editor_core.js");
const [IN,OUT]=process.argv.slice(2);
const M=Core.parseModel(new Uint8Array(fs.readFileSync(IN))), S=M.scale;      // S = 4 ft per unit
const RW={x0:-2112,x1:-1348,z0:-1200,z1:3108};                                 // stock runway (ft)
const DX=1728, DZ=-952;                                                        // ft, runway centre -> origin
let kept=0, del=0;
for(const f of M.faces){
  const P=f.refs.map(r=>M.verts[r[0]].p); const cx=P.reduce((s,p)=>s+p[0],0)/P.length*S, cz=P.reduce((s,p)=>s+p[1],0)/P.length*S;
  const tall=Math.max(...P.map(p=>p[2]))*S>20;                                // the 4 runway-edge markers
  const inside=(cx>=RW.x0&&cx<=RW.x1&&cz>=RW.z0&&cz<=RW.z1+60)||(tall&&cz>=RW.z0&&cz<=RW.z1);
  if(inside) kept++; else { f.del=true; del++; }
}
for(const v of M.verts){ v.p=[v.p[0]+DX/S, v.p[1]+DZ/S, v.p[2]]; }
const {bytes,report}=Core.buildFile(M);
const c=bytes.subarray(M.pe.ro, M.pe.ro+M.pe.vs), dv=new DataView(c.buffer,c.byteOffset,c.byteLength);
let t=-1; for(let o=0;o<0x40;o++) if(c[o]===0xF2&&c[o+1]===0){ t=o+4+dv.getInt16(o+2,true); break; }
const w16=(o,a)=>a.forEach((x,k)=>dv.setInt16(o+2*k,x,true));
// header: radius (ft*256) and bbox of what is left
const hx0=RW.x0-180+DX, hx1=RW.x1+180+DX, hz0=RW.z0+DZ, hz1=RW.z1+DZ;
dv.setUint32(t, Math.ceil(Math.hypot(Math.max(-hx0,hx1),Math.max(-hz0,hz1)))*256, true);
w16(t+4,[hx0,hx1,0,10,hz0,hz1]);
const pt=(X,Z)=>[X,X,0,32,Z-8,Z+8];
const P={0x11:pt(5,-1904),0x12:pt(5,-2062),0x28:pt(5,-2180),0x29:pt(5,960),
  0x2a:pt(280,960),0x2c:pt(280,200),0x25:pt(280,400),0x26:pt(280,-1000),0x2b:pt(280,-1700),0x27:pt(280,-2100)};
for(let k=0;k<10;k++) P[0x19+k]=pt(-280,-1700+180*k);
let p=t+16, n=0;
while(c[p]&0x80){
  const id=c[p+1];
  if(c[p]===0x80 && id===0x24) w16(p+2,[RW.x0+DX,RW.x1+DX,0,10,RW.z0+DZ,RW.z1+DZ]);
  else if(P[id]) w16(p+2,P[id]);
  n++; p+=14;
}
fs.writeFileSync(OUT,bytes);
console.log('faces kept',kept,'deleted',del,'F2 records',n,'report',JSON.stringify(report));
