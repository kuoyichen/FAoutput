"""參考圖讀取（/mnt/project-files/ww2cv/ref/<REF>）"""
import os
import numpy as np
_C = {}
def load(name):
    if name not in _C:
        from PIL import Image
        _C[name] = np.asarray(Image.open(os.path.join('/mnt/project-files/ww2cv/ref', name)).convert('RGB')).astype(int)
    return _C[name]
