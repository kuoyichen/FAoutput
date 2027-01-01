# F-4 family showcase film, step 1: every aircraft frame drawn by FA's own renderer (tools/fa_render), magenta background
# usage: python3 render_frames.py <repo root> <work dir> [factory F4.SH] [factory _F4.PIC]
# Writes <work>/fr/<seg>/<n>.png: one 360-degree turn per aircraft (FPS*SPIN frames), and the factory/new pair for the opening.
import sys, os, subprocess, shutil
from multiprocessing import Pool
R, W = sys.argv[1], sys.argv[2]; FAC_SH = sys.argv[3] if len(sys.argv) > 3 else None; FAC_PIC = sys.argv[4] if len(sys.argv) > 4 else None
FPS, SPIN, PAIR = 24, 6.0, 9.0          # turn time per aircraft, opening pair turn time (s)
EL = 14
sys.path.insert(0, os.path.dirname(__file__)); from film_data import PLANES
os.makedirs(W + '/src', exist_ok=True)
for f in os.listdir(R + '/SH'):
    if f.upper().startswith('F4') and f.upper().endswith('.SH'): shutil.copy(R + '/SH/' + f, W + '/src/' + f)
for f in os.listdir(R + '/PIC'):
    if f.upper().startswith('_F4') and f.upper().endswith('.PIC'): shutil.copy(R + '/PIC/' + f, W + '/src/' + f)
if FAC_SH:
    os.makedirs(W + '/fac', exist_ok=True); shutil.copy(FAC_SH, W + '/fac/F4.SH'); shutil.copy(FAC_PIC, W + '/fac/_F4.PIC')
def job(a):
    sh, pt, az, out, size, dist = a
    if os.path.exists(out): return
    cmd = ['python3', R + '/tools/fa_render/fa_render.py', sh, out, '--size', size, '--az', '%.2f' % az, '--el', str(EL),
           '--var', '_PLgearDown=0', '--obj', 'speed=400', '--obj', 'gear=0', '--bg', '250']
    if pt: cmd += ['--pt', pt]
    if dist: cmd += ['--dist', str(dist)]
    subprocess.run(cmd, check=True, capture_output=True)
jobs = []
n = int(FPS * PAIR)
if FAC_SH:
    for k, (seg, sh) in enumerate((('pair_fac', W + '/fac/F4.SH'), ('pair_new', W + '/src/F4E.SH'))):
        os.makedirs(f'{W}/fr/{seg}', exist_ok=True)
        for i in range(n): jobs.append((sh, None, 150 + 360 * i / n, f'{W}/fr/{seg}/{i:04d}.png', '800x600', 330))
n = int(FPS * SPIN)
for p in PLANES:
    os.makedirs(f'{W}/fr/{p["pt"]}', exist_ok=True)
    for i in range(n): jobs.append((f'{W}/src/{p["sh"]}.SH', f'{R}/PT/{p["pt"]}.PT', 150 + 360 * i / n, f'{W}/fr/{p["pt"]}/{i:04d}.png', '1024x768', 400))
with Pool(4) as P:
    for k, _ in enumerate(P.imap_unordered(job, jobs, chunksize=4)):
        if k % 200 == 0: print(k, '/', len(jobs), flush=True)
print('done', len(jobs))
