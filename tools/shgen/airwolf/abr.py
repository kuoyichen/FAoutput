import sys, runpy
sys.path.insert(0, '/home/user/FAoutput/tools/fa_render')
import fa_render as M
cls = [v for v in vars(M).values() if isinstance(v, type) and hasattr(v, 'set_object')][0]
orig = cls.set_object
def so(s, *a, **k):
    orig(s, *a, **k); s.w(M.OBJ + 0x16F, '<B', 0x20)
cls.set_object = so
sys.argv = ['fa_render.py'] + sys.argv[1:]
M.main() if hasattr(M, 'main') else runpy.run_path(M.__file__, run_name='__main__')
