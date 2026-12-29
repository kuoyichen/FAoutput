# Kuoyi's painted textures -> FA PIC with clean single-line seams

Kuoyi standing rule (2026-12-29, F-16 spine / CFT, "非常滿意 以後我給你貼圖就要這樣做"): whenever he gives a painted texture
picture for a part, put it into the PIC and redraw every skin seam as ONE straight 1-texel line, like the stock FA skin
seams. Never ship seams resampled from his picture as they are: downsampling turns a line into dots 1-2 texels off a
line, which looks broken.

Reference implementation: `tools/shgen/f16/f16_sc_pic.py` (CLEAN=1, default), used by `build_spine_cft.sh`.

## 1. Input
- His picture: views of the part on black (side view(s), top view), nose to the left, baked shading allowed.
- Split the picture into views by its non-black row bands. The first band is the left side view and the third is the top
  view; check the order for each new picture.

## 2. Where the texture goes
- Find PIC texels that NO face of ANY SH sharing that PIC uses. Rasterise every face's UV polygon (fexp.cjs) of all users
  (e.g. F16, F16D, F16XL and the variants). F-16 example: rows 226-255, u 0-177.
- Prefer rows < 256 so faces can use u8 UVs (flag 0x100). u16 UVs cost 2x bytes per face.
- Unrolled strip per part: column = position along the body (fwd), row = arc fraction around the section (spine: base ->
  top centre line; CFT: inner base -> outer base). The right side and the mirrored left side use the same strip.

## 3. Sampling
- Each strip texel = a surface point from the rings (3D point at fwd f, arc a). Paint it from the side view if the surface
  faces sideways, else from the top view. Choose the view PER ROW by the mean normal, not per texel: per-texel switching
  gives blotches.
- Fit the picture column by column to the part's silhouette: picture height for side views, width for top views.
- Normalise each view to the same median brightness. Soften the baked shading (CON ~0.45), because FA lights the faces
  as well.

## 4. Base + seams (the important part)
- Base: the picture blurred (box ~13 px), sampled per texel, then a row-wise running mean along fwd (~21 texels). The
  result is smooth with no dither noise.
- Seam detection: sample the picture at 4x the strip resolution. A line pixel is one darker than the local blur by more
  than ~12-28 grey levels. Run Hough (OpenCV HoughLinesP, `pip install opencv-python-headless`) on that mask.
- Snap: pieces within 12 deg of level go to one row, pieces within 12 deg of upright go to one column (average position).
- Merge: level (upright) pieces on neighbouring rows (columns, within 2) that overlap or have gaps of 2 or less become ONE
  line, at the row/column that holds most of their length.
- Drop leftovers shorter than 4 texels (level) or 2 texels (upright): these are rivet rows and noise. Rivets are not
  drawn. Vents become simple outlines.
- Draw each seam as a 1-texel line (cv2.line, LINE_8, no anti-aliasing) in one dark grey (156 on the F-16 grey).
  Quantise the base to the grey ramp 144-159.

## 5. Faces
- Textured faces: 0x76c (u16 index, u8 UV, lit, no Gouraud). A painted texture needs no Gouraud underlay, so F6 records
  are not needed, which saves bytes.
- Render the result (fa_render, sheet), run the painter check, and show Kuoyi the strip preview and model views.
