# Validation

Checks run on December 19, 2026 on Windows 10 (Intel Core i5-9400F, GeForce GTX 1660 SUPER). Everything listed as checked was measured or looked at; everything else is marked untested.

## Assets

| Check | Result |
| --- | --- |
| Frame count and size | 75 Alpha and 75 Additive PNGs, all 512 × 1024 RGBA |
| Transparency | Real alpha channel in every file; no black background standing in for transparency |
| Clipping | Alpha on all four canvas edges is 0 in all 150 frames; smallest transparent margin 12 px |
| Pivot and jitter | One canvas and one pivot (x 0.5, y 0.12) for every frame, layer and sheet; the main channel is generated once and does not move between drawings, only its fine edge detail is redrawn |
| Edge fringe | Transparent pixels carry the nearest visible colour (no dark halo under bilinear filtering) |
| Sheet sizes | Largest texture 4096 × 2048; none 4096 × 4096 or larger |
| Strobing | Brightest frame 19 (first impact). The second strike on frame 38 reaches 84 % of it. Smaller peaks at 22 (return stroke) and 31 (ground discharge). No full-frame white and no repeating flash pattern |
| Layers | The eight layer sheets added in order reproduce the additive composite |
| Aseprite file | Opens in Aseprite 1.3.18 batch mode; 8 layers, 75 frames, 1/30 s per frame, 6 phase tags. A flattened export differs slightly from the additive PNG because Addition layers blend differently over transparency |

## Look

| Check | Result |
| --- | --- |
| Glow off | The bolt keeps its shape, colour bands and jagged edge without the Glow layer (`Preview/GlowAndLight.png`) |
| Environment light off | The effect reads the same without the showcase floor light and reflection |
| Backgrounds | Alpha version readable on dark, bright and painted game backgrounds; additive version on dark and game backgrounds (`Preview/Backgrounds.png`). Additive light is not visible on white, as with any additive effect |
| Key frames reviewed | Anticipation (8), formation (15), smear (18), impact (19), return stroke (21), shockwave peak (24), discharge (30), second strike (38), break-up (48), residue (62) (`Preview/FrameBreakdown.png`) |

## Unity

Unity 6000.6.6f1, URP 17.6.0, 2D Renderer, Direct3D, batch mode. The sample was built by `LightningStrike2DBuilder.Build` and checked by `LightningStrike2DBuilder.Verify`. Full output: `Unity/Verification/unity_report.txt`. Captures: `Preview/UnityDemo.png`.

| Check | Result |
| --- | --- |
| Compilation | Runtime, editor scripts and both shaders compiled; 0 errors logged during verification |
| Slicing | 11 sheets × 75 sprites, uniform 256 × 512 cells, correct row-major order |
| Pivot | All sprites at 0.5 / 0.12 |
| Rendering | Demo scene rendered through URP at 0.25, 0.5, 0.6, 0.63, 0.8, 1.0, 1.25, 1.7, 2.3 and 2.6 s; the effect appears in the right phase and is hidden after 2.5 s |
| 2D light | Point `Light2D` follows the light curve: ground brightness 28 → 135 (blue channel) at impact, a second rise at the 1.25 s second strike, back to 28 after the effect |
| Toggles | Turning off Shockwave and Sparks disables those renderers |
| Animator clips | 30 fps, not looping; sprite 01 at 0 s, 19 at 0.6 s, 74 at 2.45 s, none at 2.5 s; end state is kept (no snap back to frame 1) |
| Loop timing | Duration 2.5 s, loop interval 3 s |

Not tested in Unity: interactive Play mode (batch mode runs no player loop; `Light2D` meshes were updated by calling its `LateUpdate` before capture), other Unity versions, mobile platforms, the Built-in pipeline, performance profiling.

## Godot

Untested. Godot was not installed. No Godot project is included.

## Showcase video (not in this repository)

1080 × 1920, 9:16, 60 fps, 360 frames (6.0 s), H.264 MP4, no audio track. The effect plays twice (start frames 13 and 193). Each play has two strikes, so the impacts fall on frames 49, 87, 229 and 267, the same frames as the 3D Lightning Strike showcase. Checked: frame count, size, frame rate, absence of an audio stream, key frames. A separate version carries the 3D project's sound effect, whose thunder cracks fall on the same four frames.
