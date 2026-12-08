#!/usr/bin/env python3
"""NT 主武器檢查（Kuoyi 2026-12-09 規則）：任何 .NT 只要掛了武器（.JT），至少要有一個武器掛點是「主武器」
（hardpoint flags 沒有 bit 1 = 0x2「Secondary Weapon」）。

教訓：ESSE.NT v5 把 13 個砲位全設成 $a（副武器），Essex 在遊戲裡就完全不開火；改成 5" 砲 $8 後立刻會打（ESSE_6）。
會開火的船（KAGA、INVN、FLETCH、NIMZ、KITT、WASP…）都至少有一個 $8/$c 武器。

用法：python3 tools/nt_check.py 檔案或資料夾 ...   （有問題時結束碼 1）
falib.py check/build 也會對每個打包的 .NT 跑這個檢查。
LEGACY = 原本就這樣、不是我們做的 NT（原廠或 JKPFA6 帶來的），只警告不擋。
"""
import os, re, sys

LEGACY = {'AUST.NT', 'A_KS12.NT', 'CIM.NT', 'CLEM.NT', 'HUMVEE.NT', 'SA2F.NT', 'SA5.NT', 'SACRAM.NT', 'TROOPS.NT'}


def hardpoints(text):
    """[(flags, 預設掛載名稱)]；不是 NT 或沒有掛點時回傳 []。"""
    s = text.replace('\r\n', '\n')
    if ':hards' not in s or ':ot_names' not in s:
        return []
    hp = s[s.index(':hards'):s.index(':ot_names')]
    blocks = re.split(r';-------- hardpoint \d+\n', hp)[1:]
    names = dict(re.findall(r':defaultTypeName(\d+)\s*\n\s*string "([^"]*)"', s))
    out = []
    for k, b in enumerate(blocks):
        m = re.search(r'word (\$?-?[0-9a-fA-F]+)', b)
        v = m.group(1)
        fl = int(v[1:], 16) if v.startswith('$') else int(v)
        out.append((fl, names.get(str(k), '')))
    return out


def problem(name, data):
    """回傳問題說明字串，沒問題回傳 None。"""
    text = data.decode('latin-1') if isinstance(data, (bytes, bytearray)) else data
    w = [(f, n) for f, n in hardpoints(text) if n.upper().endswith('.JT')]
    if w and all(f & 2 for f, n in w):
        return (f'{name}: all {len(w)} weapon hardpoints are Secondary (flag bit 0x2) -> the AI never fires; '
                f'make at least one weapon hardpoint primary (e.g. $8 or $c)')
    return None


def main(paths):
    files = []
    for p in paths:
        if os.path.isdir(p):
            files += [os.path.join(p, f) for f in sorted(os.listdir(p)) if f.upper().endswith('.NT')]
        else:
            files.append(p)
    bad = 0
    for f in files:
        nm = os.path.basename(f).upper()
        pr = problem(nm, open(f, 'rb').read())
        if pr:
            if nm in LEGACY:
                print('WARN (legacy)', pr)
            else:
                print('FAIL', pr); bad += 1
    print(f'{len(files)} NT checked, {bad} FAIL')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:] or ['NT']))
