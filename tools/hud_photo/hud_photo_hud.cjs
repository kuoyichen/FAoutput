// Step 3: F15C.HUD from factory F18.HUD (art names, anchors, mirror masks, frame ~f15c_p). Run in the work dir.
const path=require("path");const R=path.join(__dirname,"..","..");require(path.join(R,"tools","hud_core.js"));const H=globalThis.FAHUD,fs=require("fs");
const pos=JSON.parse(fs.readFileSync("pos.json"));
const h=H.parseHUD(new Uint8Array(fs.readFileSync(path.join(R,"factory_HUD","F18.HUD"))),"F18");
const set=(k,v)=>h.set(H.BYKEY[k],v);
set("art_low","~f15c");set("art_h","~f15ch");set("art_s","~f15cs");
set("ax_low",640);set("ay_low",240);set("ax_h",640);set("ay_h",240);set("ax_s",800);set("ay_s",360);
set("npanel",3);set("pic_p","~f15c_p");
["l","c","r"].forEach((k,i)=>{const K=k.toUpperCase();
 set("pn_low"+i,"~f15c_"+k);set("pn_h"+i,"~f15c_"+k+"h");set("pn_s"+i,"~f15c_"+k+"s");
 set("px_low"+i,pos["h"+K][0]);set("py_low"+i,pos["h"+K][1]);
 set("px_h"+i,pos["h"+K][0]);set("py_h"+i,pos["h"+K][1]);
 set("px_s"+i,pos["s"+K][0]);set("py_s"+i,pos["s"+K][1]);});
fs.writeFileSync("out/F15C.HUD",Buffer.from(h.bytes()));
const g=H.parseHUD(new Uint8Array(fs.readFileSync("out/F15C.HUD")),"F15C");
for(const f of H.FIELDS) if(f.g=="art"||f.g=="panel") process.stdout.write(f.k+"="+g.get(f)+" ");
