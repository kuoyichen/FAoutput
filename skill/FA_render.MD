# FA_render: see an SH exactly as FA.EXE draws it

Why: edits that looked right in our own viewers (sh_gallery, SH Editor, flight sims) were often wrong in the
game, because those viewers re-implement FA's drawing. `tools/fa_render/fa_render.py` does not re-implement
anything: it runs FA.EXE's own renderer machine code in a CPU emulator (Unicorn) and reads back FA's 8-bit
screen. BSP order, C4 parts, F0 x86 blocks, LOD switches, clipping, flat/Gouraud fillers, texture mappers,
lighting tables: all are FA's code. Same pixels as the game for the same camera and settings.

Needs: `pip install unicorn capstone numpy pillow` (Unicorn 2.1). ~50 ms per 640x480 frame.

## Use

```
python3 tools/fa_render/fa_render.py SH/F14.SH out.png                       # one view (az 35, el 20)
python3 tools/fa_render/fa_render.py SH/F14.SH out.png --sheet               # 12 views: 8 around, high, low, top, bottom
python3 tools/fa_render/fa_render.py F14_17.SH out.png --diff F14_16.SH --views 120:35,150:35
                                                     # rows A | B | differing pixels in magenta
python3 tools/fa_render/fa_render.py SH/F18.SH out.png --var _PLgearDown=0 --az 120 --el 15
python3 tools/fa_render/test_all.py [dirs/files]     # draw every SH, list crashes / draws-nothing
```

Options: `--size 800x600` (FA screen modes), `--dist` ft (default auto from the shape size), `--target x,y,z`,
`--zoom` (FA view Z, 0x2EB0 = zoom 0), `--ang h,p,r` object attitude, `--var NAME=V` SH control variables
(_PLgearDown, _PLswingWing, _PLbayOpen ...), `--pt F14.PT` (default loadout drawn: stations get the JT/GAS short names), `--stn 4=AIM7.JT:4`, `--obj speed=300 thrust=100 alt=.. agl=.. g=.. hp=.. clock=..`
for F0 blocks that read the object, `--lay DAY1.LAY|none`, `--time 12` (hours), `--detail w6,flags`.
Camera: az 0 = from behind, 90 = from the object's right, el = up.
Textures/LAYs are found next to the SH first, then repo PIC/, then the factory LIBs in Lib_factory/.
Exit code 1 and a red "FA CRASH" tile if FA's code faults (SH x86 or FA.EXE address given).

Use it before every delivery of an SH edit: render the new and old SH with `--diff` and look at the result.

## Result on repo SH/ (2026-12-19)

1931 SH: 1694 draw, 233 draw nothing (214 shadows _S, which FA draws only on the ground pass, plus
CHAFF, DEBRIS, EXP, FIRE, SMOKE, STARS*, SUN, WAVE2, SCDN_*: effects that need live effect state),
4 fault (after the aspect fix also STARS*, sky objects never drawn this way): MOTH, QUE (jump to 0x2FC0004D), CATGUY (read 0x4D3107), V23 (read 0x4D30F0). sh_flow.js does
not follow those either; they probably need state of a live object.

## How FA draws (found by disassembly, FA.EXE base 0x400000)

- World view: main view struct 0x4EB630 (copy 0x573308): +0x20 camera pos (3 dwords, ft<<8; x east,
  y up, z north), +0x2C angles (hdg/pitch/roll words, 65536 = 360, hdg clockwise from north, pitch up +),
  +0x32 Z (zoom, clamped 0x18E..0xDA48), +0x54 scene buffer start/write/end, +0x6C out matrix,
  +0x82 w6 object detail, +0x84 d7 object flags, +0x8C w8, +0x8E d9 world flags. 0x4A7E50(view) calls
  draw_scene **0x4D5BCC** stdcall(scene, &pos, &ang, Z, &outmat, w6, d7, w8, d9), ret 0x24.
- d7 bits: 1 Gouraud, 4 textures, 8/0x10 colour tables, 0x80 keeps face flag 0x800. w6 is compared by
  op A6 (LOD level) and the FC handler (>= 2). Detail dialog 0x4A2394; defaults by CPU speed 0x4B2866;
  saved in EA.CFG (view struct at file offset 0x1C). We read Kuoyi's EA.CFG from the repo
  (w6=2, d7=0xFFFF, w8=3, d9=0x1DFFB).
- 0x4CDCB8 inside draw_scene: viewport centre, object pass **0x4A7A40** (walks the object table, calls
  insert **0x4D057C**(shape CODE+0xE, x, y, z, hdg, pitch, roll, objIdx, flags<<24, class!=6), ret 0x28,
  a 0x30-byte depth-sorted record), then the scene bytecode, then the object list flush 0x4D0798.
  A drawn record is copied to 0x51CE00 (hdg 0x51CE22, pitch 0x51CE1E, roll 0x51CE20, handle 0x51CE26).
- SH interpreter: threaded code, `jmp [ebx*2+0x5183A0]`; do_start_interp = `pop esi; mov ax,[esi];
  lea esi,[esi+2]; movzx ebx,al; jmp [...]`. Scene op F8 (0x4D0C50) = object at the camera (sky);
  op 1A = call native code (world scene starts with `1A 00 dd 0x4AACF0` = T_HorizonProc, sky/ground).
- Screen = in-memory PIC at [0x501504]: +2 width, +6 height, +0xA pixels, +0x22 row pointer table.
  Viewport 0x4975F0 sets the clip globals and their 16.16 copies. Video mode globals 0x55C060..0x55C06E
  (set by 0x45DCE0; 0x55C066 aspect 0xD4 at 320x200 else 0x100). Flat fills need byte [0x501500]=1.
- Textures: op E2 name -> resource lookup 0x4A6CC0(name, 0x10C); in memory a PIC's +10 pixel pointer,
  +0x22 row table and its entries are absolute addresses.
- Colour/light: per-face colour table 0x55BF20 built by 0x4CC44C from the weather tables (0x583DAC
  shade/haze by light level, 0x5843C4/C8, 0x583DA8), cached 0x581140.. by 0x4B47B0. Weather .LAY is a PE
  module (imports _T_HorizonProc) loaded by 0x4B4370 via the module loader 0x4A6AE0; per frame
  0x4B3480(ecx = camera alt<<8) with time of day [0x552934] (seconds) blends the layer into 0x583940 and
  sets the sun vector 0x515ED0. Vertex shade op F6 uses that light.

Projection aspect: FA's view setup calls 0x4D5BA8([0x55C068]) -> 0x515F30 (0x7FFF at 640x480 and up, 0x6A3D at
320x200); 0x4CE0AD.. turns it into the y scale. Left stale (0x6A3D) the picture is squashed 17% vertically: fixed
2026-12-20 after a z-buffer comparison (silhouette IoU 0.96 with an independent projection of the same faces).

## What the emulator fakes (harness only, never delivered)

- 0x4A7A40 object pass -> our thunk that inserts the objects we pass (game object table not built).
- 0x4A6CC0 resource lookup and 0x4A6AE0 module loader -> Python (files from disk / factory LIBs).
- 0x4B31F0 object-behind-cloud test -> always visible.
- One fake game object (like sh_flow.js) for F0 blocks; SH '@' FA function imports return 0.
- Sky/horizon (T_HorizonProc) is OFF: it needs the theater's ground textures (background = palette 0x5F).
- FA's own external-view camera logic is not emulated: you give the camera position/angles (orbit/look_at).
- Not yet checked pixel-for-pixel against an in-game screenshot with a known camera.
