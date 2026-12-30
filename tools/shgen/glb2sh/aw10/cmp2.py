import re,subprocess,sys
def run(f):
    out=subprocess.run(['python3','/tmp/aw/chk.py',f],capture_output=True,text=True).stdout
    sec=None; R={'tw':[],'np':[],'pen':[]}
    for l in out.splitlines():
        if l.startswith('twisted'): sec='tw'
        elif l.startswith('non-planar'): sec='np'
        elif l.startswith('penetr'): sec='pen'
        elif l.startswith('   '): R[sec].append(l.strip())
    return R
exec(open('/tmp/aw/fs.py').read())
def idmap(f):
    d,co,c,V=load(f); return {hex(a):ids for a,fl,col,ids in faces(c,len(V)) if 0x24A0<=a<0x7200}, V
A=run(sys.argv[1]); B=run(sys.argv[2]); ma,VA=idmap(sys.argv[1]); mb,VB=idmap(sys.argv[2])
moved={k for k in range(len(VA)) if VA[k]!=VB[k]}
def key(m,s): 
    a,b=s.split(); return frozenset([tuple(sorted(m[a])),tuple(sorted(m[b]))])
pa={key(ma,s) for s in A['pen']}; pb={key(mb,s):s for s in B['pen']}
new=[(s,[VB[i] for i in sorted(set(mb[s.split()[0]]))], [VB[i] for i in sorted(set(mb[s.split()[1]]))]) for k,s in pb.items() if k not in pa]
print('NEW penetrations:',len(new))
for s,p,q in new: print(' ',s,mb[s.split()[0]],mb[s.split()[1]])
print('non-planar now:',B['np'])
# twisted faces touching moved verts
import ast
cnt=0
for t in B['tw']:
    tt=ast.literal_eval(t.replace('np.float64(','(')); ids=tt[1]; dist=tt[3]
    if set(ids)&moved and dist<1.0: cnt+=1; print('  tw-moved',tt[0],ids,dist,[VB[i] for i in ids])
print('twisted (<1 unit) touching moved points:',cnt)
