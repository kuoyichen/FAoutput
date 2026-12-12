// node dump.cjs X.SH out.json : faces for flight+parked x views (eye dist 260 around (0,0,0))
const fs=require("fs"),path=require("path");const T=path.join(__dirname,"..","..","..");
function loadUMD(f,req){const m={exports:{}};new Function("module","exports","require","self",fs.readFileSync(path.join(T,f),"utf8"))(m,m.exports,req||(x=>{throw new Error(x)}),undefined);return m.exports}
const X86=loadUMD("sh_x86.js"),Flow=loadUMD("sh_flow.js",()=>X86);
const u8=new Uint8Array(fs.readFileSync(process.argv[2]));const D=+(process.argv[4]||260);
const fl={speed:400,thrust:80,g:256,alt:5000,agl:5000};
const S={flight:{obj:fl,vars:{_PLgearDown:0,_PLgearPos:0,_PLleftFlap:0,_PLrightFlap:0}},parked:{obj:{speed:0,thrust:0,g:256,alt:17,agl:0},vars:{_PLgearDown:1,_PLgearPos:0,_PLleftFlap:-1,_PLrightFlap:-1},clock:600000}};
const out=[];
for(const [sn,st] of Object.entries(S))for(const el of [-60,-30,-10,10,30,60])for(let k=0;k<8;k++){const az=(k*45+(el%20?22.5:0))*Math.PI/180,e=el*Math.PI/180;
 const eye=[D*Math.cos(e)*Math.sin(az),D*Math.sin(e),D*Math.cos(e)*Math.cos(az)];
 const R=Flow.run(u8,{...st,eye});
 out.push({st:sn,eye:[eye[0],eye[2],eye[1]],err:R.error||null,f:R.faces.filter(f=>f.pts.every(p=>p)).map(f=>({k:f.key,o:f.o,P:f.pts,fl:f.fl,inst:f.inst,part:f.inst>0}))})}
fs.writeFileSync(process.argv[3],JSON.stringify(out));
