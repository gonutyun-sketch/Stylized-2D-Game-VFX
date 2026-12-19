# 2D Lightning Strike

![2D Lightning Strike: impact frame, ground discharge and shockwave](Preview/Hero.png)

## Overview

A side-view lightning strike for 2D games, drawn in a stylized anime-VFX style at high resolution. A stepped leader forks down from the sky, one smear frame snaps it to the ground, a white impact frame hits, and the energy spreads left and right along the ground with a torn shockwave and three tiers of sparks. At 1.23 s the bolt strikes a second time down the same channel, then the channel breaks into pieces that reconnect briefly and fade one by one.

Every frame is generated from vector shapes and kept in separate layers. Nothing is a flattened 3D render or a single image warped across frames.

## Preview

![Ten key frames from anticipation to residue](Preview/FrameBreakdown.png)

![The Standard alpha sprite sheet, 15 × 5 cells](Preview/SpriteSheetPreview.png)

![The same frames on dark, bright and game backgrounds](Preview/Backgrounds.png)

## Included Assets

| Folder | Contents |
| --- | --- |
| `Assets/PNGSequence/` | 75 transparent RGBA frames, 512 × 1024, in an Alpha and an Additive version |
| `Assets/SpriteSheets/` | Alpha sheets: High Quality (512 × 1024 cells, five 4096 × 2048 pages), Standard (256 × 512 cells) and Lightweight (128 × 256 cells) |
| `Assets/Flipbooks/` | Additive flipbooks, Standard and Lightweight |
| `Assets/Layers/` | Eight layer sheets: Main Lightning, Branches, Impact Burst, Ground Discharge, Shockwave, Sparks, Residual, Glow |
| `Assets/Masks/` | Grayscale energy mask for recolouring with a white core |
| `Assets/LightningStrike_Assets.json` | Grid, frame count, pivot and a per-frame light curve for every sheet |
| `Source/LightningStrike2D.aseprite` | Editable layered file: 8 layers, 75 frames, phase tags |
| `Scripts/` | Python generator, asset exporter, showcase renderer, Aseprite builder |
| `Unity/LightningStrike2D_URP2D.unitypackage` | Unity 6 URP 2D sample: prefabs, Animator clips, materials, shaders, 2D light, demo scene |
| `Documentation/` | User, Unity, Godot and technical guides, a Korean guide (`GUIDE_KO.md`), compatibility and validation reports |

## Features

- Irregular main channel with designed bends, tapering, energy swellings and a jagged outer edge that reads without glow
- Primary branches at the top, middle and bottom with staggered deaths, micro arcs only at forks
- Anticipation, a smear frame, a hard impact frame, return strokes, a full second strike and a broken-up dissipation, all hand-timed
- Asymmetric ground discharge with pulses and upward discharges, a torn flat shockwave, sparks with individual speed, drag and lifetime
- Alpha version with a dark outline for bright backgrounds, additive version for dark scenes
- Two strikes per effect at 0.600 s and 1.233 s, the same palette and timing as the 3D Lightning Strike, so its sound effect fits without editing

## Quick Start

**Any engine.** Import `Assets/SpriteSheets/LightningStrike_Alpha_Standard_15x5.png`, slice it into 15 × 5 cells of 256 × 512, play the 75 frames at 30 fps without looping and set the pivot to x 0.5, y 0.12. Put the pivot on the ground line.

**Unity 6 (URP 2D Renderer).** Import `Unity/LightningStrike2D_URP2D.unitypackage`, open `Assets/Dotmoss/LightningStrike2D/Scenes/LightningStrike2D_Demo.unity` and press Play. Drag a prefab from `Prefabs/` into your scene. See the [Unity guide](Documentation/UNITY_GUIDE.md). 한국어 안내: [GUIDE_KO.md](Documentation/GUIDE_KO.md).

**Godot 4.** See the [Godot guide](Documentation/GODOT_GUIDE.md). It has not been tested.

## Sprite Sheet Specifications

| Sheet | Atlas | Cell | Grid | Frames | FPS | Blend |
| --- | --- | --- | --- | --- | --- | --- |
| Alpha HQ (5 pages) | 4096 × 2048 | 512 × 1024 | 8 × 2 | 75 (16 per page, 11 on the last) | 30 | Alpha |
| Alpha Standard | 3840 × 2560 | 256 × 512 | 15 × 5 | 75 | 30 | Alpha |
| Alpha Lightweight | 1920 × 1280 | 128 × 256 | 15 × 5 | 75 | 30 | Alpha |
| Additive Standard | 3840 × 2560 | 256 × 512 | 15 × 5 | 75 | 30 | Additive (`SrcAlpha, One`) |
| Additive Lightweight | 1920 × 1280 | 128 × 256 | 15 × 5 | 75 | 30 | Additive |
| Layers, Mask | 3840 × 2560 | 256 × 512 | 15 × 5 | 75 | 30 | Additive / data |

Order: row by row from the top left. Padding: none, with at least 6 px of transparent margin inside each Standard cell. Pivot: x 0.5, y 0.12 from the bottom (the impact point). Impacts on frames 19 and 38. Details in the [technical guide](Documentation/TECHNICAL_GUIDE.md).

## Engine Compatibility

| Engine | Status |
| --- | --- |
| Unity 6000.6.6f1, URP 17.6, 2D Renderer, Windows | Tested: import, slicing, pivot, prefabs, Animator clip, shaders, 2D light, toggles and demo scene rendering. See [validation](Documentation/VALIDATION.md). |
| Other Unity versions, Built-in pipeline | Untested. The sheets work anywhere; the shaders and Light2D need URP. |
| Godot 4 | Untested. Guide only. |
| Other engines | The PNG sequences and sheets are standard RGBA PNG and need no special support. |

Full notes in [COMPATIBILITY.md](Documentation/COMPATIBILITY.md).

## Customization

Speed, size, tint, glow strength, loop interval, 2D light strength and toggles for shockwave, sparks and ground discharge are exposed on the Unity component. The Recolor prefab changes core, inner, outer and residue colours from the mask and keeps the core white. To redraw the effect, change the seed, palette or element switches in `Scripts/ls2d.py` and run the exporter. See the [user guide](Documentation/USER_GUIDE.md).

## License

Assets, the Aseprite file, the Unity package and documentation: 2D Lightning Strike Asset License v1.0. Free for personal and commercial games with credit; do not resell the asset itself. Generator scripts in `Scripts/`: GPL-3.0-or-later. See [LICENSE.md](LICENSE.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Credits

Dotmoss
