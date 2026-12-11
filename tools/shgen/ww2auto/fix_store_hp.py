import sys, re, glob, os, hashlib
sys.path.insert(0, '/home/user/FAoutput/tools/shgen/ww2auto')
import ww2auto as W
P='/mnt/project-files/ww2auto'
V={'F4F':1,'P47':1,'A5M4':1,'I16':1,'SPIT':1,'HE162':1,'TBF':1,'SBD':1}
for n in sys.argv[1:]:
    src=open(f'specs/{n}.py').read()
    m=re.search(r'^STORES = (\[.*?\])\s*(#.*)?$', src, re.M|re.S)
    old=[(a,int(b)) for a,b in re.findall(r"\('([CRL])', (\d+),", m.group(1))]
    W.STORES=[]; W.load_spec(f'specs/{n}.py'); new=[(a,b) for a,b,*_ in W.STORES]
    mp={}
    for (a,o),(b,nw) in zip(old,new): assert a==b; mp[o]=nw
    v=V.get(n,3)
    for f in [f'{P}/{n}/v{v}/{n}.SH', f'{P}/{n}/v{v}/{n}_{v}.SH']:
        d=bytearray(open(f,'rb').read()); cnt=0
        for o,nw in mp.items():
            if o==nw: continue
            pat=b'\xbb'+(o*0x11).to_bytes(4,'little')+b'\x03\x9e\x14\x01\x00\x00'
            for mm in re.finditer(re.escape(pat), bytes(d)):
                d[mm.start()+1:mm.start()+5]=(nw*0x11).to_bytes(4,'little'); cnt+=1
        open(f,'wb').write(d)
        print(n, os.path.basename(f), mp, 'patched', cnt, hashlib.md5(d).hexdigest()[:8])
