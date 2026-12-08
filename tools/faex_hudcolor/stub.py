# autoMsgColor stub generator (position independent; FAex.py MSG_STUB).
# Placeholders: 11111111 light RGB, 22222222 dark RGB, 33333333 bright threshold.
import keystone
ASM = r"""
  pushad
  sub esp, 0x20
  mov esi, ecx
  mov edi, edx
  mov ecx, dword ptr [esp+0x48]
  mov eax, 0x4989f0
  call eax
  mov ebp, eax
  test byte ptr [esp+0x44], 1
  jz l1
  lea ecx, [ebp-1]
  sar ecx, 1
  sub esi, ecx
l1:
  test byte ptr [esp+0x44], 2
  jz l2
  sub esi, ebp
  inc esi
l2:
  lea ebx, [esi+ebp-1]
  mov eax, dword ptr [0x55be20]
  cmp esi, eax
  jge l3
  mov esi, eax
l3:
  mov eax, dword ptr [0x55bedc]
  cmp ebx, eax
  jle l4
  mov ebx, eax
l4:
  mov [esp+8], esi
  mov [esp+0xc], ebx
  mov eax, dword ptr [0x55bdd8]
  mov eax, dword ptr [eax]
  lea edx, [edi+eax-1]
  mov eax, dword ptr [0x556d60]
  cmp edi, eax
  jge l5
  mov edi, eax
l5:
  mov eax, dword ptr [0x55c024]
  cmp edx, eax
  jle l6
  mov edx, eax
l6:
  mov [esp+0x10], edx
  xor eax, eax
  mov ecx, 768
pl:
  or al, byte ptr [ecx+0x583dbf]
  loop pl
  cmp al, 63
  jbe p6
  mov cl, 2
p6:
  mov [esp+0x14], ecx
  xor eax, eax
  mov [esp], eax
  mov [esp+4], eax
  mov ebx, dword ptr [0x501504]
  mov eax, dword ptr [ebx+2]
  mov [esp+0x18], eax
  mov eax, dword ptr [ebx+0xa]
  mov [esp+0x1c], eax
ly:
  cmp edi, [esp+0x10]
  jg done
  mov eax, edi
  imul eax, dword ptr [esp+0x18]
  add eax, dword ptr [esp+0x1c]
  mov esi, [esp+8]
lx:
  cmp esi, [esp+0xc]
  jg ny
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
  jbe nb
  inc dword ptr [esp]
nb:
  inc dword ptr [esp+4]
  add esi, 2
  jmp lx
ny:
  inc edi
  jmp ly
done:
  mov ecx, [esp+4]
  mov ebx, 0x11111111
  mov eax, [esp]
  add eax, eax
  cmp eax, ecx
  jbe find
  mov ebx, 0x22222222
find:
  mov [esp+0x18], ebx
  mov dword ptr [esp+0x1c], 0x7fffffff
  xor edi, edi
  xor esi, esi
fl:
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
  jae fn
  mov [esp+0x1c], ebp
  mov esi, edi
fn:
  inc edi
  cmp edi, 256
  jb fl
  mov ecx, esi
  mov eax, 0x497680
  call eax
  add esp, 0x20
  popad
  push 0x4986b0
  ret
"""
ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
code = bytes(ks.asm(ASM, 0)[0])
if __name__ == "__main__":
    print(len(code)); print(code.hex())
for ph in (b"\x11"*4, b"\x22"*4, b"\x33"*4):
    assert code.count(ph) == 1, ph
