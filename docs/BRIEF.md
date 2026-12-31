# BRIEF — vision and locked decisions (do not relitigate without yolowen)
This file is about Borea. What holds for EVERY champion: `docs/CHAMPION_STANDARDS.md`.

**NAME AND STORY (yolowen, 2026-12-23).** The champion is **Borea, The Colors of the Sky**. A legendary figure that seeds the colors in the night sky. Without it, the sky would be gray and colorless.
Majestic. "Kit" was the working name: files, folders, code and older notes keep it, everything a player sees says Borea.
Name check (PM, 2026-12-23, two web searches, not a trademark check): no game character found that is called exactly "Borea"; a *Boreas* exists in Xenoblade Chronicles 2 and in Ash Echoes. yolowen was told and raised no objection.

**BODY + COLOUR LOCKED by yolowen 2026-10-31** (state = review/cleanup_pass.png, file backup kit_champion_pre_cleanup.blend
is the pre-lock point). No further shape/colour work without yolowen. yolowen 2026-10-31 then authorised fixing the PM's
flagged polish items during export prep (plume paddle, spine feathers under wings, wing curtain regularity, deformation
issues) — the look must otherwise stay as locked.

**What it is.** A League of Legends-style bruiser champion: owl-moth hybrid with large aurora wings (no eyespots). Prototype
for a MOBA, so the arena camera is ~55° overhead; the ¾ and overhead views matter more than the front.
Read: durable, calm, watchful, majestic — not cute, not bear.

**Silhouette.** Moth-forward: slimmer elongated body, thorax + clearly ringed abdomen, thick furred tail with a tuft,
big wings. Durability lives in the FOREFRONT only: scapular/withers mass, forelegs ×1.12/1.08, stance x≈0.50,
open-front shoulder ruff. Hindquarters, abdomen, tail, antennae and wings stay lean and moth-like — moth motifs are
never traded for bulk. Volibear/bear is the explicit anti-reference.

**Neck + head carriage.** Neck 1.5× in an S-curve, head carried forward and high (Aurorus posture, not design),
mane down the neck. Rest pose = scanning its environment (5° forward-down, ~10° yaw); never tilted up at the camera.
Idle head sweep belongs to the Animator.
Antennae (yolowen 2026-10-31): feathery moth plumes SWEPT BACK, LOW over the crown/mane (luna/atlas moth at rest) —
never upright pairs that read as bunny ears from the front.

**Head ("Head A").** Sculpted skull with a subtle facial-disc edge, heavy brow overhang, eyes large and expressive but
not cute and fully open (no sculpted lid ridge). Beak (yolowen 2026-10-31, supersedes "short tucked"): a bigger,
strongly hooked raptor beak built for tearing flesh — deep curved culmen, sharp overhanging tip, clearly visible from
front and ¾; must never read as a proboscis or a tooth. Base still fused into a cere / emerging from the disc feathers. Facial disc = tiny flat
radiating feather cards (`HeadA.Disc` + `DiscRim`); strand fur only behind the disc.
Eyes (yolowen 2026-10-31): SNOWY OWL — bright yellow iris, large black pupil, thin dark lid rim; not a raptor eye.
NO dark eye-mask. Instead soft purple/green aurora shading around the face that streams down the neck/mane into
the upper body. (The bare skin ring around the eyes/chin was made for the old mask — may now be feathered/shaded.)

**Surfacing.** Feather cards everywhere, swept back and down; fur only at collar/mane and back of head.
Feather emphasis (yolowen 2026-10-31, see refs/yolowen_feather_notes_2026-10-31.webp): the mane/neck featherwork is the
model to follow. Build that heavy, aurora-tipped feathering out along the SPINE (dorsal feather line from the mane
back over the thorax), the LOWER SHOULDER (over the upper foreleg), the shoulder flank at the wing root and the rear
of the thorax. Hindlegs are currently too heavily feathered relative to the rest — quiet them down for cohesion.
Colours (yolowen 2026-10-31): AURORA BOREALIS theme — pinks, purples, greens (+teal) — over a snowy-white body. Body,
flanks, underside stay white; aurora lives on the extremities (feather tips, ruff, mane, tail tuft, antennae, wings)
plus the face→neck→upper-body stream above. It must read clearly; the first pass was too white.
Wings (yolowen 2026-10-31): NO eyespots — variant B, aurora curtain bands + veins, refined to read as a real aurora
(green-dominant curtains, pink/purple at the edges, deeper ground), not a uniform pastel rainbow. Colour goes on BEFORE
further silhouette tuning — white-on-white exaggerates bulk.

**Wings in play (yolowen 2026-10-31).** Grounded = wings FOLDED as a tented roof (classic moth at rest: both pairs swept
back and angled down over the back, hindwings tucked under forewings; aurora reads as two long bands from MOBA).
Roof angle ≈35° from horizontal (yolowen 2026-10-31: between the steep 47° tent and the flat 22°). Wing curtains: crisp,
on the dusky violet/indigo ground (pass 3 look) with irregular spacing/forks/waver — never soft/tie-dye.
Flying = wings spread and flapping. Takeoff/land clips carry the fold↔spread transition. Bind/rest pose stays spread.
**Performance budget (yolowen 2026-11-02).** Built to LEAGUE OF LEGENDS standards so it runs on low-end machines: target
≈12–15k triangles total (body+head ≈6–9k, wings a few hundred), one hand-painted-style colour texture (~2048²) + small
wing texture if needed, normal maps only if cheap (prefer none). Silhouette breakup is MODELLED into the low-poly edge
(feather-tip zigzags), not cards; transparent cards minimised (≤ ~20, plume/antennae only). The detailed card model
is the bake/reference source for the look. Rig (32 bones) carries over.
**Theme (yolowen 2026-12-23):** Kit is "the embodiment of the colors of the sky"; the firework motif in the ability effects drives this. Use it for new effects, animations and sounds.

**Game model LOCKED (yolowen 2026-12-23, "Feels right"):** the polished Kit, 14,348 triangles: ribbed wings with a ragged edge, feathery antennae, white mane, layered shoulder feathers, ringed abdomen, thick tail. No long paired feathers on the back: they read as bunny ears.

**Game-model face shape LOCKED (yolowen 2026-11-02):** "I really like this face shape" — refs/yolowen_liked_face_shape_
2026-11-02.png (rounded head, soft tufted rim, clear disc plane, deep sockets, raptor beak). Don't restructure it.
**Legs + paws (yolowen 2026-11-02).** Hind legs and paws need to read better: paws should read clearly PAW-like (toes/
digits with pads, knuckles, claws emerging from the toes, carpal pad), hind legs lean with a readable hock, no lumps.
**Painted feathers (yolowen 2026-11-02).** On the game model the Artist paints feather patterns into the albedo so patches
of the body read as feathery (hand-painted League style) — strongest on the forefront/mane/ruff/spine, quieter elsewhere.
**Animation style (yolowen 2026-12-22, standing rule for every new clip, any champion): dramatic and impactful.** Whole-body wind-up, one explosive action, a hard
stop or follow-through, big silhouette changes from the game camera. Pass 6 (attacks, takeoff, dive) is the reference level. Timings and hit frames still come first.
**Movement (yolowen 2026-12-22):** serious weight, not rubber. Hardly any squash and stretch when moving (it read "goofy and unserious"); drama comes from the pose. Wings stay folded while running, the profile stays narrow. Transitions are welcome and must be smooth.
**No screen shake (yolowen 2026-12-23):** "It's a little jarring". Removed everywhere, never add it to new effects.

**Target platform (yolowen 2026-12-21): the browser, three.js, see docs/WEB.md.** Unreal is retired. The plan before that, an Unreal Engine 5 arena (yolowen 2026-10-31), is history: `docs/LOG.md` and `archive/`.
**Rig contract.** 32 bones in the game file (`export/web_glb_check.json`). Bone names stay: hips, spine, chest, neck (+neck_1/2), head, crest_L/R, wing_L/R, tail_0..4,
leg_FL/FR/HL/HR (+_knee/_paw). `_L` = creature's anatomical right (faces -Y in Blender). Details: `roles/animator.md`.
Clips the game plays are named in `web/src/champions/kit/index.js`; the full list with lengths is in `export/web_glb_check.json`. A new clip name goes into `CLIPS` in both `scripts/anim_lib.py` and `scripts/export_web_glb.py`.
Sound beats: Mantle lands at 0.225 s, Nosedive climbs 0.32 s and then dives, R braces 0.3 s.
**In-game scale + camera LOCKED (yolowen 2026-11-08).** Size 0.6 (`model.scale` 60): Borea is about 1.53 m standing with a 3.9 m wingspan, judged against a 1.1 m minion, a 1.8 m champion and an 8 m tower.
Camera: 56 degrees down, 2,250 away, 66 degrees wide on 16:9, screen-up fixed, no lag.
**Abilities = docs/KIT.md, the only source for the rules.** Q Mantle / Nosedive, W Updraft, E Feather Fan (no heal), R Aerial Ace; the reasons for the 2026-12-22 rework are in `docs/DESIGN_Q_E.md`.
HUD refinement is parked (the rough bar is accepted as functional).
**Squash and stretch** only in attacks and spells, so they read with character from the game camera; never in movement (see "Movement").
