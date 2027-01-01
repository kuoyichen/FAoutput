import sys,json,struct
# skip the Buccaneer nose probe billboard faces (x=0 textured, ahead of the windscreen above the nose)
d=bytearray(open(sys.argv[1],'rb').read()); F=json.load(open(sys.argv[2])); ro=struct.unpack_from('<I',d,d.find(b'CODE')+20)[0]; n=0
for f in F:
    if f['col']==0 and all(abs(p[0])<0.5 for p in f['P']) and min(p[1] for p in f['P'])>75 and f['lod']==0:
        o=ro+f['o']; assert d[o]==0xFC; d[o]=0x38; struct.pack_into('<h',d,o+1,(ro+f['end'])-(o+3)); n+=1
open(sys.argv[3],'wb').write(d); print('probe faces skipped',n)
