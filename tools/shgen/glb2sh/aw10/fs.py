import struct,sys
exec(open('/tmp/aw/vd.py').read().split("_,_,ca,A")[0])
def faces(c,n):
    out=[];i=0x5a+6+6*n
    while True:
        i=c.find(b'\xfc',i)
        if i<0 or i>len(c)-20: break
        fl=struct.unpack_from('<H',c,i+1)[0]
        if fl&0xF000: i+=1; continue
        cp=i+14 if fl&0x200 else i+17
        k=c[cp]
        if not 3<=k<=12: i+=1; continue
        if fl&0x400: ids=struct.unpack_from('<%dH'%k,c,cp+1)
        else: ids=tuple(c[cp+1:cp+1+k])
        if len(set(ids))!=k or max(ids)>=n+40: i+=1; continue
        out.append((i,fl,c[i+3],ids)); i+=1
    return out
