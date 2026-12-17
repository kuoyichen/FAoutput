// Top-view footprint of an SH: every drawn face (default state) projected on the ground plane,
// rasterised at R ft. Output JSON {name: {r, x0, z0, w, h, bits:"0101..."}}  (x = right, z = forward)
const fs=require("fs"), T="/home/user/FAoutput/tools/";
function loadUMD(file, req){const m={exports:{}};new Function("module","exports","require","self",fs.readFileSync(T+file,"utf8"))(m,m.exports,req||(x=>{throw new Error(x)}),undefined);return m.exports;}
const X86=loadUMD("sh_x86.js"), Flow=loadUMD("sh_flow.js",()=>X86); globalThis.SHFlow=Flow;
const Core=loadUMD("sh_editor_core.js");
const R=+process.argv[2], out={};
for (const f of process.argv.slice(3)){
  const M=Core.parseModel(new Uint8Array(fs.readFileSync(f)));
  const P=Core.polys(M,{on:{}}); const S=M.scale||1; for(const p of P) p.pts=p.pts.map(q=>[q[0]*S,q[1]*S,q[2]*S]);
  let mn=[1e9,1e9],mx=[-1e9,-1e9];
  for(const p of P) for(const q of p.pts){mn[0]=Math.min(mn[0],q[0]);mx[0]=Math.max(mx[0],q[0]);mn[1]=Math.min(mn[1],q[1]);mx[1]=Math.max(mx[1],q[1]);}
  const x0=Math.floor(mn[0]/R), z0=Math.floor(mn[1]/R), w=Math.floor(mx[0]/R)-x0+1, h=Math.floor(mx[1]/R)-z0+1;
  const g=new Uint8Array(w*h);
  for(const p of P){ const pts=p.pts.map(q=>[q[0]/R-x0,q[1]/R-z0]);
    let a=[1e9,1e9],b=[-1e9,-1e9]; for(const q of pts){a[0]=Math.min(a[0],q[0]);a[1]=Math.min(a[1],q[1]);b[0]=Math.max(b[0],q[0]);b[1]=Math.max(b[1],q[1]);}
    for(let j=Math.floor(a[1]);j<=Math.floor(b[1]);j++) for(let i=Math.floor(a[0]);i<=Math.floor(b[0]);i++){
      // cell overlaps polygon? test cell centre inside, or any vertex inside cell, or thin poly
      const cx=i+0.5, cz=j+0.5; let ins=false;
      for(let k=0,l=pts.length-1;k<pts.length;l=k++){const [xi,zi]=pts[k],[xl,zl]=pts[l]; if((zi>cz)!=(zl>cz) && cx<(xl-xi)*(cz-zi)/(zl-zi)+xi) ins=!ins;}
      if(!ins && (b[0]-a[0]<1.5 || b[1]-a[1]<1.5)) ins=true;   // walls / thin faces: their bbox cells
      if(ins && i>=0&&j>=0&&i<w&&j<h) g[j*w+i]=1; }
  }
  out[f.split("/").pop().toUpperCase()]={r:R,x0,z0,w,h,bits:Array.from(g).join(""),n:P.length,ext:[mn,mx]};
}
console.log(JSON.stringify(out));
