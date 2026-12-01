import struct
def thunk(c):
    """do_start_interp thunk VA: the second push of the existing F0 `push next; push thunk; ret` tails."""
    from collections import Counter
    k = Counter(struct.unpack_from('<I', c, q + 6)[0] for q in range(len(c) - 11)
                if c[q] == 0x68 and c[q + 5] == 0x68 and c[q + 10] == 0xC3)
    return k.most_common(1)[0][0]
