// takeoff_sim.cjs: FA ground roll + climb with tools/fa_flight_model.js (full fuel, default stores, best of a few pitch holds).
//   [FUELK=1] [ARM=1] [THRK=1] [T=90] node takeoff_sim.cjs X.PT ...   -> lift-off time, altitude after T s.  Target: lift <= 30 s, alt >= 2500 ft.
const fs=require('fs'),vm=require('vm');const R='/home/user/FAoutput/tools/';
const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
for(const f of ['pt_core.js','fa_flight_model.js'])vm.runInContext(fs.readFileSync(R+f,'utf8'),ctx);
const P=ctx.PTCore,FM=ctx.FAFM;const JI=JSON.parse(fs.readFileSync(R+'jt_index.json'));
const fuelK=+(process.env.FUELK||1), arm=process.env.ARM!=='0', thrK=+(process.env.THRK||1), TSEC=+(process.env.T||90);
function run(p,st,ptgt){const s=FM.create(p,{onGround:true});s.fuel=p.fuel*fuelK;s.stores=st;s.thrAct=100;
 let t=0,dt=1/64,alt=0,x=0,lift=-1,gear=true,rot=false,vh=[];
 while(t<TSEC){const air=!s.onGround;let pitch=0;
  if(s.onGround){ vh.push(s.V); const ed=s.vS+Math.min(s.vS,146); const old=vh.length>192?vh[vh.length-193]:0; if(s.V>=0.97*ed||(vh.length>192&&s.V-old<1&&s.V>s.vS))rot=true; if(rot) pitch=1; }
  else pitch=Math.max(-1,Math.min(1,(ptgt-s.theta)*0.2));
  FM.step(p,s,{pitch,roll:0,yaw:0,thr:1,gear},dt,Math.max(0,alt));
  const v=FM.velocity(s);alt+=v[2]*dt;x+=s.V*dt;
  if(s.onGround){ if(alt>0.5){s.onGround=false;lift=t;} else {alt=0;} }
  else { if(alt-0>50) gear=false; if(alt<=0){alt=0;s.onGround=true;s.vz=0;} }
  t+=dt;}
 return {alt,V:s.V,lift,vS:s.vS,x};}
for(const f of process.argv.slice(2)){
 const pt=P.parse(fs.readFileSync(f,'latin1'));const p=FM.params(P,pt);p.thrMil*=thrK;
 let st=0;if(arm)for(const h of pt.hp){if(h.loc===2||!h.type||/SEE$/i.test(h.type)||(h.flags&0x800))continue;st+=((JI[h.type.toUpperCase()]||{}).wt||0)*h.qty;}
 let best=null;for(const pg of [0,2,4,6,8,10,14]){const r=run(p,st,pg);if(!best||r.alt>best.alt)best={...r,pg};}
 const W=p.empty+p.fuel*fuelK+st;
 console.log(`${f.split('/').pop().padEnd(10)} W ${Math.round(W)} st ${st} T/W ${(p.thrMil/W).toFixed(2)} Vs ${Math.round(best.vS)} lift ${best.lift.toFixed(0)}s  alt@${TSEC}s ${Math.round(best.alt)}ft V ${Math.round(best.V)} (pitch ${best.pg})`);}
