# Classify the Sentinel-2 crops (s2fetch.py) into atoll classes, 10 m grid.
# NIR > 1000 = land or breaking surf; land = what survives a 50 m opening (surf lines are thinner);
# shallow lagoon = bright green water; the atoll = holes filled inside shallows + reef; the rest of it = deep lagoon.
# 1942: Sand Island's modern paved runways become sand (class 4), nothing else is changed.
import numpy as np
from scipy import ndimage
for n in ('midway', 'kure', 'ph'):
    d = np.load('/tmp/mw/s2/%s.npz' % n); rgb = d['rgb'].astype(int); nir = d['nir'].astype(int)
    valid = rgb.sum(-1) > 0
    hi = nir > 1000
    land = ndimage.binary_opening(hi, structure=np.ones((5, 5)))
    lab, k = ndimage.label(land); sz = ndimage.sum(land, lab, range(1, k+1))
    land = np.isin(lab, 1+np.nonzero(sz >= 40)[0])          # islets of >= 0.4 ha
    land = ndimage.binary_fill_holes(land)   # dark asphalt runways inside the islands
    surf = hi & ~land
    shallow = (rgb[..., 1] > 90) & ~hi & valid
    reef = ndimage.binary_closing(shallow | hi, structure=np.ones((25, 25)))
    atoll = ndimage.binary_fill_holes(reef)
    atoll = ndimage.binary_opening(atoll, structure=np.ones((9, 9)))
    cls = np.zeros(nir.shape, np.uint8)
    cls[atoll] = 1; cls[atoll & shallow] = 2; cls[surf & atoll] = 3; cls[surf & ~atoll] = 3
    br = rgb.mean(-1)
    cls[land] = 5; cls[land & (br > 165)] = 4
    sand = ndimage.binary_dilation(~land, iterations=2) & land; cls[sand] = 4   # beach ring
    np.savez_compressed('/tmp/mw/cls_%s.npz' % n, cls=cls, g=rgb[..., 1].clip(0, 255).astype(np.uint8), bounds=d['bounds'])
    print(n, 'land %.2f km2' % (land.sum()*1.07e-4), 'atoll %.1f km2' % (atoll.sum()*1.07e-4), np.bincount(cls.ravel(), minlength=6))
    from PIL import Image
    pal = np.array([(20, 30, 70), (30, 70, 140), (60, 200, 210), (255, 255, 255), (230, 210, 160), (60, 140, 60)], np.uint8)
    Image.fromarray(pal[cls]).save('/tmp/mw/cls_%s.png' % n)
