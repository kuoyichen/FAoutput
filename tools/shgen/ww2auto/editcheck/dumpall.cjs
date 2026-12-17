// node dumpall.cjs X.SH out.json [flight|flaps]: union of drawn faces (o, idx, P) over 60 eyes (input for flap_inplace.py)
const fs=require("fs"),path=require("path");const T="/home/user/FAoutput/tools";
function loadUMD(file,req){const m={exports:{}};new Function("module","exports","require","self",fs.readFileSync(path.join(T,file),"utf8"))(m,m.exports,req||(x=>{throw new Error(x)}),undefined);return m.exports;}
const X86=loadUMD("sh_x86.js"),Flow=loadUMD("sh_flow.js",()=>X86);
const [fn,out,state]=process.argv.slice(2);const u8=new Uint8Array(fs.readFileSync(fn));
const fl={speed:400,thrust:80,g:256,alt:5000,agl:5000};
const vars=state==="flaps"?{_PLgearDown:0,_PLgearPos:0,_PLleftFlap:-1,_PLrightFlap:-1}:{_PLgearDown:0,_PLgearPos:0,_PLleftFlap:0,_PLrightFlap:0};
const F={};let err=null;
for(let az=0;az<360;az+=30)for(const el of[-60,-25,0,25,60]){const a=az*Math.PI/180,e=el*Math.PI/180,d=3000;
const R=Flow.run(u8,{obj:{...fl,player:true},vars,eye:[d*Math.cos(e)*Math.sin(a),d*Math.sin(e),d*Math.cos(e)*Math.cos(a)]});if(R.error)err=R.error;
for(const f of R.faces){if(!F[f.o])F[f.o]={o:f.o,end:f.end,fl:f.fl,col:f.col,P:f.pts,idx:f.idx,src:f.src}}}
fs.writeFileSync(out,JSON.stringify({err,faces:Object.values(F)}));console.log(Object.keys(F).length,err);
