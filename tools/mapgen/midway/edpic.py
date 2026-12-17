# mission-editor map MDW.PIC (800x800, KURIL.PIC header/palette): sea, lagoons light blue, islands sand/green
import numpy as np
from PIL import Image
exec(open('geo.py').read()); atoll_load()
b = open('/home/user/FAoutput/MAP/KURIL.PIC', 'rb').read()
pal = np.array(np.frombuffer(b[643264:643264+384], np.uint8).reshape(128, 3)).astype(int)*4
N = 800; S = 4; c = (np.arange(N*S)+0.5)*(256*CELL_FT/(N*S))
X, Z = np.meshgrid(c, c[::-1]); lon, lat = ft2ll(X, Z)
C, _ = cls_at(lon, lat)
C = C.reshape(N, S, N, S)
land = (C >= 4).any(axis=(1, 3)); lag = (C >= 1).mean(axis=(1, 3)) >= 0.25
cand = np.array([i for i in range(128) if i not in (95, 113, 121)])
def near(rgb): return int(cand[((pal[cand]-np.array(rgb))**2).sum(-1).argmin()])
img = np.full((N, N), 95, np.uint8)
img[lag] = near((120, 190, 210)); img[land] = near((225, 205, 150))
open('/tmp/mw/out/MDW.PIC', 'wb').write(b[:64]+img.tobytes()+b[64+640000:])
P = np.zeros((256, 3), np.uint8); P[:128] = pal.clip(0, 255); Image.fromarray(P[img]).save('/tmp/mw/mdw_editor.png')
print('editor pic: land px', land.sum(), 'lagoon px', lag.sum())
