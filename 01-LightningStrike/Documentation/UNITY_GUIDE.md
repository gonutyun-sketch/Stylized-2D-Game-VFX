# Unity guide

Tested with Unity 6000.6.6f1, Universal Render Pipeline 17.6 and the 2D Renderer on Windows 10 (Direct3D). Other versions are untested.

## Requirements

- Unity 6 with `com.unity.render-pipelines.universal` 17.6 and `com.unity.2d.sprite`
- A URP asset that uses the **2D Renderer**. The package includes one (`Settings/LightningStrike2D_URP.asset`); assign it in Project Settings → Graphics if your project has no 2D renderer yet.

## Import

1. Assets → Import Package → Custom Package → `Unity/LightningStrike2D_URP2D.unitypackage`.
2. Everything is placed in `Assets/Dotmoss/LightningStrike2D/`.
3. Open `Scenes/LightningStrike2D_Demo.unity` and press Play. The strike repeats every 3 seconds.

The textures are already imported as sliced sprites (15 × 5 cells of 256 × 512, pivot 0.5 / 0.12, 256 pixels per unit, no mipmaps, bilinear, uncompressed). To reslice after replacing a texture, run **Tools → Dotmoss → 2D Lightning Strike → Rebuild Sample**. It reapplies the import settings and regenerates the clips, Animator controllers, materials, prefabs and demo scene.

## Prefabs

| Prefab | How it plays | Use it for |
| --- | --- | --- |
| `LightningStrike2D_Layered` | `LightningStrike2D` component, 8 additive layer renderers, 2D point light | Full control: toggles, glow strength, speed, tint, looping |
| `LightningStrike2D_Additive` | Animator with one clip (`Strike`), additive composite, 2D light animated by the clip | Simple one-shot on dark scenes |
| `LightningStrike2D_Alpha` | Animator with one clip, alpha composite with dark outline, `Sprite-Unlit-Default` | Bright or busy backgrounds |
| `LightningStrike2D_Recolor` | `LightningStrike2D` component, recolour shader on the mask sheet | Other colours with a white core |

The Animator prefabs play once when enabled and hide after the last frame. Set the `Play` trigger to strike again.

## LightningStrike2D component

| Field | Effect |
| --- | --- |
| Frames Per Second, Speed | Playback rate. Speed 0.5 is half speed. |
| Play On Enable, Loop, Loop Interval | One-shot by default. With Loop on, the strike restarts every Loop Interval seconds. |
| Tint | Multiplies every layer. For a hue change with a white core use the Recolor prefab. |
| Glow Intensity | 0 hides the Glow layer, 1 is the original strength. |
| Shockwave, Sparks, Ground Discharge | Show or hide those layers. |
| Drive Recolor, Core / Inner / Outer / Residue Color | Colours for the recolour shader. |
| Strike Light, Use Light, Light Intensity, Light Curve | A `Light2D` whose intensity follows the per-frame light curve. It lights sprites that use `Sprite-Lit-Default`. |

From code: `Play()`, `StopAndHide()`, `SetTime(seconds)`, `IsPlaying`, `Duration`.

## Materials and shaders

- `Dotmoss/2D/Lightning Additive`: `Blend SrcAlpha One`, intensity slider. Used by the layered and additive prefabs.
- `Dotmoss/2D/Lightning Recolor`: maps the mask's energy value through core, inner, outer and residue colours. Additive.
- The alpha prefab uses URP's `Sprite-Unlit-Default`, so scene lighting does not darken it.

## Sorting

The effect renderers use sorting order 10 to 17 on the Default sorting layer. Put them above your ground and characters, or move them to your own VFX sorting layer.
