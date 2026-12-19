# Godot guide (unverified)

Godot was not installed on the machine used to make this release, so no Godot project is included and nothing in this guide has been tested. The steps use standard Godot 4 nodes and should work, but treat them as a starting point.

1. Copy `Assets/SpriteSheets/LightningStrike_Alpha_Standard_15x5.png` (or the additive flipbook) into your project. In the Import dock set Filter to Linear and turn mipmaps off. Reimport.
2. Add an `AnimatedSprite2D`. Create a new `SpriteFrames` resource and use "Add frames from sprite sheet" with 15 horizontal and 5 vertical cells. Select all 75 frames in order.
3. Set the animation speed to 30 FPS and turn Loop off.
4. Offset: with `centered` on, set `offset` to `(0, -0.38 * cell height)` so the impact point sits on the node origin. For the Standard sheet the cell is 256 × 512, so the offset is `(0, -194.6)`.
5. Additive version: give the sprite a `CanvasItemMaterial` with Blend Mode set to Add.
6. Light: add a `PointLight2D` as a child with a soft radial texture, colour `#5599FF`, and animate its `energy` with an `AnimationPlayer` using the values in `light_curve` of `Assets/LightningStrike_Assets.json` (one value per frame).
7. Layers: create one `AnimatedSprite2D` per layer sheet in `Assets/Layers/` with identical settings and play them together.
