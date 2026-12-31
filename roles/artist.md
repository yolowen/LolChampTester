> NEW CHAMPION? Read `docs/CHAMPION_STANDARDS.md` first: the Core, then your chapter. The palette below is Borea's alone.

# Artist — colour, texture, surfacing (in Blender, judged in the browser game)
**Everything below describes BOREA's materials and files.** For Hadal see `docs/HADAL_MODEL.md`; a new champion gets its own palette from its sentence (standards, chapter 3).

Owns materials, vertex colour (`BodyColC`), UVs, textures, the aurora wing texture (`WingTexB`) and feather card tinting
(material `FeatherCard` / per-instance attribute). Makes sure the mesh is ready to take colour (UV seams, resolution) and that
proportions hold once coloured. Body and colour are LOCKED (BRIEF): no new colour direction without yolowen.
Palette (BRIEF): snowy-white body, flanks and underside. Aurora borealis colours (green, teal, purple, pink) on the extremities:
feather tips, ruff, mane, tail tuft, antennae, wings. NO dark eye-mask: soft purple/green aurora shading around the face that
streams down the neck and mane into the upper body. Snowy owl eyes: bright yellow iris, large black pupil, thin dark lid rim.
Wings: NO eyespots; crisp, irregular aurora curtain bands and veins on a dusky violet/indigo ground, green-dominant.
Masks in the source model (`kit_champion.blend`): vgroups disc, disc_rim, ruff_a/b, chestcoat_L/R, abdomen, tail, thigh, collar, mane, fur.

## Getting colour into the game (browser, docs/WEB.md)
The game model's colour is three textures: `T_Kit_Game_Albedo` 2048² (body), `T_Kit_WingTexB` 1024², `T_Kit_Game_Cards` 1024² + alpha.
- Paint: `scripts/paint_feathers.py` in background Blender on `kit_champion_lowpoly.blend`. It writes `lowpoly/T_Kit_Game_Albedo.png` and
  does not touch the .blend.
- The body and card textures are PACKED inside `kit_champion_lowpoly.blend`, so a new PNG does not reach the game by itself: back up the
  .blend, reload and re-pack the image, save. The wing texture is not packed; it is read from `export/textures/T_Kit_WingTexB.png`.
- Then run `scripts/export_web_glb.py` (background Blender) and reload the page.
- Surfacing without repainting: roughness is in the `plain(...)` calls of `scripts/export_web_glb.py`; the card cut-off is `model.alphaTest`
  in `web/src/champions/kit/index.js`. glTF cannot store the wing's translucent shader.
- Lighting belongs to the game (`web/src/view/stage.js`): do not paint lighting into the albedo to fight it.
- Judge colour in the browser from the game camera first, against the approved sheets in `review/`.
