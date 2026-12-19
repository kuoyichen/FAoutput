"""bz_lead.py - boom & zoom gun lead from the gun's muzzle speed (JT PROJ initSpd).
Calibrated in game: MK 108 (1215 ft/s) head-on 550 ft, tail d*d/38000 cap 1300;
MG 151/20 (1766 ft/s) head-on 320 ft (replay 013606).
head-on lead = 550 * (1215/v)^1.45   (fits both points)
tail lift    = d*d/K, K = 38000*(v/1215)^2 (drop ~ flight time^2), cap = 1300*38000/K
usage: python3 bz_lead.py SPEED [TEMPLATE.AI OUT.AI]"""
import sys,re,math
v=float(sys.argv[1])
lead=round(550*(1215/v)**1.45/10)*10
K=round(38000*(v/1215)**2/1000)*1000
cap=round(1300*38000/K/50)*50
print(f"v {v:.0f}: head-on {lead} ft, tail d*d/{K} cap {cap}")
if len(sys.argv)>3:
    s=open(sys.argv[2],'rb').read().decode('latin1')
    s,n1=re.subn(r"homePos 0 0 \d+ maxSpeed 1",f"homePos 0 0 {lead} maxSpeed 1",s)
    s,n2=re.subn(r"%b = distToTgt \* distToTgt / \d+(\r?\n\tif %b > )\d+ %b = \d+",lambda m:f"%b = distToTgt * distToTgt / {K}{m.group(1)}{cap} %b = {cap}",s)
    assert n1==1 and n2==1,(n1,n2)
    open(sys.argv[3],'wb').write(s.encode('latin1'))
