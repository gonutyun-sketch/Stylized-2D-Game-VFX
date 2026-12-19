-- SPDX-License-Identifier: GPL-3.0-or-later. Copyright (C) 2026 Dotmoss.
-- Builds an editable layered Aseprite file from the per-layer PNG frames written by export_assets.py.
-- aseprite -b --script-param layers=<dir> --script-param out=<file.aseprite> --script build_aseprite.lua
local dir, out = app.params["layers"], app.params["out"]
local names = {"Glow", "Residual", "Shockwave", "GroundDischarge", "Branches", "MainLightning", "ImpactBurst", "Sparks"}
local N = 75
local spr = Sprite(512, 1024, ColorMode.RGB)
local first = spr.layers[1]
for i = 2, N do spr:newEmptyFrame() end
for f = 1, N do spr.frames[f].duration = 1 / 30 end
for _, name in ipairs(names) do
  local layer = spr:newLayer(); layer.name = name; layer.blendMode = BlendMode.ADDITION
  for f = 1, N do
    local path = string.format("%s/%s/%04d.png", dir, name, f)
    local img = Image{ fromFile = path }
    if img and not img:isEmpty() then spr:newCel(layer, f, img, Point(0, 0)) end
  end
end
spr:deleteLayer(first)
for _, t in ipairs({{1, 12, "Anticipation"}, {13, 18, "Formation"}, {19, 24, "Impact"}, {25, 36, "Discharge"}, {37, 48, "Secondary"}, {49, 75, "Dissipation"}}) do
  local tag = spr:newTag(t[1], t[2]); tag.name = t[3]
end
spr:saveAs(out)
print("ASEPRITE OK " .. #spr.layers .. " layers " .. #spr.frames .. " frames")
