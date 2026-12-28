"""F16_6: vertical fin + rudder back to stock (Kuoyi 2026-12-28 "把垂直尾翼改回原廠狀態").
usage: python3 f16k_fin.py STOCK_VERTS.json VERTS.json map.json   (vexp of stock F16.SH and of the current build; same vertex ids)"""
import json,sys
# buf0 fin / fin-root fairing points Kuoyi had lowered and moved aft (incl. the fairing ridge start 230 and fin-root 204/233)
FIN0={203,204,229,230,231,232,233}|set(range(303,327))
RUDDER={12,13,14}    # deflected L/R + neutral rudder parts
S={v['id']:v for v in json.load(open(sys.argv[1]))['verts']}
res={}
for v in json.load(open(sys.argv[2]))['verts']:
    s=S[v['id']]; assert s['buf']==v['buf']
    if (v['buf']==0 and v['id'] in FIN0) or v['buf'] in RUDDER:
        if s['p']!=v['p']: res[str(v['id'])]=s['p']
json.dump(res,open(sys.argv[3],'w')); print(len(res),'verts back to stock')
