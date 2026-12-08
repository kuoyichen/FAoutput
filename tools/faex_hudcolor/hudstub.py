# autohudColor blob generator (FAex.py HUD_STUB/HUD_RELOCS/HUD_SYMS), relocatable.
import keystone
CHOOSE = r"""
choose:
  sub esp, 0x24
  mov [esp+0x20], ebp
  mov eax, dword ptr [0x55be20]
  cmp esi, eax
  jge c1
  mov esi, eax
c1:
  mov eax, dword ptr [0x55bedc]
  cmp ebx, eax
  jle c2
  mov ebx, eax
c2:
  mov eax, dword ptr [0x556d60]
  cmp edi, eax
  jge c3
  mov edi, eax
c3:
  mov eax, dword ptr [0x55c024]
  cmp edx, eax
  jle c4
  mov edx, eax
c4:
  mov [esp+8], esi
  mov [esp+0xc], ebx
  mov [esp+0x10], edx
  xor eax, eax
  mov ecx, 768
cpl:
  or al, byte ptr [ecx+0x583dbf]
  loop cpl
  cmp al, 63
  jbe c6
  mov cl, 2
c6:
  mov [esp+0x14], ecx
  xor eax, eax
  mov [esp], eax
  mov [esp+4], eax
  mov ebx, dword ptr [0x501504]
  mov eax, dword ptr [ebx+2]
  mov [esp+0x18], eax
  mov eax, dword ptr [ebx+0xa]
  mov [esp+0x1c], eax
cly:
  cmp edi, [esp+0x10]
  jg cdone
  mov eax, edi
  imul eax, dword ptr [esp+0x18]
  add eax, dword ptr [esp+0x1c]
  mov esi, [esp+8]
clx:
  cmp esi, [esp+0xc]
  jg cny
  movzx edx, byte ptr [eax+esi]
  lea edx, [edx+edx*2]
  movzx ebx, byte ptr [edx+0x583dc0]
  movzx ebp, byte ptr [edx+0x583dc1]
  movzx edx, byte ptr [edx+0x583dc2]
  lea ebx, [edx+ebx*2]
  lea ebp, [ebp+ebp*4]
  add ebx, ebp
  mov cl, byte ptr [esp+0x14]
  shr ebx, cl
  cmp ebx, 0x33333333
  jbe cnb
  inc dword ptr [esp]
cnb:
  inc dword ptr [esp+4]
  add esi, 2
  jmp clx
cny:
  add edi, [esp+0x20]
  jmp cly
cdone:
  mov ecx, [esp+4]
  mov ebx, 0x11111111
  mov eax, [esp]
  add eax, eax
  cmp eax, ecx
  jbe cfind
  mov ebx, 0x22222222
cfind:
  mov [esp+0x18], ebx
  mov dword ptr [esp+0x1c], 0x7fffffff
  xor edi, edi
  xor esi, esi
cfl:
  lea edx, [edi+edi*2]
  xor ebp, ebp
  movzx eax, byte ptr [edx+0x583dc0]
  mov cl, byte ptr [esp+0x14]
  shr eax, cl
  movzx ecx, byte ptr [esp+0x18]
  sub eax, ecx
  imul eax, eax
  add ebp, eax
  movzx eax, byte ptr [edx+0x583dc1]
  mov cl, byte ptr [esp+0x14]
  shr eax, cl
  movzx ecx, byte ptr [esp+0x19]
  sub eax, ecx
  imul eax, eax
  add ebp, eax
  movzx eax, byte ptr [edx+0x583dc2]
  mov cl, byte ptr [esp+0x14]
  shr eax, cl
  movzx ecx, byte ptr [esp+0x1a]
  sub eax, ecx
  imul eax, eax
  add ebp, eax
  cmp ebp, [esp+0x1c]
  jae cfn
  mov [esp+0x1c], ebp
  mov esi, edi
cfn:
  inc edi
  cmp edi, 256
  jb cfl
  mov ecx, esi
  add esp, 0x24
  ret
"""
def asm(base):
    D = base + 0x800
    FLAG, SAVE, CHOSEN = D, D + 4, D + 8
    src = f"""
hud_start:
  pushad
  movsx eax, word ptr [0x5213c6]
  movsx esi, word ptr [0x521d94]
  sub esi, eax
  lea ebx, [esi+eax*2-1]
  movsx edi, word ptr [0x521d96]
  movsx eax, word ptr [0x5213c4]
  add edi, eax
  movsx eax, word ptr [0x5213c8]
  lea edx, [eax+eax*2]
  sar edx, 1
  lea edx, [edi+edx-1]
  mov ebp, 3
  call choose
  mov byte ptr [{CHOSEN}], cl
  popad
  movzx ecx, byte ptr [{CHOSEN}]
  ret
hud_reuse:
  movzx ecx, byte ptr [{CHOSEN}]
  ret
""" + CHOOSE
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    code = bytes(ks.asm(src, base)[0])
    labs = ("hud_start", "hud_reuse")
    tab = bytes(ks.asm(src + "\ntable:\n" + "\n".join(f"  .int {l}" for l in labs), base)[0])
    assert tab[:len(code)] == code
    syms = {l: int.from_bytes(tab[len(code)+4*k:len(code)+4*k+4], 'little') - base
            for k, l in enumerate(labs)}
    return code, syms
A, B = 0x10000000, 0x20000000
ca, syms = asm(A); cb, _ = asm(B)
assert len(ca) == len(cb) and len(ca) < 0x800
relocs = []
i = 0
while i < len(ca):
    if ca[i] != cb[i]:
        for j in range(i - 3, i + 1):
            va = int.from_bytes(ca[j:j+4], 'little'); vb = int.from_bytes(cb[j:j+4], 'little')
            if va - A == vb - B and 0 <= va - A < 0x1000 and (not relocs or j >= relocs[-1] + 4):
                break
        else:
            raise AssertionError(hex(i))
        relocs.append(j); i = j + 4
    else: i += 1
# zero-base template
tmpl = bytearray(ca)
for r in relocs:
    v = int.from_bytes(tmpl[r:r+4], 'little') - A
    tmpl[r:r+4] = v.to_bytes(4, 'little')
code = bytes(tmpl)
for ph in (b"\x11"*4, b"\x22"*4, b"\x33"*4):
    assert code.count(ph) == 1
def build(base):
    c = bytearray(code)
    for r in relocs:
        v = int.from_bytes(c[r:r+4], 'little') + base
        c[r:r+4] = v.to_bytes(4, 'little')
    return bytes(c)
if __name__ == "__main__":
    print(len(code), syms, relocs)
