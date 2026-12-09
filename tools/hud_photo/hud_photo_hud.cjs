// Step 3: F15C.HUD from factory F18.HUD (art names, anchors, mirror masks, frame ~f15c_p). Run in the work dir.
const path=require("path");const R=path.join(__dirname,"..","..");require(path.join(R,"tools","hud_core.js"));const H=globalThis.FAHUD,fs=require("fs");
const AY=+(process.argv[2]||360),N=(process.argv[3]||"F15C").toLowerCase(),OUT=process.argv[4]||"F15C.HUD";
const pos=JSON.parse(fs.readFileSync("pos.json"));
const h=H.parseHUD(new Uint8Array(fs.readFileSync(path.join(R,"factory_HUD","F18.HUD"))),"F18");
const set=(k,v)=>h.set(H.BYKEY[k],v);
set("art_low","~"+N+"");set("art_h","~"+N+"h");set("art_s","~"+N+"s");
set("ax_low",640);set("ay_low",240);set("ax_h",640);set("ay_h",240);set("ax_s",800);set("ay_s",AY);
set("npanel",3);set("pic_p","~"+N+"_p");
set("tc1",15);set("tc2",15);set("tc3",15);   // target-cam bar/titles = idx 15 (white); see hud_mfd_check.py
["l","c","r"].forEach((k,i)=>{const K=k.toUpperCase();
 set("pn_low"+i,"~"+N+"_"+k);set("pn_h"+i,"~"+N+"_"+k+"h");set("pn_s"+i,"~"+N+"_"+k+"s");
 set("px_low"+i,pos["h"+K][0]);set("py_low"+i,pos["h"+K][1]);
 set("px_h"+i,pos["h"+K][0]);set("py_h"+i,pos["h"+K][1]);
 set("px_s"+i,pos["s"+K][0]);set("py_s"+i,pos["s"+K][1]);});
fs.writeFileSync("out/"+OUT,Buffer.from(h.bytes()));
const g=H.parseHUD(new Uint8Array(fs.readFileSync("out/"+OUT)),"F15C");
for(const f of H.FIELDS) if(f.g=="art"||f.g=="panel") process.stdout.write(f.k+"="+g.get(f)+" ");
