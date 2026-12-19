# User guide

## What you get

2D Lightning Strike is a side-view lightning effect drawn as a sequence of 75 vector drawings at 30 fps (2.5 seconds). It is not pixel art and not a flattened 3D render. Every element is its own layer, so you can use the composite or rebuild the effect from parts.

| Phase | Frames (30 fps) | Time |
| --- | --- | --- |
| Anticipation: ground crackle, shards drawn toward the impact point, charge at the origin | 1–12 | 0.00–0.40 s |
| Formation: stepped leader with forks, upward streamer from the ground | 13–17 | 0.40–0.57 s |
| Smear: one stretched drawing with speed lines | 18 | 0.57 s |
| Impact frame: white star, ground flash, radial lines | 19 | 0.60 s |
| Return strokes and burst opening into shards | 20–24 | 0.63–0.80 s |
| Ground discharge, shockwave and sparks | 20–36 | 0.63–1.20 s |
| Second strike: a dart leader runs back down the channel (36–37), the whole bolt strikes again with branches, a smaller impact flash, a second shockwave and sparks (38–41) | 36–41 | 1.17–1.37 s |
| Dissipation: the channel breaks into pieces that reconnect briefly and fade one by one | 31–75 | 1.00–2.50 s |

Frame 19 (0.600 s) is the first impact and frame 38 (1.233 s) the second. Both match the 3D Lightning Strike and its sound effect, which has a thunder crack at each of these moments.

## Which file to use

| You want | Use |
| --- | --- |
| The full effect in any engine, normal alpha blending | `Assets/SpriteSheets/LightningStrike_Alpha_*` or `Assets/PNGSequence/Alpha/` |
| The full effect as light (additive blending) | `Assets/Flipbooks/LightningStrike_Additive_*` or `Assets/PNGSequence/Additive/` |
| To switch parts on and off, or retime them | `Assets/Layers/` (one sheet per element, all on the same grid and pivot) |
| A different colour with the white core kept | `Assets/Masks/LightningStrike_Mask_Standard_15x5.png` with a ramp shader (Unity shader included) |
| To repaint frames by hand | `Source/LightningStrike2D.aseprite` (8 layers, 75 frames, phase tags) |
| To regenerate everything with other settings | `Scripts/` (Python) |

## Alpha or additive

- **Alpha** sheets have opaque colour bands and a thin dark outline. They stay readable on bright and busy backgrounds. Use them for daylight scenes, UI layers or engines without additive blending.
- **Additive** sheets are pure light: the RGB is the light colour and alpha is its strength. Blend with `SrcAlpha, One`. They look best on dark and mid-tone scenes. On a white background additive light cannot be seen, which is true of any additive effect.

The colour of fully transparent pixels is filled with the nearest visible colour, so bilinear filtering and mipmaps add no dark fringe.

## Placing the effect

All frames share one canvas and one pivot. The pivot is the impact point: x = 0.5, y = 0.12 measured from the bottom of the frame. Put the pivot on your ground line. The bolt then extends upward and the ground discharge spreads left and right along the ground.

The effect is drawn for side view. For top-down or three-quarter games, use the `GroundDischarge`, `Shockwave`, `ImpactBurst` and `Sparks` layers as a ground hit and draw the bolt separately or omit it. These layers are still drawn from the side, so they will not look like a top-down ring.

## Customization

In Unity, the `LightningStrike2D` component exposes speed, tint, glow intensity, loop, light intensity and toggles for shockwave, sparks and ground discharge. The Recolor prefab changes the core, inner, outer and residue colours from the mask. In other engines, apply the same ideas: hide layer sprites to toggle parts, change the playback rate for speed, scale the node for size.

To change the drawing itself, edit `DEFAULTS` in `Scripts/ls2d.py` (seed, palette, glow, impact scale, branch count, shockwave, sparks, ground discharge) and run `Scripts/export_assets.py`. A new seed gives a new bolt with the same timing.
