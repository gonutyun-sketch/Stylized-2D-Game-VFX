# Compatibility

## Files

| Format | Notes |
| --- | --- |
| PNG sequences and sheets | 8-bit RGBA, straight (non-premultiplied) alpha, sRGB. Readable by every engine and image editor. |
| Mask | 8-bit RGBA. Import as linear (sRGB off). |
| `LightningStrike_Assets.json` | Plain JSON. |
| `LightningStrike2D.aseprite` | Saved with Aseprite 1.3. Layers use the Addition blend mode, so a flattened export from Aseprite is close to, but not identical with, the additive PNGs (blending over transparency differs). Use it for editing and repainting; use the PNGs for shipping. |
| `LightningStrike2D_URP2D.unitypackage` | Unity 6 with the Universal Render Pipeline and the 2D Renderer. |

## Engines

| Engine | Tested | Notes |
| --- | --- | --- |
| Unity 6000.6.6f1, URP 17.6, 2D Renderer, Windows 10, Direct3D | Yes | See VALIDATION.md for what was checked. |
| Unity 6000.x with URP 17 | No | Expected to work; the package uses public URP 2D APIs only. |
| Unity Built-in Render Pipeline | No | The sheets and the Animator prefabs work with the default sprite material. The custom shaders and `Light2D` require URP. |
| Godot 4 | No | Godot was not available during testing. See GODOT_GUIDE.md. |
| GameMaker, Defold, Cocos, Phaser, Construct, custom engines | No | Standard sprite sheets. Use additive blending (`SrcAlpha, One`) for the additive sheets. |

## Required packages (Unity)

`com.unity.render-pipelines.universal` 17.6 and `com.unity.2d.sprite`. Nothing else is required.

## Texture limits

The largest texture is 4096 × 2048 (High Quality pages). Standard sheets are 3840 × 2560, Lightweight sheets 1920 × 1280. If a target platform limits textures to 2048, use the Lightweight sheets or the PNG sequence.
