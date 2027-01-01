set -e
cd /tmp/a7
python3 s/morph_a7.py v.json map.json
python3 s/tjfix.py v.json f0.json map.json
node apply.cjs A7.SH map.json m.SH
node fexp.cjs m.SH mf.json
python3 s/final_a7.py m.SH $1 f.json mf.json
node fexp0.cjs $1 mf0.json
python3 s/ovl.py ovl.png f0.json mf0.json 2.09 281
python3 -c "
from PIL import Image;im=Image.open('/tmp/a7/ovl.png');im.crop((0,60,800,1000)).save('/tmp/a7/ovl_t.png');im.crop((790,560,1722,960)).save('/tmp/a7/ovl_s.png')"
cd /home/user/FAoutput && python3 tools/fa_render/fa_render.py $1 /tmp/a7/r.png --views "90:0,35:20,0:90,215:15,140:10,0:0,180:60,270:-20" --var _PLgearDown=0 | tail -1
