import sys,struct
d=open(sys.argv[1],'rb').read();ro=0x400;c=d[ro:ro+0x7000]
a,b=int(sys.argv[2],16),int(sys.argv[3],16)
h=lambda p:struct.unpack_from('<h',c,p)[0];H=lambda p:struct.unpack_from('<H',c,p)[0]
p=a
while p<b:
    op=c[p]
    if op==0xFC:
        fl=H(p+1);q=p+5
        if fl&0x60:q+=6+(3 if fl&0x200 else 6)
        k=c[q];q+=1+(2*k if fl&0x400 else k)
        if fl&4:q+=k*(2 if fl&0x100 else 4)
        print('%04x FC fl %x col %d len %d'%(p,fl,c[p+3],q-p));p=q
    elif op==0x06: print('%04x 06 A->%04x B->%04x'%(p,p+16+h(p+14),p+18+h(p+16)));p+=18
    elif op in(0x0C,0x0E,0x10): print('%04x %02X A->%04x B->%04x'%(p,op,p+12+h(p+10),p+14+h(p+12)));p+=14
    elif op==0x6C: print('%04x 6C var %d val %d A->%04x B->%04x'%(p,H(p+2),h(p+4),p+8+h(p+6),p+10+h(p+8)));p+=10
    elif op==0x12: print('%04x 12 call %04x'%(p,p+4+h(p+2)));p+=4
    elif op==0x38: print('%04x 38 jmp %04x'%(p,p+3+h(p+1)));p+=3
    elif op==0x1E: print('%04x 1E'%p);p+=1
    elif op==0xBC: print('%04x BC %02x'%(p,c[p+1]));p+=2
    elif op==0xF0:
        q=p+2;s=[]
        while q<p+60:
            if c[q]==0x68: s.append('push %x'%(struct.unpack_from('<I',c,q+1)[0]-0x1000));q+=5
            elif c[q]==0xC3: s.append('ret');q+=1;break
            elif c[q]==0x66: s.append('cmp [%x],%d'%(struct.unpack_from('<I',c,q+3)[0]-0x1000,struct.unpack_from('<b',c,q+7)[0]));q+=8
            elif c[q] in (0x75,0x74): s.append('%s +%d->%x'%('jne' if c[q]==0x75 else 'je',c[q+1],q+2+c[q+1]));q+=2
            else: s.append('?%02x'%c[q]);q+=1
        print('%04x F0 %s'%(p,' ; '.join(s)));p=q
    elif op==0xF6: print('%04x F6'%p);p+=7
    else: print('%04x ?? %02x'%(p,op));p+=1
