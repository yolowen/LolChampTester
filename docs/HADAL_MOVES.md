# HADAL_MOVES - how Hadal moves and fights
yolowen approved the round 3 model for animation on 2026-12-23 ("Yes, animate him"). First still pictures of his main moves for yolowen to pick a direction, then one direction gets animated. Nothing is animated before yolowen has picked.

## Basic attacks, second version (in the game since 2026-12-30, yolowen: "Yes, punchy") and the defeat (in the game since 2026-12-30, yolowen: "Feels right")
yolowen, 2026-12-30: "maybe it'd be worth it for us to reanimate the basic attacks - I still feel they aren't quite punchy enough. Additionally, we should consider reanimating the death animation as well - the one we have reads more like a placeholder than anything else."
Storyboard with three directions (`review/hadal_punch/phone_board.jpg`). yolowen: "I'd like to mix 1 and 2, but my concern is that such dramatic attacks will look strange at high attack speed." To a full and a compact version of both blows: "Yes, build it". So basic attacks are Undertow now, not Hunter as picked on 2026-12-24. yolowen, 2026-12-30, asked "Do the new attacks feel punchy enough, slow and fast?" with the film sent and the game open: "Yes, punchy" (not said whether played or only seen in the film; the ways out and the stun were not mentioned).
- **First blow, the harpoon** (`attack1`): pressed small in the coil on his right, shot out as one line from the tentacles to the point, the bell bursts open behind it, the lance runs on to his left. **Second blow, the undertow** (`attack2`): from there a backhand sweep from his left to his right, and he turns once right round into the coil on his right. One ends where the other begins: `stance2` (lance on his left), `stance` (on his right).
- **High attack speed** (`PACED` in `hadalmodel.js`): only the winding up gets shorter; strike and follow-through always play at the same speed (1.5625). From 1.02 blows a second on (the rules' wind-up is at its shortest, 0.20 s) the compact clips `attack1q`, `attack2q` play: less wind-up and travel, smaller bell, no turn right round. It is a switch between two versions, not a gradual blend. Measured: level 1 0.64 blows a second, level 11 with 2 Haste 0.94, the most there is 1.42.
- **Which blow** depends on the coil he stands in (`coil`, `blow()`), not on a counter: a blow broken off before the hit is struck again, and after a pause he starts with the thrust.
- **Ways out**: right after the hit `attack1_go`, `attack2_go`, `attack2q_go` (`offBlow()`); before the hit or late in the follow-through a blend, looked at and smooth. A stun now shows at once, also after the hit (before, the attack ran to its end first; `figure()` in his `index.js`, only the picture).
- **Sand** (`hadalb.js`): the sweep's sheet runs from his left to his right, the thrust's is one line from his hand; `SWEEP` and `THRUST` are seconds from the hit, the same at every attack speed. Measured with `TIPS` in `scripts/hadal_chain_scene.js`.
- Timing, damage and range in the rules are unchanged. The point reaches about 280 units (before 329), so the lance head still vanishes in a target as big as the Guardian at the hit; the sand shows the line.
- Make again: `bash scripts/hadal_punch_bake.sh` (about 2 minutes; writes `review/hadal_punch/jelly16.blend` and `hadal16.glb`, the file in the game). See it: `bash scripts/hadal_chain.sh out.jpg "SPEED = 1.42; BLOWS = 3" [site]`, film `scripts/hadal_chain_film.js` > `review/hadal_punch/attacks.mp4`.
- Gotchas: tentacles left alone in a compressed wind-up swing right round in two pictures: hold them in the hang of the coil they come from and lead them into that of the next (`HANG_`, `HANG2`). Open bell with tentacles spread to all sides reads as a spider at once: one tail.

**Defeat (`die`), "The last light", in the game since 2026-12-30, yolowen: "Feels right".** yolowen, 2026-12-30, asked "How does Hadal's new defeat feel in play?" with the game open: "Feels right" (which situations yolowen fell in was not said). yolowen on the size: "Big, about 5 s"; on the storyboard (`review/hadal_fall/phone_board.jpg`): "1 The last light". Film `review/hadal_fall/defeat.mp4`. No sound yet.
- **What happens** (seconds from the fall): 0.08 he curls up, 0.17 to 0.26 one last pulse throws him up and open (one crimson ring), he sinks on his back over his open cloak, 1.12 the lance lands beside him, 1.42 he lies. 1.75 the jelly is above his chest, 2.12 his hand reaches its threads; its light beats at 2.10, 2.62, 3.07, each weaker, and is out at 3.3. The jelly crumbles 3.6 to 4.2; he turns to black sand from the hem and tips inwards, face and chest last; gone at 5.0. The time until he returns is unchanged (6 s and more), so are all rules.
- **Where it is**: clip `#@ die` in `scripts/hadal_jelly.py` (new options `flung`: the lance leaves the hand, `laid`: the cloak drawn exactly to given ways, `broad`: cloak size over time); moments, jelly, lamp and sand heap in `web/src/view/hadalfall.js` (`FALL`); sand on his body `sandy` in `hadalskin.js`, on the jelly `uDull` and `uGone` in `heartjelly.js`; how long he stays to be seen `lasts` in `hadalmodel.js`, read by `stage.js`; length `T: 5` in `figure()` of his `index.js`.
- **The jelly**: swims to him from wherever it was, round the far side so that it never hides him; if its light was out it comes out of his cloak.
- **Falling out of a move**: looked at from 21 moves and moments (attacks with the full turn, compact attacks, all spells, thread pull, stun, recall at 1, 4 and 7.4 s, swimming, turning, jelly dark, far, just sent): `scripts/hadal_fall_out_scene.js` (`ROWS` picks some). Fixed there: the dash's roll was cut off (now it runs out), and in a thread pull the command gesture jumped in for a picture (now muted, `mute`).
- Make again: `bash scripts/hadal_fall_bake.sh try` (only this clip) or `all` (writes `review/hadal_fall/jelly17.blend`, the newest source, and `hadal17.glb`, the file in the game). See it: `scripts/hadal_fall_scene.js`, film `scripts/hadal_fall_film.js`, both through `scripts/game_shots.mjs --run`.
- What was wrong with the old one (`review/hadal_fall/phone_now.jpg`): down after 1 s, the skirt turned over him reads as a flower and hides the man, the jelly vanishes in the first picture, then 2 s of nothing. Directions not picked: 2 The last watch, 3 The deep takes him back.
- Way of working that held up for the attacks: storyboard as still poses in the real game (`hadal_punch_poses.py`, `hadal_punch_board.js`) > yolowen picks > build > try it in a private copy of `web/` on another port, so that yolowen's game is not reloaded > film > into the game, all checks, commit.

## HE IS A JELLYFISH SWIMMING THROUGH THE AIR (yolowen, 2026-12-24, after playing). This beats everything below it that says otherwise
yolowen: "His skirt/tentacles are supposed to be like that of a jellyfish. He should be swimming through the air. I like the idea of the aggressive lean into the walk, but he's looking more like a spider-guy right now and less of a jellyfish. Other than that, the model looks pretty good. I do think the animation could use a little bit more drama, much like we did with Borea. We should be incorporating many of the same elements. Dramatic, readable from the in game camera, incorporating elements of exaggerated movement and squash/stretch."
The spider came from the PM's brief ("octopus", "tentacles pull him along the ground"), not from the animator. The first set is kept as `review/hadal_moves/anim_spider.glb`; the jellyfish set is in the game since 2026-12-24 (yolowen on the first four: "New jellyfish motif is fantastic, well done!").

**Next round** (not started). yolowen, 2026-12-24, after playing the full jellyfish set: "Looks really good. I really like his new model and animation - you did a great job bringing jellyfish warrior to life. We could definitely do some more work on his basic spells, idle animation, recall animation, and maybe reworking his trident to be more of a club or spear of deep sea coral. W Burst animation could be a little bit more dramatic, and I think it would be cool for the E if he used his weapon to kick up ink from the ground, almost like a sand spray. We can tackle this tomorrow, since it's late and I want to go to sleep."
Order and open questions: top of `docs/LOG.md`.

**The body**
- He never touches the ground. Hem and tentacle tips float: lowest tip about 0.25 to 0.5 m up (20 to 40 units in the game), so the shadow lies apart from him and says "in the air". Only looks: the rules keep him on the ground.
- The skirt is the BELL. The tentacles are passive: they hang, trail and stream from it. They never reach ahead, step, grip, brace or bend like a knee. No tentacle in front of his chest while he swims.
- One pulse: FILL (slow: the hem swells wide and lifts, tentacles spread and slow down) > SQUEEZE (fast, about 0.2 s: the bell snaps narrow and long, throws the water behind it, the whole body shoots forward and stretches) > COAST (long: narrow, tentacles in one stream behind him). A wave runs waist > hem > tentacle roots > tips, each later than the one before; the hem curls under at the end of the squeeze, the tips whip last.
- **Every move is powered by a pulse.** Wind-up = the bell fills. Strike = the bell squeezes and shoots him. Stop = the bell bursts open like a parachute, and tentacles and cloak fly past him.

**Taken over from Borea (what yolowen approved there: `docs/LOG.md`, animation passes 6 to 12 and 15)**
- Whole-body wind-up, ONE explosive action, a hard stop, a short hold, then follow-through. The body wrings about 45 degrees each way. Hold the strongest pose long enough to be seen (3 to 6 pictures of 30 a second).
- The silhouette changes hugely between wind-up and hit, seen from yolowen's camera (behind and 56 degrees above). Cloth that stands edge-on to it vanishes: turn its face up.
- An impact arrives at full speed and stops dead; it never eases in.
- Squash and stretch. Big in the BELL at all times (width about 0.55 to 1.4 of normal, length the other way round): that is how a jellyfish moves. In attacks and spells also in the body: the striking arm and trident reach 1.45 to 1.75 times as far at the hit, the torso stretches on the way and squashes at the stop. While he only swims or hovers, chest, arms and head keep their size to within a few percent: on Borea, stretching the body in movement read "goofy and unserious".
- An arm may stretch only for the instant of a blow, a throw or a spin. **A pose he HOLDS must lie within his real reach** (0.585 m from shoulder to wrist): `Body.reach()` enlarges the whole arm when the target is too far, and on the new pale arms that shows at once (yolowen, 2026-12-29: "why does his arm grow during his idle animation?"). Cap held poses with `arm`/`armL` at about 1.1, and check with `scripts/hadal_standing_scene.js`, which logs the arm sizes. If the lance point in `STAFF` moves, move the sand puff in `cues` (`hadalfx.js`) too.
- Attacks chain: one ends in the coil of the next; between hits he stays in a fighting stance instead of dropping to idle.
- Movement narrow, cloak folded; turns smooth, with tentacles swinging wide behind (the game bends them).

**What of the pick stays:** Undertow for stab, rip, ink, darkness, and since 2026-12-30 the basic attacks, Hunter's aggressive lean for the rest. "Low on the ground, tentacles feeling the ground" is gone.

| clip | what it is now |
|---|---|
| `idle` | hovering upright-ish, watchful, trident low and back. One slow deep pulse about every 2.2 s, he sinks a little while the bell fills and rises with the squeeze; tentacles hang and drift |
| `glide` | the swim: leaning hard forward (50 to 60 degrees), bell and tentacles streaming behind, one strong pulse about every second: surge, stretch, coast. Aggressive, straight at you |
| `stab` | Q, Lance Thrust, second version (2026-12-29), 1.0 s: he winds round to his right and draws the shaft far back through his fist while the bell fills (.12), squeezes and shoots along the line, one line from the tentacles to the point (.212, the game makes it .20), held to .285, bell and cloak burst past him; then ONE slope: the lance sinks down his right side and back while he rocks upright |
| `stab_go` | Q to swimming, .52 s from .36: never comes back upright, the full bell snaps shut as his first stroke, the lance is drawn in along his side |
| `rip` | the bell bursts open against the pull and he is thrown back and round by it, hauling the prongs through; tentacles whip past toward the enemy, then follow |
| `attack1/2`, `attack1q/2q` | thrust and backhand sweep, full and compact, see the top of this file. Loops `stance2` and `stance` between them |
| `shroud_*` | cloak and bell close to one smooth drop shape; quick small pulses, faster and faster in `shroud_glide` |
| `flare` | cloak and bell blow open together: the biggest shape he has |
| `ink` | one squeeze lifts him, he turns over and plunges the trident down, bell and tentacles flung up above him |
| `dark` | he rises high on one huge pulse, everything spread, hangs, sinks as the dark falls |
| `stunned` | the pulse fails: limp bell, tentacles tangled, slow drift and tilt |
| `die` | "The last light" (2026-12-30): one last pulse, he sinks on his back, his jelly shines on him until it goes out, both turn to black sand |
| `spawn` | rises from below with one great pulse |
| `plant` / `watch` / `listen` | the idle yolowen picked, The Watch: after 0.8 s standing still he drives the lance into the sea floor and rides the swell round it in a figure of eight, one hand on the lance, held in: less than half as far as in the second version (yolowen: "a little too much - the idea is right"), the bell opening a little at each turn and pressed in where the lance stands (`spared`), and after 9 s sinks low beside the lance with one palm over the ground, listens, snaps up with his free hand out at something, breathes out, leans on the lance again (it never leaves the ground). `staff` in the clip pins the lance to a place in the world (`anchored()`) |
| `curl` | idle while the jelly's light is out: bell and tentacles closed round him and the lance, adrift: the swell rocks and turns him |
| `bell` | REPLACED by `strand` (see "The Strand" below), only in the .blend: the recall, third version, The Vigil (2026-12-24): he plants the lance before him (0.70), looks up once as the jelly comes, bows over his hands while it closes round him, and keeps still, only breath and four slow heartbeats (`BEATS` in `heartjelly.js`). The water under him opens nearly black and grows lighter the nearer he is to home. At the end he lifts his head and lays one hand on his heart (6.0 to 7.2); the jelly draws together to a spark and carries him up. Solemn: no burst, no wide pose (yolowen: "kind of corny") |

## yolowen's rules that decide here
- Dramatic and impactful, judged from the game camera (56 degrees down, 2250 away): whole body, clear wind-up, hard hit.
- Movement serious and narrow: cloak FOLDED while he moves, hardly any squash and stretch, smooth turns. Big cloak only in attacks, spells and idle moments.
- One focus per moment. No screen shake. Deep sea, not demonic.
- The cloak's look stays as it is (yolowen was offered markings on its back and did not ask for them).

## Three directions (PM's proposal, all with the same rules and timings)
- A. THE PATIENT HUNTER: an octopus stalking. Low, leaning forward, still, then everything at once. Trident held back along the body, tentacles gather under him and shoot him forward; strikes are straight lines. Cloak snaps open like a trap.
- B. THE UNDERTOW: a current that turns. Every move is a wide arc: the body coils, spins or sweeps, cloak and mantle follow half a beat later in one spiral. The rip swings round and drags everything along.
- C. THE DEEP KING: upright, slow, unmoved, high on his tentacles, chin down. Tentacles and cloak do the violence for him, the arm needs one gesture; trident planted like a sceptre. Weight and authority.

## Six moments for each direction (hit times from `data.js`)
1 Glide (moving, cloak folded). 2 Stab, Q first part (hit at 0.22 s, line 375 long). 3 Rip, Q second part (instant, he may keep walking). 4 Cloak bursts open, end of W (circle of 275). 5 Ink, E (0.3 s, trident into the ground, forward). 6 Darkness, R (0.4 s, circle of 500).

## Stills, 2026-12-24: WAITING for yolowen's pick
Sheet `review/hadal_moves/story.jpg` (large view, and yolowen's camera at 2x in the corner). Poses `scripts/hadal_story_poses.py`, scene `scripts/hadal_story_scene.js`. Key poses only, not animation.
- PM recommends A for fighting and moving, with C's upright calm while he stands still (no still of that yet). A has the clearest silhouettes from yolowen's camera: stab, burst, darkness.
- B has the best trailing cloth, but twists the shoulders hardest; its rip reads as a swing. C is dignified up close, but from above the trident covers his chest and the cloak goes thin.
- To mend in whichever is picked: C's glide has the cloak open (must be folded); C's burst is the smallest; the trident grazes his ribs in B's rip; one cloak tip in the ground in A's rip; shoulder and cloak overlap when the arms go back.
- Stab: the prongs reach 288 (A), 223 (B), 184 (C) of the 375 range. The body has to lunge, the effect does the rest.

## YOLOWEN'S PICK, 2026-12-24 (locked)
"I really like Undertow for the stab, rip, ink and darkness, but Hunter looks really cool with everything else."
- UNDERTOW: Q stab, Q rip, E ink, R darkness.
- HUNTER: glide, cloak burst (W), and everything not in the stills: standing, basic attacks, W while closed, hurt, stunned, death, recall, spawn, fidgets.
- The Deep King is out, also for standing still.
- The two must feel like one creature: Hunter is the coil (low, still, straight), Undertow is the release (wide arc, cloth following in one spiral). Every Undertow move starts from and returns to the Hunter's low stance.

## Clips: names and times are a contract with the game (seconds; hit = when the rules strike, `web/src/champions/hadal/`)
All in place, the game moves him. Loops end on their first pose. One-shots start from and end in `idle`'s first pose, and must also blend into `glide` at any time.
First batch, reviewed before anything else is made:
| clip | style | length | must happen at |
|---|---|---|---|
| `idle` | Hunter | loop, 4 to 5 | low, waiting, eyes ahead; breath, tentacles feeling the ground, cloak half open and settling |
| `glide` | Hunter | loop, 1.2 to 1.6 | cloak folded, narrow, steady; tentacles pull him along in a travelling wave; speed 335 (4.2 of his own metres a second at game scale 0.8) |
| `stab` | Undertow | 0.6 | hit 0.22, held a moment, cloth wraps after it. Prongs to about 375 with a lunge of the body, back in place by the end |
| `rip` | Undertow | 0.55 | the rules strike at 0.0: he must be tearing from the very first frame, peak at about 0.1. Must read as pulling something out of an enemy toward himself |
Second batch: `attack1` `attack2` (length 1.56, hit 0.50, Hunter), `shroud_in` (0.2), `shroud_glide` and `shroud_idle` (loops), `flare` (0.5, burst at 0.0), `ink` (0.75, trident in the ground at 0.3, Undertow), `dark` (0.85, falls at 0.4, Undertow), `stunned` (loop), `die` (5.0 since 2026-12-30), `recall` (8), `spawn` (0.9), two idle fidgets.

## The spells of the heart-jelly kit, 2026-12-24 (waiting for yolowen)
Made in `scripts/hadal_jelly.py` from the stills yolowen saw (`scripts/hadal_idea_poses.py`); strips with the lance: `scripts/hadal_spell_look.py`; into the game: `bash scripts/hadal_spells.sh`. The clips of the first kit (stab, rip, ink, dark, flare, shroud) stay in the .blend but are no longer in the game's file.

| Clip | Spell | Seconds | What happens |
|---|---|---|---|
| `riptide` | E (Q until 2026-12-25; `stab` is Q again) | 0.70 | goes at once: bell snaps shut, he is the lance, tentacles and cloak wound round him; `hadalmodel.js` `roll()` turns him once round his way. Dash ends at 0.233 (stretched to the real length of the dash): bell bursts open as a brake, lance sweeps wide |
| `sand` | W | 1.15 | lance far behind him (0.135), sinks, point through the ground at about 0.25, ripped up and out, ink leaves at 0.30, high front pose held to 0.47, then the lance runs on over his head and sinks behind him with the falling sand; `sand_go` (0.58 s, from 0.50): into swimming, the bell snaps shut as his first stroke |
| `send` | E | 0.65 | hand to the thread at his heart (0.08), whole body into the throw, jelly leaves at 0.15, lance flung back as counterweight, held to 0.30 |
| `dive` | R, first half | 0.40 | bell fills, he is thrown up, turns over, through the ground head first, gone by 0.32; the blink is at 0.35 |
| `rise` | R, second half | 0.95 | out of the ground beside the jelly, bursts open at 0.15 with the lance to the sky, presses down at 0.32, walking may take over from 0.48 |

New clip settings: `aim` (draws tentacles, cloak and feelers towards given ways for a time, as in the stills) and `armL` (the left arm may stretch).

## Recall "The Strand" (storyboard approved and animated 2026-12-24; waiting for yolowen's verdict in play)
yolowen: "What if he enters the same solemn stance, but instead of the jellyfish itself coming over and enveloping him, ghostly red tentacles (implied to be from the same species of jellyfish) extend down. As he gets ready to return to base, he reaches for a tentacle that zips him up and back to base? That way the in game jellyfish can stay where it is".
Sheet `review/hadal_strand/board.jpg`; draw again with `bash scripts/hadal_strand.sh poses|sheet` (poses `hadal_strand_poses.py`, pictures `hadal_strand_scene.js`).
0.7 s lance in; 2.5 bows, tips appear high up; 4.5 they hang round him, he does not look up; 6 one comes closer, he lifts his head and opens his hand; 6.8 it winds round his arm, he sinks, lance comes free; 7.4 bell shuts, gone upward; 7.9 the rest withdraw; 8.3 home: lets go, open bell catches him.
Clips (`scripts/hadal_jelly.py`; into the game with `bash scripts/hadal_joins.sh`), film `node scripts/game_shots.mjs --run scripts/hadal_strand_film.js`:
| Clip | Seconds | What happens |
|---|---|---|
| `strand` | 8 | takes the lance up .24, over his head .50, whirls it twice round (.40 to 1.14), lifts it 1.38, plunge 1.50 (the call), bows 2.8, lifts his head 5.55, opens his hand 6.05, wound round his arm 6.55, lance free sideways 6.80, bell full 7.00, torn up from 7.08 |
| `strand_in` | 1.90 | from swimming: rises out of the stroke straight into the whirl and the plunge; ends exactly as `strand` stands at 1.90 |
| `pull`, `pull_go` | .80, .55 | broken off early: tears the lance out, to standing / as his first stroke |
| `drop` | .99 | broken off after 6.7: his hand opens, he falls into his own bell (caught at .24) |
| `land` | 1.2 | home: let down in .30, lets go, the bell catches him .46 |
Tentacles: `web/src/view/strands.js`, times in `TIMES`. Which join plays when: `JOINS`, `follow()`, `brokenOff()` in `hadalmodel.js`. Any command cuts a join off.

## Commanding the jelly, 2026-12-29 (in the game, waiting for yolowen)
yolowen, 2026-12-29, after playing: "I love the idea of him pulling on the tether for the W and E, that's really cool. With that said, i think we could make those animations look a little more dramatic. Remember the drama pass we did with Borea? The idea is definitely here - let's just make it a little more exciting from the in game camera."
yolowen, 2026-12-29, about `haul` and `reel`: "New animations look siiiiiiick, well done. I think we sould try to find a way to incorporate them into movement, though. Would that be possible, or would it look to visually busy during gameplay? I think they add a tremendous layer of visual storytelling to the character."
The tether in his movement. yolowen, 2026-12-29: "New animations look siiiiiiick", wants them in his movement too if it does not get too busy; after the storyboard: "All three". In the game, waiting for yolowen's try: the tether at moments, not on every stroke: a tug when he sets off, a swing round it in sharp turns, a full haul when the jelly has fallen 1,200 behind and comes home by itself; in between it only trails from his hand. No big pull in plain swimming, or it reads as a command and W and E lose their weight. yolowen, 2026-12-29: "Let me see a storyboard first". Storyboard `review/hadal_lead/board.jpg` (poses and sheet: `scripts/hadal_lead.sh`). Looks only: where he is and how fast he turns stay as they are.
- Clips `tug` and `swing` (`scripts/hadal_lead_bake.sh`); the haul for the jelly left behind is W's `haul`. All in `hadalmodel.js`: `STOOD` (tug only after 0.8 s of standing), `SWINGS` (only when sent back more than 126 degrees after 1.2 s of swimming without a sharp turn, not within 3 s of a blow, a command or being hurt, not again for 6 s, jelly at least 110 away), `PULLS.fetch`, `reach()` (the arm dragged back as the thread runs out, the hand held out as the jelly comes home), `leads` (where the trailing thread starts).
- The swing turns by way of the jelly, both in and out, like somebody who swings round a pole: any other way the thread runs across his body.
- Film `scripts/hadal_tetherswim_scene.js`, jumps and how often it shows `scripts/hadal_tetherswim_check.js`: 40 s of hectic clicking give 2 swings, 40 s of fighting none.
- yolowen, 2026-12-29, after playing the first version (9 swings in 40 s of clicking, a bright thread all the time): "Definitely looks a little bit busy...". So the big moments belong to the time between fights, and the thread is thin and faint until something happens to it (`uCalm` in `hadalfx.js`). No bell pulse on every sharp turn, no ring round him when he hauls. Before and after: `review/hadal_lead/calmer.jpg`.
- yolowen, 2026-12-29, on the calmer version: "the pull animation is definitely still a little busy and hard to understand what's going on. I think that may be in part due to Hadal's model being relatively small. I think instead of having him turn all the way around to pull the jelly toward him, what if he just yanks it from over the shoulder, similar to carrying a weight on a tether? That way he doesn't need to turn completely around, but can maintain his orientation while still giving the feeling of pulling a weight."
- So the jelly left behind gets a clip of its own, `heave` (`scripts/hadal_heave.sh`): he keeps his direction, the thread lies over his left shoulder, the weight holds him back, one yank forward, on he swims. Before and after `review/hadal_heave/yank.jpg`. yolowen after trying it, 2026-12-29: "New yank looks really good, well done." Whether the commanded W (`haul`, he turns to the jelly) gets the same is open: ask yolowen.
yolowen, 2026-12-29, after the new body: "Okay, I've got a couple ideas for the W and E jelly recasts. W should be more like he's whipping the tether. E should be more like he's pulling a ripcord, like starting a lawnmower or something. Or honestly, sort of like pulling the ripcord on a beyblade. Keep the same fidelity of visual storytelling that we have, but slightly tweak them to make more sense with the context of what the jelly is doing." `haul` is a whip crack, `reel` a ripcord. yolowen, 2026-12-29, after trying it: "Nice, this looks really cool. Well done." Before and after `review/hadal_whip/before_after.jpg`.
So W and E are now whole-body clips (`haul`, `reel`, on to swimming `haul_go`, `reel_go`; first bake `scripts/hadal_tether.sh`, now `scripts/hadal_whip_bake.sh`): he turns fully toward the jelly (`PULLS`, `tug()`, `facing()` in `hadalmodel.js`) while he swims on where he was told, and never stops. The thread goes taut and carries the pull (`hauled()` in `hadalfx.js`). Only the jelly deals the damage, so nothing round him may look like a hit area: no wide ring, the trail of the lance is dark and thin. The pull takes over as soon as his own spell or attack has landed (`tug()`, `told`, `LATE`), standing or swimming; until 2026-12-29 it was dropped while he swam. Only a command given still earlier stays the gesture.
Q and R, and that case, are live in `web/src/view/hadalcall.js`, not clips, so it works over any clip, never stops him, and points to where the jelly really is. Keys per command in `MOVES`; chest and head are turned in `hadalturn.js` (the lance stays in his hand), the thread starts in his left hand meanwhile (`hadalfx.js`). A command while he watches takes the lance out of the ground.
| Command | He | The jelly (`answer()` in `heartjelly.js`), same moment |
|---|---|---|
| Q lance | open hand stabs toward the target, .12 | squeeze, long thin line; where it arrives the bell bursts open, arms and threads fly on past it |
| W burst | catches the thread .08, winds up behind his left shoulder .20, arm forward and stopped dead .29; a loop runs down the thread (`WHIP`, .27 to .40), which leans to one side so that it is open to the camera and stays flat when the jelly is right beside him (`room`) | sinks, small and brighter, leaps up wide open at .40 |
| E spin | takes hold .08 and braces while the thread winds round the jelly (`COIL`), tears it off past his flank .155 to .25, holds to .42; he does not turn round | wound back a little .02 to .14, set spinning by the one pull .16, arms fly out, draws them in .30 to .50, wobbles as it runs down |
| R clench | reaches out, tears the fist to his heart, .17 to .25 | opens wide, shuts to a fist at .20, springs back |
Film `scripts/hadal_call_scene.js`; does the arm flip: `scripts/hadal_call_check.js` (hand at most about .45 m a picture in a stroke, .25 while letting go). Do the pulls jump when broken off: `scripts/hadal_pull_check.js`, thirty cases, among them both presses close together while he swims. Larger, with the jelly wherever you like: `scripts/hadal_whip_scene.js`. The thread is drawn after his body has moved (`body.tether`), or it trails one picture behind his hand in a fast swing.

## Joins to make (yolowen's transition rule, measured with `scripts/hadal_joins_scene.js`, films `review/hadal_joins/`)
Speed = mean of all bones inside his own frame, metres a second.
| Join | Before | Now, or plan |
|---|---|---|
| swimming to standing | fade: 3.3 for 0.1 s, then nothing after 0.25 s | DONE, second version (2026-12-25): `brake`, 1.05 s, soft and upright, never leaning back; how far skirt, tentacles and cloak fly on comes live from his real speed (`carry()` in `hadalturn.js`). Told to go on while the bell is open: it snaps shut as his first stroke |
| E (Riptide, then Q) to standing | hung 0.15 s, then a second swing at 7.2, dead at 0.7 s | DONE `riptide` is 1.05 s: one arc over his head and down, 2 to 3 all the way out, no second swing |
| E to swimming | 12.3 in a tenth of a second | DONE `riptide_go`, 0.55 s from 0.37: the lance comes down in one sweep, 7.7 falling to 1.3 over 0.3 s (a catch of 0.05 s is left where the bell brakes him); the open bell snaps shut as his first stroke |
| W to standing / swimming | second swing 4.8 / 9.6 | DONE `sand` falls from 3.1 to rest with no second swing / `sand_go`, one stroke of 7 |
| Q (Lance Thrust) to standing / swimming | 3.1, then a second swing at 9.8 / a plain fade | DONE `stab` falls from 5 to 1.8 with no second swing / `stab_go` |
| watching to swimming | lance leaves the ground in a fade, 6.4 | pulls it free as the first stroke; he moves at once |
| stunned to free | 6.4 in a tenth of a second | catches himself with one pulse |
| recall: in, broken off early, broken off late, home | in and home were a cut, broken off a fade | DONE, see "The Strand" |
Not measured yet: ways out of R (the scene did not get R to cast) and of the basic attacks (they end in `stance`).
