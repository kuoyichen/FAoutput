"""ptfix.py IN.SH v.json map.json OUT.SH : write vertex coords [x,fwd,up] (= raw order) in place; map {id:[x,fwd,up]}"""
import sys,json,struct
d=bytearray(open(sys.argv[1],'rb').read()); m=json.load(open(sys.argv[2])); mp=json.load(open(sys.argv[3]))
ro=struct.unpack_from('<I',d,d.find(b'CODE')+20)[0]
A={str(v['id']):v['at'] for v in m['verts']}
for k,p in mp.items(): struct.pack_into('<3h',d,ro+A[k],*[int(c) for c in p])
open(sys.argv[4],'wb').write(d); print('points written',len(mp))
