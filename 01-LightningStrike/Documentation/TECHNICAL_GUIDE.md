# Technical guide

## How the effect is made

The effect is generated, not painted over a single image. `Scripts/ls2d.py` builds every drawing from vector shapes and rasterises them only at the end.

1. **Main channel.** Five designed bends set the large shape. Midpoint displacement with occasional larger kicks adds smaller bends, so turns are sharp and irregular instead of an even zig-zag. Thickness tapers toward the top and swells at four energy knots along the channel.
2. **Strokes.** Each path becomes a polygon strip in three colour bands: outer blue, inner cyan, white core. The outer band has a jagged edge and short barbs on the outside of sharp turns. With glow switched off, the bolt still reads as a solid shape.
3. **Branches.** Eight primary branches are spread over the top, middle and bottom, each with one or two sub-branches. Each branch dies on its own frame. Micro arcs appear only at fork points during the first three frames after impact.
4. **Boil.** The fine detail of the jagged edges is redrawn on every drawing from a per-frame seed, while the main shape stays fixed. That keeps the bolt alive without moving the silhouette.
5. **Ground.** Seven ground arms (three left, four right) grow outward, carry a travelling pulse, emit short upward discharges, then retreat from the outside in. The shockwave is a flat, torn ring with two crescent blades that shed fragments. Sparks come in three tiers: primary (fast, long trails), secondary (from the ground arms, decelerating) and micro (slow, rising). Each spark has its own speed, drag and lifetime.
6. **Second strike.** Two drawings before 1.233 s a dart leader runs back down the existing channel. Then the whole channel strikes again for four drawings with half of the branches, a smaller impact star, a second, smaller shockwave, its own sparks and six new ground arcs. Real lightning restrikes along the same ionised path, which is why the silhouette repeats.
7. **Dissipation.** After the discharge the channel is cut into pieces. Each piece drifts, shrinks and fades on its own clock and turns violet, then dark blue. Pieces briefly reconnect four times.
8. **Raster.** Each layer and band is rasterised at 3× and box-filtered down. Glow is computed from the core and inner bands with two Gaussian blurs and kept as its own layer.

## Palette

| Role | Hex |
| --- | --- |
| Core | `#EAFBFF` |
| Inner | `#46E6FF` |
| Outer | `#2266FF` |
| Secondary (violet) | `#8C52FF` |
| Residue | `#0B1D5C` |
| Outline (alpha version) | `#06102E` |

These are the same values as the 3D Lightning Strike.

## Sprite sheet specifications

All sheets: 75 frames, 30 fps, row-major order from the top left, no padding between cells. Every frame has at least 12 px of transparent margin at full size (6 px Standard, 3 px Light), so neighbouring cells never bleed. Pivot x 0.5, y 0.12 from the bottom.

| File | Atlas | Cell | Grid | Frames | Blend |
| --- | --- | --- | --- | --- | --- |
| `SpriteSheets/LightningStrike_Alpha_HQ_8x2_1of5` … `5of5` | 4096 × 2048 each | 512 × 1024 | 8 × 2 | 16, 16, 16, 16, 11 (first frames 1, 17, 33, 49, 65) | Alpha |
| `SpriteSheets/LightningStrike_Alpha_Standard_15x5` | 3840 × 2560 | 256 × 512 | 15 × 5 | 75 | Alpha |
| `SpriteSheets/LightningStrike_Alpha_Light_15x5` | 1920 × 1280 | 128 × 256 | 15 × 5 | 75 | Alpha |
| `Flipbooks/LightningStrike_Additive_Standard_15x5` | 3840 × 2560 | 256 × 512 | 15 × 5 | 75 | Additive |
| `Flipbooks/LightningStrike_Additive_Light_15x5` | 1920 × 1280 | 128 × 256 | 15 × 5 | 75 | Additive |
| `Masks/LightningStrike_Mask_Standard_15x5` | 3840 × 2560 | 256 × 512 | 15 × 5 | 75 | Data (R energy, A coverage), linear |
| `Layers/LightningStrike_<Layer>_Standard_15x5` (8 files) | 3840 × 2560 | 256 × 512 | 15 × 5 | 75 | Additive |
| `PNGSequence/Alpha/LightningStrike_0001.png` … `0075` | — | 512 × 1024 | — | 75 | Alpha |
| `PNGSequence/Additive/LightningStrike_0001.png` … `0075` | — | 512 × 1024 | — | 75 | Additive |

Layers: `Glow`, `Residual`, `Shockwave`, `GroundDischarge`, `Branches`, `MainLightning`, `ImpactBurst`, `Sparks`. Added together in this order they reproduce the additive composite.

No texture is 4096 × 4096 or larger. The atlases are not powers of two. Modern engines accept that; if your target requires powers of two, use the HQ sheets or the PNG sequence and pack your own atlas.

`Assets/LightningStrike_Assets.json` lists every sheet with its grid, frame count and first frame, plus `light_curve`: one light strength value per frame (0 to 1.28) for driving a 2D light or screen tint.

## Recolour mask

The mask stores how hot each pixel is: 1.0 core, 0.72 inner, 0.42 outer, 0.30 violet, 0.12 residue, about 0.2 for glow. A shader maps that value through a four-colour ramp. Because the ramp ends at the core colour, any outer colour keeps a white-hot centre. `Unity/…/Shaders/LightningRecolor2D.shader` is a working example.

## Regenerating

Requirements: Python 3.10 or later with NumPy, SciPy and Pillow. Aseprite and Blender are only needed for the layered file and for video encoding.

```
python Scripts/export_assets.py Assets <folder for layer frames>
aseprite -b --script-param layers=<folder for layer frames> --script-param out=Source/LightningStrike2D.aseprite --script Scripts/build_aseprite.lua
python Scripts/showcase.py <frame folder> 1080
blender -b --factory-startup -P Scripts/encode_blender.py -- <frame folder> <out.mp4>
```

`showcase.py` renders the 60 fps presentation: two strikes (start frames 13 and 193, impacts on frames 49 and 229, the same frames as the 3D showcase), each 1/30 s drawing held for two frames, a flat grid floor, a soft floor reflection and environment light from `light_curve`. Use `--glow 0`, `--env 0`, `--refl 0` or `--bg bright|game` for comparisons. `encode_blender.py` takes the video size from the first frame and writes silent H.264 MP4 at 60 fps.
