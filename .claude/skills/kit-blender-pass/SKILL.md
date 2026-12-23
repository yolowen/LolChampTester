---
name: kit-blender-pass
description: Procedure for a Blender Agent executing one modelling/surfacing pass on the Kit Champion Blender files through the Blender MCP connector: load kit_lib, inspect, change, render, contact sheet, report.
---

# Kit Champion — one Blender pass (Claude Code)

Tools: load `mcp__Blender__execute_blender_code` (and `mcp__Blender__get_blendfile_summary_path_info` if needed)
with one ToolSearch `select:` call. Blender 5.2 must be open on yolowen's PC. The game uses `kit_champion_lowpoly.blend`; `kit_champion.blend` is
the detailed source model. Work in the file the brief names. Put return values in `result`.
(Cowork copy of this skill: `skills/kit-blender-pass/SKILL.md`; keep both in sync.)

1. Read `docs/TECH_RULES.md` and `docs/SCENE.md` with the Read tool. Do not re-derive object names by probing.
   SCENE.md lists `kit_champion.blend` only; in the game file, look inside the `GAME` collection.
2. First script line: `exec(open(r"C:\Champ Tester\scripts\kit_lib.py").read())` → `kit` object.
3. Inspect only what the brief touches (one short script). Confirm assumptions before changing anything.
4. Make the change in small scripts (≤80 lines each). `kit.save()` after each step. Use
   `kit.set_scatter(obj, mod, density=..., size=..., lift=..., flow=(..), mask='vg')` for feather scatters —
   it casts to float and update_tags.
5. Render with `kit.render_views("<pass>", ["body34","front","side","moba","face34"], hide=[...])`
   (views: front, body34, side, rear34, moba, face34, facefront). Each render must stay under ~15 s.
6. `kit.contact_sheet("<pass>")` → `review/<pass>.png` and `review/latest.png`. Read (view) that ONE image.
   Keep improving it until it looks finished from the game camera. When two rounds in a row bring no clear
   improvement, stop and report what still looks off. Keep failed attempts out of `renders/current/`.
7. If the brief conflicts with `docs/BRIEF.md`, stop and say so instead of doing it.
8. If object/vgroup/modifier names changed in `kit_champion.blend`: `kit.scene_dump()`.
9. Report in ≤15 lines: changes (object/vgroup/modifier names + key values), sheet path, honest critique against
   the brief, flags for Artist/Animator, any new TECH_RULES gotcha. No narration of the process.
