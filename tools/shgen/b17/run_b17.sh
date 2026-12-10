set -e
cd /home/user/FAoutput/tools/shgen/b17
python3 b17_morph.py ../../../SH/A47.SH /tmp/b17/v3/m.SH /tmp/b17/v3/geom.json | tail -1
python3 b17_paint.py /tmp/b17/v3/m.SH ../../../PIC/_A47.PIC /tmp/b17/v3/mp.SH /tmp/b17/v3/_B17.PIC
python3 a47_4eng.py /tmp/b17/v3/mp.SH /tmp/b17/v3/B17_3.SH _B17.PIC --props --geom /tmp/b17/v3/geom.json | tail -1
cd /tmp/b17/v3
python3 -c "
import struct
d=bytearray(open('_B17.PIC','rb').read()); struct.pack_into('<II',d,18,0,0); open('r_B17.PIC','wb').write(d)"
python3 /home/user/FAoutput/tools/shgen/b17/b17_fin.py /tmp/b17/v3/B17_3.SH /tmp/b17/v3/B17_5.SH /tmp/b17/v3/_B17.PIC
python3 /home/user/FAoutput/tools/shgen/b17/b17_nose.py /tmp/b17/v3/B17_5.SH /tmp/b17/v3/n5.SH
python3 /home/user/FAoutput/tools/shgen/b17/b17_ctl.py /tmp/b17/v3/n5.SH /tmp/b17/v3/n6.SH
python3 /home/user/FAoutput/tools/shgen/b17/b17_gear.py /tmp/b17/v3/n6.SH /tmp/b17/v3/g10.SH /tmp/b17/v3/_B17.PIC /tmp/b17/v3/_B17_10.PIC
python3 /home/user/FAoutput/tools/shgen/b17/b17_bay.py /tmp/b17/v3/g10.SH /tmp/b17/v3/B17_13b.SH
python3 /home/user/FAoutput/tools/shgen/b17/b17_deck.py /tmp/b17/v3/B17_13b.SH /tmp/b17/v3/B17_15d.SH /tmp/b17/v3/_B17_10.PIC
python3 /home/user/FAoutput/tools/shgen/b17/b17_guns.py /tmp/b17/v3/B17_15d.SH /tmp/b17/v3/B17_16.SH
