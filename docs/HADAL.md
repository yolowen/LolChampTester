# HADAL - the Abyssal Guardian (second champion: who he is, his look, where things are)
Concept agreed with yolowen 2026-12-23. Picture: `refs/champion2/yolowen_reference.webp` (yolowen: "Mine or made for me", may be followed closely). Sketches: `review/champion2/sheet.jpg`.
State 2026-12-30: his THIRD KIT, two halves, is playable and approved (Champion menu: "Hadal (in progress)"); every spell, number and rule is in `HADAL_KIT5.md`. Final effects for every spell and attack are in the game; first sounds too (basic attacks, Q, the little jelly). Basic attacks and defeat were made again on 2026-12-30 (`HADAL_MOVES.md`, top). Newest state: `NOW.md`. The kit before it (zones): Git commit 198bf6a; texts `HADAL_DEPTH.md`, `HADAL_KIT3.md`, `HADAL_KIT4.md`.
Units as in KIT.md (100 u = 1 m). Ranks: Q/W/E 1-5, R 1-3.

## Who he is
yolowen: "embody the deep, dark sea where light cannot penetrate"; an Abyssal Guardian who "delves into the deep to gather resources for his undersea people".
His people live where no light has ever reached. The only light and warmth down there is what glows inside living hearts, so he gathers it and carries it home under his cloak. (The heart as the resource is the PM's reading of the picture; yolowen likes "the idea of stacking lights from enemies".)

## Look, from the game camera
- Upper body of a man, dark maroon skin, short swept-back silver hair, white glowing eyes, crown of black spines with glowing red skin between them, black shoulder fins, black clawed hands.
- Cloak: near black outside, glowing crimson inside. OPEN while he stands and fights (wide, two raised tips); FOLDED round him while he moves (narrow, nearly black). The glow inside grows with the lights he carries.
- Lower body: eight sleek violet tentacles over two frilled dark magenta skirts with violet edges.
- Weapon: the Cup Lance, a lance of pale deep sea coral with glowing red cups (yolowen's pick 2026-12-24). It replaced a trident of pressed black rock. `web/public/champions/hadal/lance.glb`, 3,600 triangles, made by `scripts/hadal_lance_game.py`; it hangs on the bone `trident` and `hadalmodel.js` leaves the old trident out. Bake it into his body file with a later export.
- Colours: black, crimson, violet; white only for hair and eyes. Keep the red toward crimson and violet: plain red is the enemy team's colour.
- yolowen's standing rules apply: dramatic but calm (one focus per moment), no screen shake, movement serious and narrow.

## How a fight feels
The jelly is his light and his partner. He casts, it answers from where it floats, in light instead of darkness. Place it with the second Q, catch the enemy between the two of them. Counterplay: put its light out.

## Base stats
HP 640 (+108/lvl). AD 64 (+3.5/lvl). Armor 35 (+4.6), MR 32 (+2.05). Attack speed 0.64 (+2.2 %/lvl). Move speed 335. Attack range 200 (lance), radius 65. No mana or energy: cooldowns only.
For comparison: Borea 620 HP, 345 speed, range 150 on the ground; Stone Guardian 760 HP, 335 speed, range 185.

## Rules beside the kit
- Recall, The Strand (yolowen's idea): his jelly has nothing to do with it. It stays where it is, can be hit, can go dark and come back, and is beside him once he is home; breaking off changes nothing about it. Ghostly red tentacles of its kind come down from above instead (`web/src/view/strands.js`); never a bell above him, or it reads as a second jelly.
- Spells pass through the jelly, minions and towers leave it alone, nobody bumps into it. R stops a swimming jelly and brings him to where it is at that moment. A stun before the 0.35 s are over cancels R. Recall and defeat bring the jelly along.

## Where things are
- `web/src/champions/hadal/`: `data.js` (numbers), `index.js` (spells, both halves), `jelly.js` (the jelly's rules). Body: `web/src/view/hadalmodel.js`, jelly and its four moves `heartjelly.js` (`answer`), effects, thread and waiting letters `hadalfx.js` (`companion`), W's effects `hadalw.js`. Tests: `web/test/hadal.test.js`.
- New for any champion: `basicOnly` (a thing only basic attacks can touch), `pet` (the computer strikes a companion left within reach); a key with two halves (`pair` in `index.js`: `recast`, `form`, and `left`, the bar on the key).
- Clips: Q `stab` (redone for the lance on 2026-12-29), W `sand`, E `riptide`, R `dive` and `rise`.
- The computer can play him in tests (`plan`), but he cannot be picked as the opponent yet.
- Look again: `node scripts/game_shots.mjs --run scripts/hadal_twopart_scene.js --out review/hadal_twopart/pairs.jpg`; the ink and a whole combo: `scripts/hadal_ink_scene.js`.

## What yolowen said early on that still guides
- What the jelly must never become (2026-12-24, when it was still a diving bell): "How do you give it plenty of counterplay for the enemy? You know, if this champion is picked in lane, and it can just drop the bell under tower where the enemy champion can't reach it, you know, are there drawbacks to that?" And: "a fair way to make it a part of gameplay without being too cumbersome to maneuver or having too many spell commands to think about".
- On darkness (2026-12-24): "It's a little too dark in the abyss", "The fog of war is a core gameplay element of MOBAs, and with the perpetual darkness it looks like you are nearsighted."
- On small things like the stop that senses his speed (2026-12-25): "these are the things that round out the champion's feel, and make it feel less vibe-coded."
- On playing it on a phone (2026-12-24): "No need for mobile compatibility. Just curious". Pictures for yolowen should still read on a phone (`scripts/phone_pictures.py`).

## Small open points (found while building, nobody is on them)
- Implosion still snaps shut when the jelly's light goes out during its 0.2 s swell; Bright Sand and Undertow are cancelled in that case. Rule gap: ask yolowen or leave.
- `Controls` in `web/index.html` explains E as Borea's ("hold and drag to draw its line"); Hadal's E is not drawn, and his second presses are not mentioned.
- He cannot be picked as the opponent yet. The lance is a file of its own; bake it into his body file with a later export.
- Remodel the jellyfish: yolowen is okay with it "at some point" (`HADAL_KIT5.md`). The idea: shape it round the rose window that its heart throws. Storyboard first.
- No word from yolowen yet in play: Q's second press, R (is it too strong at 500?).
- Offered to yolowen and passed over, do not ask again: W's second press as an over-the-shoulder yank, full-body moves for the commands of Q and R, the name "Rose Window" for Bright Sand, a separate critic agent.

## Hard parts, said early
The cloak and the tentacles are the hardest things to model and animate in this project so far (long soft chains). Settle the silhouette and the open and folded cloak in the rough version before any final model.

## Open
The kit is approved; animation is under way. Still worth watching when yolowen plays: can he finish someone who runs, does W belong now, is he too strong early (computer duels at level 6: 20 of 20 won).
