---
name: kit-unreal-pass
description: RETIRED 2026-12-21, do not use (the project moved to the browser, see docs/WEB.md). Was the procedure for the Unreal Agent executing one pass inside the MobaArena UE 5.8 project through the unreal-mcp server - discover tools, change, verify, capture, contact sheet, report.
---

# Kit Champion — one Unreal pass (Cowork copy; Claude Code version in .claude/skills/)

> RETIRED 2026-12-21: the game runs in the browser (docs/WEB.md) and the Unreal project was removed. Kept as history.

Tools: `mcp__unreal-mcp__list_toolsets`, `mcp__unreal-mcp__describe_toolset`, `mcp__unreal-mcp__call_tool` (already
loaded when the `unreal-mcp` server is approved). The Unreal Editor must be open on MobaArena with the MCP server up
(`http://127.0.0.1:8000/mcp`; if it does not answer, yolowen runs `ModelContextProtocol.StartServer` in the editor console).
(Keep in sync with `.claude/skills/kit-unreal-pass/SKILL.md`. Tool names there are Claude Code's `mcp__unreal-mcp__*`; in Cowork use the unreal-mcp connector's equivalents.)

1. Read `docs/UNREAL.md` and `export/README_UE5.md` with the Read tool. Do not re-derive asset paths by probing.
2. Call `list_toolsets` once. `describe_toolset` ONLY for the toolsets the brief touches (each description is 5–20 KB).
   Every call is `call_tool(toolset_name=<full id, e.g. editor_toolset.toolsets.scene.SceneTools>, tool_name=<short
   name, e.g. add_to_scene_from_asset>, arguments={...})`. Object arguments are `{"refPath": "<path>"}`.
3. Sanity first (one round): `SceneTools.get_current_level`, `AssetTools.find_assets("/Game/KitChampion", "")`,
   `EditorAppToolset.IsPIERunning` (stop PIE before editing assets).
4. Work in small steps. Read every return value; `null` is success for void tools, `false` is a failure. After each step
   that changes assets: `AssetTools.save_assets([...paths])`. Levels cannot be saved over MCP — tell the PM/yolowen.
5. Captures: `EditorAppToolset.CaptureViewport` with an explicit `captureTransform` from the standard views in
   `docs/UNREAL.md` and `annotations` all zeros (the parameter is required). The ~3 MB base64 result lands in a
   tool-results file; decode it with `python scripts/ue_capture_decode.py <tool-results file> review/<pass>_<view>.png`.
   Build the sheet with `scripts/ue_sheet.py` (background Blender; system Python has no Pillow):
   `"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --python scripts/ue_sheet.py -- <pass> <view1.png> <view2.png> ...`
   → `review/<pass>.png` and `review/latest.png`. Read (view) that ONE image. Iterate at most twice.
6. Never: touch the Blender files or `export/`; delete/move assets outside `/Game/KitChampion/`; change project
   settings, plugins or input; run Live Coding builds. If the brief needs a re-export, say so and stop.
7. If the brief conflicts with `docs/BRIEF.md` or `export/README_UE5.md`, stop and say so instead of doing it.
8. New gotcha learned → one line in `docs/UNREAL.md` (Gotchas section).
9. Report in ≤15 lines: changes (asset paths + key values), numbers (tris/verts/bones/sections), sheet path, honest
   critique against the brief, flags for other roles. No narration of the process.
