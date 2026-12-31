# LOG — one entry per pass, newest first. 3–5 lines each. Renders of the latest pass are in renders/current/.

## 2026-12-31 - The game loads in 8 seconds instead of 30 in Firefox (not yet tried by yolowen)
yolowen: "the page is taking forever to load on Firefox. In fact, it's telling me it's actively slowing down my firefox." Cause: the shader that paints the ground was prepared five times, once per ground picture, about 5 s each, with the page frozen. Old fault, not from today: the version before today's changes is just as slow.
Now one shader for all five, and its loops stay loops (`OCT` is a uniform), which the driver prepares three times sooner. `paintGround` in `web/src/view/garden.js`.
Measured on yolowen's PC, fresh profile, 2550 x 1297: Firefox ready after 30.1 s before, 7.9 s now; longest freeze 24.7 s before, 2.1 s now. Edge 13.2 and 6.9 s. Ground compared pixel by pixel: about 900 of 87 million values differ, by at most 6 of 255. 152 rules tests.

## 2026-12-31 - The Guardian falls as stone, and "Start over" gives the memory back (not yet seen by yolowen)
The Guardian's body already broke into its stones; Borea's feathers and light lay over it. Now: splinters, one heavy cloud when the stones land, a last breath of dust when they are gone (`falls: 'stone'`, `guardfx.js`). A champion without a defeat gets a plain one. Borea's and Hadal's defeats: pictures at 1.0 and 2.6 s identical to before, pixel for pixel.
"Start over" in a match left 19 shapes behind each time, plus 3 pictures (Borea) or 6 (Hadal). Feathers of Borea's E that lay on the ground also stayed for good and kept the glow running. Six restarts in the middle of a fight, Borea: shapes 171 to 325 before, 168 level now; pictures 22 to 40 before, 22 level now. Hadal now: 161 and 30, level.
New `web/src/view/release.js`, `web/test/view.test.js` (4 tests), `scripts/restart_memory_scene.js`.

## 2026-12-31 - Hadal can be the opponent, and the Controls panel fits the champion (made on GitHub, not yet tried by yolowen)
Panel: "Opponent" picks the Stone Guardian (default) or Hadal; the old "Opponent" (Gentle, Fair, Fierce) is now "Difficulty". `OPPONENTS` and `abilityHelp` in `web/src/champions/index.js`, notes in `docs/WEB.md`.
As the opponent Hadal is heard from where he stands (`outlet`), the light under his jelly no longer shows while he hides, and what he heals is not counted as the player's. Numbers, animations, effects and sound files unchanged.
Checked: 148 rules tests, build, matches in a browser without console errors. Computer (Fair) as Borea against Hadal, 5 whole matches: Hadal won 3. `rival.js` needed no change.

## 2026-12-31 - Hadal: sounds for the defeat in the game (yolowen: "The lamp goes out"; asked how it sounds in play: "Sounds good")
Eight sounds `Last_*.wav`, the same files as on the page. They start one by one on the game's clock (`FAREWELL`, `soundFall()`, shared `cue()` with the recall in Hadal's `index.js`), so that they stay with the picture and stop if he returns before the end.
Checked: 143 rules tests; `hadal_sound_check.js`, 48 of 48 files, every moment of the defeat within 0.01 s, also out of R and the recall; no errors. With this every move of Hadal's has a sound. On GitHub since the same day (yolowen: "Update GitHub").

## 2026-12-30 - Hadal: sounds for the defeat as three takes on a listening page (yolowen's pick: see above)
`review/sounds_hadal_fall/listen_defeat.html`, with the film of the defeat running along: The lamp goes out (the PM's suggestion), The reef breaks, Back to the deep. One big moment (the last pulse), then quieter and quieter: lance, fall, the light's three beats, sand.
Made in eight parts, so that it can be stopped when he returns. `scripts/sfx_hadal_fall.mjs`, `scripts/sound_page_hadal_fall.py`; `scripts/hadal_pair_film.js` has a new scene `FALL`. Nothing is in the game yet.

## 2026-12-30 - A new version on GitHub (yolowen: "Let's go ahead and get everything here on Github")
https://github.com/yolowen/LolChampTester, the first since 2026-12-22: Borea's name and new model, defeat, recall, the match with the Stone Guardian, and all of Hadal so far (his defeat has no sound yet). Built with `scripts/publish_github.mjs`, which now leaves out every `__pycache__`; tests and build pass in the copy.
Blender: `kit_champion_lowpoly.blend` renewed, `hadal.blend` new (model without animations). His animated file `jelly17.blend` is 106 MB, above GitHub's limit of 100, and stays on this computer. The front page is `docs/README_GITHUB.md`.

## 2026-12-30 - Hadal: sounds for R, the recall and the jelly's way home in the game (yolowen, asked how they sound in play: "They sound really good")
yolowen, asked which sounds they want: "Your suggestions": R Sandstorm, the recall Out of the deep, the way home Taut thread.
18 files in `web/public/champions/hadal/sfx/` (`Depth_`, `Strand_`, `Thread_`), levels exactly those of the page. R: `z.sounds` holds what is playing and fades if he falls; a stun in the dive silences it. Recall: `HOMEWARD` and `soundRecall()` in his `index.js` start the parts on the game's clock; moving, casting, being hurt or falling fades what plays, and the rest never starts. The thread falls silent when the jelly is sent elsewhere or goes dark.
142 tests, three new (one found that a recall started anew left the old one sounding); `hadal_sound_check.js` covers all of it, everything within 0.02 s of its moment. Only the defeat is still silent.

## 2026-12-30 - Hadal: sounds for R, the recall and the jelly's way home as takes on two listening pages (yolowen picked, see above)
R (both presses): Sandstorm, Coral cage, The whole sea. Recall: Black sand, Living reef, Out of the deep. Way home (left too far behind, he hauls it): Taut thread, Trail of sand, Soft pull. PM suggests Sandstorm, Out of the deep, Taut thread. Pages `review/sounds_hadal_r/listen_r.html` and `listen_recall.html`, two because the app's own browser opens no file above 20 MB.
R is one part per beat, six of them, each louder than the last (-18.9 to -13.9 in the game), then the shut at -8.9, the loudest thing he has; so the second press can cut in anywhere. The recall is five parts and the landing.
New `scripts/sfx_hadal_r.mjs` and `sound_page_hadal_r.py`; `hadal_pair_film.js` now takes a scene (W, E, R, RFULL, RECALL, HOME) and saves webp. Measured, not heard: no tone left (worst 12 dB, as noise alone), loudest point of a fight 0.87 of 1.

## 2026-12-30 - Hadal: sounds for W and E in the game (yolowen, asked how they sound in play: "Sounds good, go on")
yolowen on the listening page: "Let's go with the first half of Breaking Ground for the actual sand toss, and then for the jelly recast we can go with the one from Landslide. As far as E goes, let's go with Whirling Sand. By the way, including short animations of the spells being cast is really nice. Let's include that for further SFX building."
Nine files in `web/public/champions/hadal/sfx/`, table `sfx` in his `index.js`, levels exactly those of the page. A stun or his death silences W's wind-up and a dash cut short; the jelly's swell stops when its light goes out (`soon(s, what, voice)`), not when he is stunned. One hit sound for a wave, again for a champion.
139 tests, two new; `hadal_sound_check.js` now covers W and E, everything within 0.02 s of its moment. `hadal_basic_check.js` says "left 7" after a cancelled or stunned swing; the version before the sounds says the same (short flashes of 0.7 s that end by themselves).

## 2026-12-30 - Hadal: sounds for W and E as takes on a listening page (yolowen picked, see above)
Both presses of a key are one take. W: Landslide, Breaking ground, Black cloud. E: Whirling sand, Stone screw, Undertow. PM suggests the first of each. Page with pictures of the game that run along: `review/sounds_hadal_we/listen.html`.
Materials moved to `scripts/sfx_hadal_lib.mjs`; `sfx_hadal.mjs` still makes the first 39 sounds byte for byte. New `scripts/sfx_hadal_we.mjs`, `hadal_pair_film.js` + `.sh`, `sound_page_hadal_we.py`.
Measured, not heard: no tone left (worst 12 dB, noise alone reaches that), W -12.8 and -14.3, E -13.6 and -14.2 at game level (Q -12.7 and -16.3), loudest point of a whole combo 0.57.

## 2026-12-30 - Hadal: the jelly glows as long as a recast is ready (yolowen: "Yes, that's it")
yolowen after playing the night window: "Looks really good - we can extend the light up effect to the full duration of when Hadal has a recast. Right now it only lights up partially." The leaves stayed lit, but the glow round it ended with the first press's effect.
`Glow.keep(k)` (`glow.js`) lets something that is no effect ask for the glow, picture by picture, and fade it; the jelly uses it while its leaves are lit. Tests, basic, sound and effect checks clean; `scripts/hadal_heart_ready.js` now also counts time without the full glow (0 for every key).

## 2026-12-30 - Hadal: the heart-jelly is the night window, in the game (yolowen after playing: "Looks really good")
yolowen, of the three windows: "Let's go with B, and when it has a cast ready, it can light up. Visual clarity for when the Jelly is ready to receive a command is crucial."
Dark wine glass with eight leaves drawn in light; they fill from the heart in 0.15 s when a second press waits, also in R, and go dark when it is used or runs out. The defeat's three beats fill them too. Rules, hit area, health, timing and sounds unchanged.
137 tests, `hadal_basic_check.js` and `hadal_sound_check.js` clean, no new shaders, as fast as before. Film `review/hadal_heart/jelly.mp4`, details at the top of `docs/HADAL_MODEL.md`; new `scripts/hadal_heart_ready.js`, `hadal_heart_film.js`.
Gotcha for films: a MediaRecorder drops its first two seconds while it starts, and 60 pictures a second fell behind the clock; the new film script warms up first and films 30.

## 2026-12-30 - Hadal: the heart-jelly's look, three directions, then three windows (yolowen picked B)
yolowen: "I'd like to remodel the jelly a little bit." Photographed in every state from the game camera: a solid red cap with painted rings, no light from inside, arms never seen, pink where its spells are warm lamp light.
Three modest steps in the real game, in a private copy: 1 the lamp, 2 the veil, 3 the window. PM recommended 1. Picture `review/hadal_heart/phone_board.jpg`. yolowen: "Let's iterate on the Window - that's really cool. Can you come up with a couple versions of that?"
Three windows: A full window, B night window, C glass lampshade; PM recommends A. Seen in all four moves, hurt and the defeat. Picture `review/hadal_heart/phone_window.jpg`, details at the top of `docs/HADAL_MODEL.md`, `scripts/hadal_heart_look.js`. No game file was changed.

## 2026-12-30 - Hadal: new defeat "The last light" in the game (yolowen picked "Big, about 5 s", then "1 The last light"; in play: "Feels right")
One last pulse throws him up, he sinks on his back over his open cloak, his jelly comes and shines on him until its light goes out, both turn to black sand. 5 s instead of 1.6; damage and the time until he returns unchanged. No sound yet: its moments are in `roles/sound.md`.
Looked at falling out of 21 moves and moments, back clean every time; two faults fixed on the way (the dash's roll cut off, the arm jumping in a thread pull). 137 tests, `hadal_basic_check.js` and `hadal_sound_check.js` clean, no hitch on the first fall, glow off works.
Source `review/hadal_fall/jelly17.blend`, film `review/hadal_fall/defeat.mp4`, details at the top of `docs/HADAL_MOVES.md`.

## 2026-12-30 - Hadal: new basic attacks in the game (yolowen: "Yes, build it", then "Yes, punchy")
Thrust that shoots him out as one line, then a backhand sweep with one full turn; each ends in the coil of the other (new `stance2`). A compact version of both plays from 1.02 blows a second on, because yolowen feared that "such dramatic attacks will look strange at high attack speed"; only the wind-up is sped up now, never the strike.
Ways out after the hit, sand trail turned and measured again, a stun shows at once. Rules unchanged. 137 tests, `hadal_basic_check.js` and `hadal_sound_check.js` clean. Source `review/hadal_punch/jelly16.blend`, details at the top of `docs/HADAL_MOVES.md`, film `review/hadal_punch/attacks.mp4`.

## 2026-12-30 - Hadal: storyboard for the basic attacks (yolowen: "I'd like to mix 1 and 2")
yolowen: "I still feel they aren't quite punchy enough." Filmed beside Q and Borea and measured: he is biggest in the wind-up and smallest at the hit, the body hardly travels, nothing bursts after the blow. Numbers at the top of `docs/HADAL_MOVES.md`.
Three directions, two blows each, still poses in the real game: 1 the harpoon, 2 the undertow, 3 the breaker. PM recommends the first blow of 1 with the second of 2. Picture `review/hadal_punch/phone_board.jpg`; `scripts/hadal_punch.sh`, `hadal_punch_scene.js`.
yolowen's concern: "such dramatic attacks will look strange at high attack speed". Measured: 0.64 to 1.42 blows a second, the clip up to 2.5 times as fast. Proposed: a compact version for high speed (`docs/HADAL_MOVES.md`), waits for yolowen. No clip, game file or rule was changed.

## 2026-12-30 - Hadal: the old Hadal chat closed out, notes completed
yolowen, asked by the PM chat whether to retire both old chats so that new ones report to yolowen directly: "Retire both". Before that yolowen had asked here "whether it'd be worth it to build these other tasks in a different chat setting, that way we can help keep context bloat to a minimum", and said "Yes, new chat" for the basic attacks and the defeat.
Every message yolowen typed in that chat was compared with the notes. Added: early words, open points and ideas set aside (`docs/HADAL.md`), what the next sounds need (`roles/sound.md`). Two tools saved from a temporary folder: `scripts/phone_pictures.py`, `scripts/sound_picture.py`. No game code changed; nothing of this chat is half-finished.

## 2026-12-30 - Hadal: first sounds in the game: basic attacks, Q, the little jelly (yolowen after playing: "Sounds are pretty good")
yolowen on the second listening page: "Your suggestions", so Half and half, Implosion, Shell and sand. Files `web/public/champions/hadal/sfx/` (copies of `attack_1_*`, `q_1_*`, `jelly_1_*`), table `sfx` in Hadal's `index.js`, levels exactly those of the page.
What only leads up to something falls silent when it is broken off (walking away, stun, death, a spell pressed into the swing); what has struck rings out. The ray cracks once for a wave of minions and again for a champion. The little jelly settles with a sound only when it is new, not on every beat of R.
Fixed on the way: Q pressed into the wind-up of an attack left the sand trail of the swing hanging. 137 tests, three new; `scripts/hadal_sound_check.js` checks in the game when each sound lands and what is cut.
yolowen in the same message: the basic attacks "aren't quite punchy enough" and the defeat "reads more like a placeholder": reanimate both, see the top of `docs/HADAL_MOVES.md`.

## 2026-12-30 - Hadal: sounds, second round without any musical note (yolowen took the suggestions, see above)
yolowen on round one: "I don't really like many of these. Can we move away from the musical motifs? For basic attacks, a mixture between hollow coral and black sand could be cool. Generally, I'd like to try to keep sounds as abyssal-themed as possible, so please, NO MUSICAL NOTES!!!!!"
`scripts/sfx_hadal.mjs` rewritten from noise only (sand, clack, crunch, grind, crackle, suck, crush, rumble); the only tones are short falling thumps. Basic attacks: three balances of coral and sand (Half and half, Breaking reef, Buried bone). Q: Implosion, Trench collapse, Black current. Little jelly: Shell and sand, Deep heart, Living crackle. PM's suggestion: the first of each.
New `scripts/sound_tones.py` looks for a steady tone: round one up to 64 dB above the noise, round two at most 12, middle 9 (noise alone about 8 to 11). Measured, not heard. Swing -18, hit -17.4 (Borea -18.0 and -17.6); no clipping. Round one is kept in `review/sounds_hadal/round1/`.

## 2026-12-30 - Hadal: first sounds as takes on a listening page (yolowen turned them down: too musical, see above)
yolowen, asked what to start next: "His sounds". First group, what is heard most: basic attacks, Q (both presses, picked as a pair because they rhyme), the little jelly; three takes each. `scripts/sfx_hadal.mjs`, `scripts/sound_page_hadal.py`, page `review/sounds_hadal/listen.html`.
His material: black sand, the pressure of the deep, hollow coral. The jelly: the same sound, higher and clearer, with the warm sung tone of its lamp; no struck chimes, no water. PM's suggestion: Hollow coral, Deep pressure, Small heart.
Measured, not heard: takes of one sound equally loud; at game level swing -18, hit -17.5 (Borea's -18.0 and -17.6), Q -12, ray -14, little jelly -25 to -18; no clipping in the fight or in ten attacks in a row.

## 2026-12-30 - Hadal: passive and basic attacks finished, the little jelly and the lance's follow-through, in the game (yolowen, 2026-12-30, asked whether both feel right in play: "Yes, both")
yolowen, asked which passive to build together with the follow-through: "3, the little jelly". `web/src/view/hadalb.js`: a small jelly waits above the enemy's health bar, black sand after his half, an ember after the jelly's; the other half sends light through it, the sand falls off, it swims to him in 0.8 s. The half disc is gone. Damage and healing happen at the hit, as before; the swim only shows it.
Every basic attack throws a sheet of black sand along the way of the lance (sweep or thrust), sand flies out of the enemy's far side, off a tower back at him. The trail asks the model which clip runs: it alternates by itself, `atk.last` can differ.
Checked: 134 tests; no shader learned on first use, no measurable cost; nothing left after a cancelled attack, stun, death of either, a jelly never woken, the same half twice; top attack speed, walking off, towers, glow off. Fixed on the way: an attack cancelled in its last instant still drew its trail; `cancelWindup` now marks the attack as `broken`. `scripts/hadal_basic_check.js`, `scripts/hadal_basic_scene.js`, pictures `review/hadal_fx/phone_final_p_*.jpg`.

## 2026-12-30 - Hadal: Q's first press redone, dark energy round the lance, in the game (yolowen, 2026-12-30: "Yes, it's finished")
yolowen after trying the effects: "Both casts of W and E look really good, but the Q1 cast feels a little unfinished. Hadal sends his spear out, and there's a little dark fissure where he struck. What if we reworked it so dark energy surrounds his spear as he sends it out, and lingers for a moment after the strike?" (R, Q's second press and the storyboard for passive and basics not mentioned.) The fault: the effect lay on the ground, the lance flew bare beside it.
`web/src/view/hadalq.js`: `charge` (from the press on, licks of it on the lance's own bone, so it follows every movement), `thrust` (three strands wound round the way of the lance, smoke round them; they hang there and unwind for 0.9 s, their bright edge gone after 0.4 s because they hurt nobody), a dark stain on the ground as wide as the hit. Blade and glowing crack are gone. Damage and timing unchanged.
Checked: 134 tests; reach from above -68 to 66 to the sides (rule 65), 488 ahead (rule 475 and a round end); no shader learned on the first cast, about 1 ms a picture, nothing left after a stun, death or the light going out; glow off. Film `scripts/hadal_stab_scene.js`, pictures `review/hadal_fx/phone_final_q1_*.jpg`. Gotcha: a tube turned to run along z is inside out, its outside is the back side.

## 2026-12-29 - Hadal: passive and basic attacks, second storyboard with a follow-through (waiting for yolowen's pick)
yolowen on the first round: "I don't really like any of these options. Let's come up with a couple more? Also, do we have followthrow effects during the auto attack animation? We included some for Boreal - do we have anything in our history to help you build those?" Hadal had none. Built after Borea's `swipe` (`claws.js`): a sheet of black sand with one crimson edge on the real way of the lance; it is there at the hit, runs on past it and tears into sand, gone 0.35 s after the hit; sand flies out of the enemy's far side.
Passive, nothing over the head as an icon and nothing on the ground: 1 the shell (half the enemy's body turns to black sand, the other half to lit glass; both, and it cracks open), 2 the splinters (one black, one of light, stuck in the body; he draws them out on a thread), 3 the little jelly (of black sand; the light wakes it and it swims home to him). PM recommends 1. Pictures `review/hadal_fx/phone_p2_*.jpg`, code `review/hadal_fx/prototype/hadalp.js` (first round: `hadalp_round1.js`).
Measured (`prototype/lance_path.js`): the sweep breaks loose 0.055 s before the hit, is straight ahead at the hit, stops on his left 0.045 s after it: four pictures in all, so the eye needs the trail. Not checked yet: cancelled attacks, other attack speeds, game speed, no glow, the shell on Borea.

## 2026-12-29 - Hadal: storyboard for the passive and the basic attacks (yolowen did not like any)
yolowen: "Yeah, let's go for the passive and basics!" Until now basic attacks had no effect at all. Three directions, all quiet: 1 the ring (half black sand, half light, round the enemy's feet, snaps shut), 2 the eclipse (half a black sun over the head; both halves make an eclipse that flares once), 3 the petals (sand and light petals of the rose window on the ground). In all three a basic attack is one small cut of black sand with a crimson core, along the thrust or across for the sweep, and one drop of light flies home to Hadal as the healing. PM recommends 2: circles on the ground already mean "hit area" for W, E and R. Pictures `review/hadal_fx/phone_p_*.jpg`, code `review/hadal_fx/prototype/hadalp.js`.
Found: the health bar (285 high, drawn over everything) partly hides today's mark of the passive; the eclipse sits 82 above the bar. A trail of the whole sweep of the lance circles half the picture and reads as an area hit, so it is cut to a short stroke. The blow he shows can differ from `atk.last` (`turn` in hadalmodel.js): ask the body which clip plays. Not checked yet: cancelled attacks, speed, no glow, Hadal unseen.

## 2026-12-29 - Hadal: R finished, the storm, and a larger circle, in the game (yolowen has not tried it yet)
yolowen: "I like 2 as well. Would it make sense to make the area a little larger? In the game now it's pretty small and cramped". `web/src/view/hadalr.js`: a wall of black sand on the rim, the middle clear, one crimson line per beat; shut by the jelly the wall burns to light, slams together and goes up as a pillar. New in the same language: a thin line shows the circle while he draws breath, he dives into a hole in the sand and comes up out of another, the shield is a shell of black sand. If he falls before the strike the light goes out and the sand comes down.
Radius 400 -> 500 (`data.js`), damage unchanged: from 200 off the middle one now needs 1.3 s to walk out (before 0.8 s), longer than the 1 s until the jelly may shut it; from the very middle 4 beats hit instead of 3 (48 % of the full damage instead of 29 %).
Fixed on the way: every hit put one more mark of the passive over the same enemy; now one. Checked: 134 tests (one new for the circle); reach from above 499 of 500; no shader learned on the first cast, up to 1.8 ms a picture, nothing left after a stun, death or the light going out (`hadal_fx_check.js`, `hadal_fx_reach.js`, KEY = 'R'); glow off. Film: `scripts/hadal_r_scene.js`.

## 2026-12-29 - Hadal: storyboard for the effects of R (yolowen picked 2, the storm)
yolowen: "Let's go ahead with R" (feedback on Q, W and E follows when yolowen is back at the computer). Three directions: 1 the trench (the ground drops away in dark steps; a ring of light runs in and swallows it), 2 the storm (a wall of black sand stands on the rim and turns, the middle stays clear; the wall burns to shafts of light and slams together), 3 the iris (eight black blades close further with every beat; they turn to stained glass and snap shut). In all three: one crimson line per beat, stronger each time; a pillar of light from the jelly at the end; the shield is a thin shell of black sand instead of a blue bubble. Pictures `review/hadal_fx/phone_r_*.jpg`, code `review/hadal_fx/prototype/hadalr.js`, film `prototype/run_r.js`.
Before one goes in: measure it against the rule (circle 400), new materials into `ready()`, no glow, interruption (he dies, the light goes out before the snap), speed; the dive, the way there and the jelly's light coming back (`gather`, `blink`, `relit`) still have their old look.

## 2026-12-29 - Hadal: E finished, ribbon and lighthouse, in the game (yolowen has not tried it yet)
yolowen: "Yeah, let's go for the mix. That looks really cool and gives a clear outline of the AOE on E2." `web/src/view/hadale.js`: one ribbon of black sand wound round his way, the sand on the ground blows away instead of fading; the jelly shows the circle at once as a sharp outline, two beams go round in it, then the outline closes with the same ease as the pull. The ribbon ends where he really stops (stunned half way); if the light goes out before it strikes, the outline goes with it.
Checked: 133 tests; reach from above: dash 68 to each side (rule 70), outline 279 (rule 280), closing to 120 as the pull does (`scripts/hadal_fx_reach.js`, KEY = 'E' or 'Q'); no shader learned on the first cast, up to 1.5 ms a picture, nothing left after a stun, death or the light going out (`scripts/hadal_fx_check.js`, KEY = 'E'); glow off. Film: `scripts/hadal_e_scene.js`. Q, W and E now have their final effects.

## 2026-12-29 - Hadal: storyboard for the effects of E (yolowen picked the mix: his ribbon from 1, the lighthouse from 2)
yolowen: "Let's go ahead and start up E!" Three directions: 1 the thread (one ribbon of black sand wound round his way; one thread of light reeled in round the jelly), 2 the sweep (he ploughs up black sand; two lighthouse beams go round once, then a ring of light closes), 3 the crescents (three black cuts round his way; five curved rays closing). In all three the outer edge of the light runs inward with the same easing and length as the pull (160 in 0.25 s). Pictures `review/hadal_fx/phone_e_*.jpg`, code `review/hadal_fx/prototype/hadale.js`, film `prototype/run_e.js`.
Before one goes in: measure it against the rule (dash 350 long, 70 to each side; circle 280), new materials into `ready()`, no glow, interruption (a light that goes out in mid-swell cancels the pull, so the effect must stop too), speed.

## 2026-12-29 - Hadal: Q finished, the ray, in the game (yolowen has not tried it yet)
yolowen: "I'd go with 2, the ray. It's the least visually busy of the lot. Like you said, this is the bread and butter spell. The stain glass trail on the jelly throw is a little too much visually." `web/src/view/hadalq.js`: a slim blade of black sand, then the ground glows in a crack under it (one after the other, gone in 0.6 s); the jelly's flight is one cone of lamp light on the ground, no pattern, no ring at the target, no trail of soft balls. The beam follows the jelly itself and dies away the moment the flight ends, for whatever reason.
Changed from the storyboard: the beam looked like a solid pink tube; now it widens evenly, its front is soft, and it is more ivory than pink. Shared tools (`run`, `place`, `net`, `specks`, noise) are exported by `hadalw.js`.
Checked: 133 tests; reach seen from above 497 long and 65 to each side (rule 475 + 65 round the end), beam 86 of 90 (`scripts/hadal_fx_reach.js`); no shader learned on the first cast, about 2 ms a picture, nothing left after a stun, death or the light going out (`scripts/hadal_fx_check.js`, KEY = 'Q' or 'W'); glow off; W unchanged. Film: `scripts/hadal_q_scene.js`.

## 2026-12-29 - Hadal: storyboard for the effects of Q (yolowen picked 2, the ray)
yolowen: "Let's go ahead and do q". Three directions, each one shape in black sand and again in lamp light: 1 the lancet (a spearhead of black sand; a tall church window that lights up pane by pane under the jelly, the heart's four rings where it stays), 2 the ray (a glowing crack; a lighthouse beam), 3 the procession (spouts of sand; a row of small rose windows). Pictures `review/hadal_fx/phone_q_*.jpg`, code `review/hadal_fx/prototype/hadalq.js`, film `prototype/run_q.js`.
Before one goes in: measure it against the rule (his 475 long, 65 to each side; the jelly's 90 to each side), add the new materials to `ready()`, no glow, interruption, speed; the jelly's trail of soft balls (`wake` in `hadalfx.js`) goes.

## 2026-12-29 - Hadal: W finished, black sand and rose window, in the game (yolowen has not tried it yet)
yolowen: "1, the rose window". Both halves for real in `web/src/view/hadalw.js`; the old ink and the storyboard styles are gone. All light of the jelly is warm (`LIGHT`, `WHITE` in `hadalfx.js`): thread, circle, letters, glare, and with them the still plain Q, E and R. The circle got a crimson hem, or warm light drowns on the tan lane.
W1 no longer swings twice: `sand` is 1.15 s, the lance sinks behind him with the falling sand (peak after the throw 4.8 -> 3.1); new `sand_go` into swimming (9.6 in one jump -> one stroke of 7). `GO.since` in `hadalmodel.js`: a way out that may be entered later. Bake `scripts/hadal_sand_bake.sh`.
Checked: 133 tests, no shader learned on the first cast, no cost in frame time, nothing left after a stun or death in the middle (`scripts/hadal_fx_check.js`), glow off. Film: `scripts/hadal_w_scene.js`.

## 2026-12-29 - Hadal: W's ink is the black sand; the jelly's burst drawn anew as sacred light (waiting for yolowen's pick; nothing in the game)
yolowen picked C for Hadal's half and turned the jelly's waves down as "a little too beachy": its effects "should reflect its sacred duty" (full words in `docs/HADAL_KIT5.md`). Three new directions, built and filmed: 1 the rose window, 2 the beacon, 3 the vigil; the sand polished (fine grains). Pictures `review/hadal_fx/phone_lamp*.jpg`, `phone_sand_polished.jpg`; code `review/hadal_fx/prototype/hadallamp.js`.
Found: warm light alone turns pale pink on the sunny lane; it needs deep wine-red under it, inside the circle only. When one goes in, the pale blue of the thread, the glare and the ring have to become the same warm light.
Filming tip: draw only the last pictures before each photo (`dry` in `prototype/run_lamp.js`): 20 s instead of 2 minutes.

## 2026-12-29 - Hadal: storyboard for the effects of W (superseded by the entry above)
yolowen: "Effects first". Three directions for both halves of W, each one shape in ink and again in light: A a wave that rears up, curls and breaks; B a cloud of ink and a great bell of light; C black sand. Real prototypes filmed from the game camera beside today's: `review/hadal_fx/board.jpg`.
Code of the prototypes `review/hadal_fx/prototype/` (`hadalw.js` is new, `hadalfx.js` chooses by `globalThis.STYLE`), film `scripts/hadal_wfx_scene.js`. Before it goes in: measure the rings against the rule (radius 280; A's looks a little too wide), add the new materials to `ready()`, test an interrupted spell and the speed.

## 2026-12-29 - Hadal: the whip and the ripcord now play while he swims (liked by yolowen)
yolowen: "I noticed his new animations don't play during his movement cycle - why is that?" A bug: when he swims, `busy` ends long before the rules are done with his spell, and `tug()` then refused the command. Second press within about a second of the first while clicking on: 16 of 24 tries fell back to the small arm gesture, now none.
A command that comes a blink too early is tried again (`LATE`), and he turns to the jelly on his own clock (`born`), or a late start flung the lance round. Also fixed: the first command ever given in the middle of his dash left his upper body without a valid place for a moment (`aimed` in `hadalcall.js`).
Checked in the game: 133 tests pass, 951 cuts without a flip, no join rougher than the dash itself. Before and after `review/hadal_whip/while_swimming.jpg`. Before: Git commit 1e14eac.
Gotcha: test commands with BOTH key presses and constant clicking (`hadal_pull_check.js`, the cases "just after his W"), never with the command alone.

## 2026-12-29 - Hadal: W2 is a whip crack, E2 a ripcord (in the game; yolowen, 2026-12-29, after trying it: "Nice, this looks really cool. Well done.")
yolowen: "Okay, I've got a couple ideas for the W and E jelly recasts. W should be more like he's whipping the tether. E should be more like he's pulling a ripcord, like starting a lawnmower or something. Or honestly, sort of like pulling the ripcord on a beyblade. Keep the same fidelity of visual storytelling that we have, but slightly tweak them to make more sense with the context of what the jelly is doing."
W: winds the thread up behind his shoulder, cracks it, a loop runs down it and the jelly bursts as it arrives. E: the thread winds itself round the jelly, he tears it off in one pull and the jelly spins like a beyblade; he himself no longer turns round. Hit times and damage unchanged.
`scripts/hadal_whip_bake.sh`, source `review/hadal_whip/jelly14.blend`, film `scripts/hadal_whip_scene.js`, before and after `review/hadal_whip/before_after.jpg`. Before: Git commit dace164.
Checked: 133 tests pass, 951 cuts without a flip, broken off and joined in twenty cases, jelly at 60 to 900 units and on all sides. Harder blows than before: starting Q or being stunned at 0.2 s jolts the lance more (W 3.3 m, was 2.5).

## 2026-12-29 - Hadal: his arm no longer grows in the idle (in the game, waiting for yolowen)
yolowen about the new body: "It looks good, but why does his arm grow during his idle animation?" The planted lance stood farther off than his arm is long, so `reach()` enlarged the whole arm by up to 1.6 as long as he stood there. Older than the new body; thin dark arms had hidden it.
Lance nearer, grip higher, shoulder reaches after it: right arm at most 1.12 in `watch`, 1.07 in `listen`, 1.3 only for the instant of the plunge. The waiting part of the recall likewise (1.3 to 1.48 before, 1.08 now). `scripts/hadal_reach_bake.sh`, source `review/hadal_reach/jelly13.blend`, before and after `review/hadal_reach/before_after.jpg`. Before: Git commit 6ff69eb.
Checked before and after installing: 133 tests pass, joins as smooth as before or smoother, 951 cuts without a flip, bell keeps off the lance.

## 2026-12-29 - Hadal: new body, pale glass skin, chest and stomach muscles (in the game, waiting for yolowen)
yolowen: "Let's go with A and build 1", with chest and stomach muscles for depth. Arms, chest, stomach and face shaped and painted anew, bigger hands, head and lance; no clip was touched (`scripts/hadal_body_swap.py`, `web/src/view/hadalskin.js`). Before and after: `review/hadal_skin/new_body.jpg`. Before: Git commit c051bc3.
Checked before and after installing: 133 tests pass, no new jumps in the haul, swing, pull and command checks, all 34 clips looked at close up, all four spell pairs played, no measurable cost in speed.
Gotcha: hidden skin under a joint needs the colour of the skin above it. Details in `docs/HADAL_MODEL.md`.

## 2026-12-29 - Hadal: trials for a jellyfish skin and a stronger build (not in the game, waiting for yolowen's choice)
yolowen: arms and face need work, textures are "flat and plasticky"; would beefier proportions read better? Two skins and two builds tried in the running game: `review/hadal_skin/skins.jpg`, `builds.jpg`. Recommended: pale glass with build 1. Notes at the top of `docs/HADAL_MODEL.md`.
Gotcha: arms and chest had the same darkness as the bell behind them; a lighter skin made them readable from the game camera, more than size did.

## 2026-12-29 - Hadal: hauls the jelly home over the shoulder (in the game, waiting for yolowen)
yolowen: the pull is "still a little busy and hard to understand", his model is small; "what if he just yanks it from over the shoulder, similar to carrying a weight on a tether?" New clip `heave` (`scripts/hadal_heave.sh`, source `review/hadal_heave/jelly12.blend`): he keeps his direction, the thread lies over his left shoulder (`over`, `shoulder()` in `hadalmodel.js`), one small ripple instead of the whip. The commanded W and E still turn to the jelly.
Checked: 133 tests pass, eight ways of breaking it off without a jump, smoother than the old turn (0.7 m at most in one picture, before 0.9). Before and after `review/hadal_heave/yank.jpg`. Before: Git commit 8561c29.
Gotcha: at his size a turn on the spot shows only a ball of skirt from the game camera; a line (back, arm, thread) reads at once.

## 2026-12-29 - Hadal: the tether in his movement, calmer (in the game, waiting for yolowen)
yolowen after playing: "Definitely looks a little bit busy...". The thread is now thin and faint until he pulls on it, it runs out or a second press waits; the swing only comes after 1.2 s of straight swimming, never within 3 s of fighting, at most every 6 s; the bell pulse on every sharp turn and the ring round him at the haul are gone.
Checked: 133 tests pass, no jumps; 40 s of clicking about: 2 swings (before 9), 40 s of fighting: none. Before and after `review/hadal_lead/calmer.jpg`. Before: Git commit 07f4c6d.
Gotcha: what is always on screen makes a picture busy sooner than a big move that comes seldom.

## 2026-12-29 - Hadal: the tether in his movement (in the game, waiting for yolowen)
yolowen on the storyboard: "All three". He tugs himself off when he sets off, swings round on the tether when sent back the way he came, and hauls the jelly in when it was left behind; in between it trails from his hand. New clips `tug`, `swing` (`scripts/hadal_lead_bake.sh`, source `review/hadal_lead/jelly11.blend`). Looks only.
Three older bugs fixed on the way: W and E turned him to the jelly as seen from the middle of the map, not from where he is; and the sharp turn was never recognised in the game, so its bell pulse had never played; and his left arm could vanish for single frames while commanding (a division by zero in `aim()` of `hadalcall.js`).
Checked: 133 tests pass, 24 cases of breaking off without a jump, 40 s of hectic clicking: 8 or 9 swings, 13 % of the time (`scripts/hadal_tetherswim_check.js`). Film `review/hadal_lead/game.jpg`. Before: Git commit f7e0af7.
Gotcha: in `hadalmodel.js` `group.parent.position` is not his place on the map (always 0, 0): use `place()`. `s.yaw` turns over several frames: `s.want` is where he was told to go. A check that looks for the largest number never sees NaN: the three jump checks now stop at one.

## 2026-12-29 - Hadal: commanding W and E are whole-body pulls on the tether (in the game, waiting for yolowen)
yolowen after playing: loves him pulling on the tether, wants it "a little more dramatic", like Borea's drama pass. New clips `haul`, `reel`, `haul_go`, `reel_go` (`scripts/hadal_tether.sh`, source `review/hadal_tether/jelly10.blend`); he turns to the jelly while he swims on, the thread goes taut and whips. Rules and damage unchanged.
Checked: 133 tests pass; twenty cases of breaking a pull off, jelly on four sides (`scripts/hadal_pull_check.js`): worst lance move in one picture 3.05 m before smoothing, 2.3 now, which is the swing itself. All bones 4.8 and 4.0 m/s, as big as his own Q and E. Films `review/hadal_tether/`, `swimming_before.jpg` is the old one. Before: Git commit f094038.
Gotcha: a turn made in code has to end with the speed it had, or the long lance stops dead; never undo it with a plain exponential.

## 2026-12-29 - Hadal: Lance Thrust, the command gesture and the jelly's four moves are animated (in the game, waiting for yolowen)
yolowen: "Let's start animating"; kit approved. New clips `stab` (1.0 s, hit .212) and `stab_go` (`scripts/hadal_lance.sh`, source `review/hadal_lance/jelly9.blend`). The gesture is live code, not a clip: `web/src/view/hadalcall.js` turns left arm, chest and head toward wherever the jelly is, over any clip, and he holds the thread meanwhile. Jelly: `heartjelly.js` `answer()`, with three new shader values (`uOpen`, `uFlare`, `uTwist`).
Checked: 133 tests pass; way out of Q falls from 5 to 1.8 m/s with no second swing (before: 3.1, then 9.8); the arm in 96 commands from eight sides, standing, swimming and inside his own Q: no flip (`scripts/hadal_call_check.js`). Films `review/hadal_lance/`. Beside Borea (`scripts/beside_borea_spell_scene.js`): clear, but Borea's wings still fill more of the picture. Before: Git commit 784fd7b.
Next: ways out of W (second swing 4.8), the idle and a stun; measure R and the basic attacks; final effects; sounds.
Gotcha: an arm blended toward a direction flips when the two are about opposite; limit how fast it may turn and decide once on which side it goes round.

## 2026-12-29 - Hadal: W1 is ink that stays and slows, more staying power (in the game, waiting for yolowen)
yolowen after almost 40 minutes against the bot: kit "really starting to come together", but no sustain, no sticking power, the enemy "would live on extremely low HP" and run away; W1 should be "a lingering slow", E faster at full rank. All words and what was done: top of `docs/HADAL_KIT5.md`.
Cause found: the Guardian runs as fast as he does, and the passive's heal was counted after armor. Measured, 10 whole matches each: damage per minute 1040 to 1559 (Borea 1432), kills 90:16 to 115:6, length 25.5 to 21 min. A Guardian fleeing with 15 % health: caught 0 of 20 before, now 20 of 20 (level 18: 10). 133 tests pass. Film `review/hadal_kit6/ink.jpg`. Before: Git commit 1b4fcd8.
New: the game keeps a short record of the last eight matches (`lab.records`, `docs/WEB.md`). yolowen's 40-minute match itself was lost to "Start over".
Gotcha: who wins a computer match says little (the computer sieges badly: 11:1 kills and still lost); look at kills, damage and time.

## 2026-12-25 - Hadal: the two-part kit is in the game, rough version (waiting for yolowen)
yolowen: "Build it". All eight presses of `docs/HADAL_KIT5.md` work; zones, their circles and the light at the screen edges are gone. Clip `stab` is back for Lance Thrust (`scripts/hadal_twopart.sh`); the jelly has four moves in code (`heartjelly.js` `answer()`); each effect rhymes with his. The key shows the jelly's name and the time left, the letter floats over the jelly.
Measured on the real code: 18 computer matches of 8 min, damage to the opponent 5516 a match (old kit 2705, Borea 5915 in 6), kills 67 : 13. Standing target, 10 s: 747 / 1194 / 1630 at level 3 / 6 / 11, Borea 1008 / 1703 / 2310. 127 tests pass. Films `review/hadal_twopart/` (`scripts/hadal_twopart_scene.js`). Before: Git commit 198bf6a.
Next, once yolowen likes how it plays: Lance Thrust with the new lance and its ways in and out, a gesture for the commands, the jelly's moves; then ways out of W, E, the idle and a stun; sounds.
Gotcha: a three.js Group with a renderOrder is drawn after every loose mesh, whatever their own order: the ultimate's darkness hid its own pressure rings. The dark now lies at -1.

## 2026-12-25 - Hadal: two-part kit on paper, tested outside the game (waiting for yolowen)
yolowen: recall and stop "look way better, well done". Kit: hard to keep up in damage, cooldowns, distance from the jelly "cumbersome and unintuitive"; every skill a two-part cast, the second commands the jelly, Q2 moves it. Proposal `docs/HADAL_KIT5.md`; nothing in `web/` changed.
Measured with `scripts/kit5_test/` (`duel.mjs`, `dps.mjs`; `KIT=5` for the new kit): 18 computer matches, damage to the opponent per match 2705 today, 5876 with two halves, 5897 Borea.
yolowen: "I like the shape of this", the recast should "rhyme with the spell its recasting". Every pair now shares one motion (thrust, burst, spin, pressure), his dark, the jelly's light; W2 blinds instead of slowing. Tested again: 5935, kills 66 : 25.

## 2026-12-25 - Hadal: lance whirl and plunge open the recall, his stop senses his real speed (in the game, waiting for yolowen)
yolowen after playing: the first two seconds of the recall "feel a little empty", spin the spear, then "a dramatic plunge into the ground, as if he's calling the jellyfish to him"; the brake looks "like he's coming to a screeching halt", "tune the halt so it senses his movement. If he's moving fast and comes to a quick stop, the skirt follows the speed".
Recall: two turns of the lance over his head (.40 to 1.14), plunge at 1.50, one crimson ring runs out, the tentacles start down at 1.62. Broken off in the whirl, the lance runs out through `riptide` / `riptide_go`. Brake: soft, upright, 1.05 s; the rest is live in `hadalturn.js` `carry()`: joints of skirt, tentacles, cloak and filaments keep the speed he loses. Stopping from 230 / 335 / 440 / 700 throws the hem 0.28 / 0.32 / 0.37 / 0.52 m ahead of his hips.
Checked: 127 tests pass; recall broken off by walk, stop, Q, W, recall and stun leaves nothing behind; skirt against the lance's shaft 0 contacts in live stops at four speeds and in the recall's opening (the check does find it when the lance is pushed in on purpose); 0.07 ms a picture. Films `review/hadal_joins/brake.jpg` (`scripts/hadal_brake_film.js`), `opening.jpg`. Before: `review/code_before_momentum/`.
Next round: ways out of W, E, the idle and a stun; measure R and the basic attacks.
Gotcha: `trail()` aims every joint back at its old place, so a throw put in before the aiming cancels itself; add it after. Gotcha: a check that only ever says "none" needs a control where it must say yes; mine had been measuring nothing.

## 2026-12-24 - Hadal: recall "The Strand", the brake and Q's ways out are animated and in the game (waiting for yolowen)
yolowen: "Animate all three". Nine clips (`riptide` again, `brake`, `riptide_go`, `strand`, `strand_in`, `pull`, `pull_go`, `drop`, `land`), baked with `scripts/hadal_joins.sh`; the ghostly tentacles are made in code (`web/src/view/strands.js`). His jelly no longer takes part in the recall: `come`, `goBack`, `locked`, `bell` are gone from `jelly.js`, the diving bell's effects from `hadalfx.js` and `heartjelly.js`.
Checked: 127 tests pass; the recall broken off at 38 moments by walking, stopping, Q, W, a new recall and a stun, always whole and on the ground 1.2 s later; drawing the tentacles costs 0.6 ms a picture. Films `review/hadal_joins/strand.jpg`, `player.jpg`, `joins.jpg`, `beside_borea.jpg`. Before: `review/code_before_strand/`.
Next round (told yolowen): ways out of W, E, the idle and a stun; measure R and the basic attacks.
Gotcha: a way out that begins in the middle of another clip must begin moving (first pose 'G' in `seq`, not 'f'), or he hangs for a moment. Gotcha: bright additive tentacles turn pink on sunny stone; dark crimson that covers what is behind it stays red.

## 2026-12-24 - Hadal: storyboard of a new recall "The Strand", transition rule (waiting for yolowen)
yolowen: idle "looks a lot better"; recall: his jelly stays where it is, ghostly red tentacles of its kind come down and one zips him home; and a rule: the animator works out transition animations (brake like Borea, Q's way out is stiff and badly timed). Storyboard only, nothing in the game changed: `review/hadal_strand/board.jpg` (`scripts/hadal_strand.sh`).
Rule written into `docs/CHAMPION_STANDARDS.md` (Core 11, "Transitions" in chapter 4, order of work, checklist) and `roles/animator.md`. New check `scripts/hadal_joins_scene.js` films every join and prints its speed; result and plan in `docs/HADAL_MOVES.md`, "Joins to make". His Q hangs 0.15 s and then swings the lance a second time at 7 m/s: that is the stiffness.
Gotcha: tentacles spread under a low open bell read as spider legs; keep them hanging together.

## 2026-12-24 - Hadal: calmer idle, solemn recall "The Vigil", kit without zones on paper (waiting for yolowen)
yolowen: "Current sway is a little too much - the idea is right, but let's tighten it up. Skirt puffing also clips through his spear. It also clips out during recall as well. The pose he takes when recalling is also kind of corny. Remember that he has been hardened by the depths - recalling should be a solemn thing, thankful that he's been able to fight one more day. I like the idea of him planting his spear down and waiting solemnly while the jelly brings him back to safety."
New: the planted lance is solid for the skirt (`spared` in `hadal_jelly.py`), less than half the sway; recall: plants the lance, bows over it, hand on his heart at the end; the water under him goes from the dark up to light blue (before: down into the dark), slow heartbeats, no burst.
Kit: "We may have to scrap the idea of the zones affecting gameplay"; proposal `docs/HADAL_KIT4.md`: press again within 4 s and the jelly casts its own half. The zones are still in the game until yolowen says yes. Before: `review/code_before_vigil/`.
Measured: skirt against lance `watch` 0 of 113 moments, `plant` 0 of 23, `listen` 0 of 177, `bell` 1 of 161 (one picture in mid-swing). Motion idle 0.30 m/s (was 0.74), recall 0.17 (was 0.93): still on purpose. 129 tests pass. Films `review/hadal_watch/idle.jpg`, `recall.jpg`, `beside_borea.jpg`, poses `vigil.png`.
New checks: `scripts/hadal_skirt_check.py` (skirt against lance, every third frame) and `scripts/hadal_grip_check.py` (right hand to shaft); run both on every clip with a planted lance.
Gotcha: making room for the skirt pushed the lance out of his reach (hand up to 60 cm off the shaft). Fix the room and the grip together: stand him over the lance and grip lower. `listen` no longer tears the lance out of the ground, because it cut through the skirt.

## 2026-12-24 - Hadal: idle and recall made again to flow, zone bonus stays 3 s, kit proposal (waiting for yolowen)
yolowen after playing: "They are okay, but I don't feel they're as dynamic and dramatic as Borea. What if his body moved and flowed with the current, instead of resisting a current from a single direction?", and asked whether we read CHAMPION_STANDARDS: read, but this round was not checked against it. Measured: planted idle 0.27 m/s and recall 0.48 against Borea's 0.78 and 1.79. New: he rides the swell round the lance in a figure of eight; recall in acts over water that sinks from light blue to crimson, ending in his largest pose: he shoots up out of the bell, which turns over under him like a flower (`rising` in `hadalmodel.js`, `flip` in `heartjelly.js`). Now idle 0.74, recall 0.93 (the clip alone, without what the game adds): still half of Borea's, whose recall crosses 7 m. New checks `scripts/clip_motion.mjs` and `scripts/beside_borea_scene.js` (film `review/hadal_watch/beside_borea.jpg`), three new rules in the standards.
Zones: leaving one keeps its bonus for 3 s (`minding`, `lingers`, `trailing` in `index.js`; ring at his feet), 4 new tests. Kit ideas on paper: `docs/HADAL_KIT3.md`. Films `review/hadal_watch/idle.jpg`, `recall.jpg`; before: `review/code_before_flow/`.
Gotcha: the first try kept his largest pose behind a red bell on red water; only the film beside Borea showed that nobody could see it.
Gotcha: the grip on a planted lance can come 45 cm off without showing in a still from the front; read "right hand to shaft" in `-- check`.

## 2026-12-24 - Hadal: The Watch as idle, The Diving Bell as recall, in the game (waiting for yolowen's verdict)
yolowen picked idle 3, with the "light is out" pose of idle 2 while the jelly is dark, and recall C, and asked: would enemies be confused by two jellies? Answer, built and tested: one jelly, always (rules in `docs/HADAL.md`). New clips `plant`, `watch`, `listen`, `curl`, `bell` (`scripts/hadal_jelly.py`; bake and export with `scripts/hadal_watch.sh`, about 6 minutes). Films `review/hadal_watch/idle.jpg`, `recall.jpg` (`scripts/hadal_watch_scene.js`, in two parts with `ONLY`). Rules in `jelly.js` (`come`, `goBack`), 5 new tests, 125 pass.
Gotcha: a bell rib may not point steeper than 53 degrees up unless the clip says `steep`; before that it flipped over by up to 159 degrees in one picture. Stills never show it: run `-- check` on every new clip.

## 2026-12-24 - Hadal: storyboards for the idle and the recall, yolowen chooses
yolowen: "Let's storyboard a few different ideas for both so we can settle on one that really tells the story of the character." Idle: 1 The Gatherer (finds a pearl of light, tucks it under the bell), 2 The Depths (another stance in every zone and when the light is out), 3 The Watch (anchored to the planted lance, listening). Recall: A The Dive (black water opens, jelly sinks first, he follows), B The Ascent (the jelly carries him up, crimson to light blue), C The Diving Bell (the jelly closes over him). PM's pick: 2 as the standing pose with 1 as its rare moment; recall B. Nothing in the game changed.
Sheets `review/hadal_boards/idle.jpg`, `recall.jpg`; draw again with `scripts/hadal_board.sh` (poses `hadal_board_poses.py`, pictures `hadal_board_scene.js`). Gotcha: tentacles spread out over the ground read as a spider from the game camera; let them trail to one side or coil under the bell.

## 2026-12-24 - Hadal: the zones fade from light blue to deep crimson
yolowen: "Screen flavor color should fade from a light blue to a deep crimson red, to drive home the story of leaving light and going into darkness." Colour follows the distance without steps (`deep()`, `fade()` in `hadalfx.js`): light blue, violet, crimson; edges, thread, circles, Q trail, jelly's ground light and healing glow all use it. Snap line is now pale. Film `review/hadal_crimson/film.jpg` (`scripts/hadal_fade_steps.mjs`). 120 tests pass. Before: `review/code_before_crimson/`.
Gotcha: red light added to green grass is orange. The edge light first shifts the ground's own colour (multiply pass), then adds light. If a low-health warning ever comes, it cannot be red edges for Hadal.

## 2026-12-24 - Hadal: lines on the ground where a zone ends, screen edges quieter
yolowen: circles that show when you leave a zone, like Orianna's ball; they reform when the jelly has moved, slightly visible, never in the way; the screen effects can be less intrusive. `ZoneLines` in `hadalfx.js`: two circles (500 gold/violet, 1000 violet/blue), only for Hadal's own player, bright only beside him, drawn anew from his side in 0.6 s, gone during R and while the light is out. Edge light at about 60 percent. Film `review/hadal_circles/film.jpg`, `close.jpg` (`scripts/hadal_circles_steps.mjs`). 120 tests pass. Before: `review/code_before_zone_circles/`.

## 2026-12-24 - Hadal: his four spells have their own animations, with the Cup Lance (waiting for yolowen's verdict)
yolowen: "let's go ahead and start animating the spells". New clips `riptide`, `sand`, `send`, `dive`, `rise` in `scripts/hadal_jelly.py`; `bash scripts/hadal_spells.sh` bakes them and makes the game's file (45 s). W's ink is now a spray kicked out of the ground. Film `review/hadal_spells/film.jpg` (`scripts/hadal_spells_scene.js`), joins measured by `scripts/hadal_chain_scene.js`. 120 tests pass.
Gotcha: while a glowing effect runs, colours mix in linear light, so the faintest gold on black shows as muddy brown: nothing may add light over the darkness. Before: `review/code_before_spell_clips/`.
NEXT: yolowen plays them; then idle and recall; then sounds.

## 2026-12-24 - Hadal after yolowen's first play: no more darkness, screen-edge light, snap to the middle zone with a warning, Cup Lance in his hand
yolowen: too dark, looks nearsighted, fog of war is a core element; wants effects round the screen, an indicator before the snap, the snap into the middle zone; noticed the old weapon. All built. 120 tests pass. Pictures `review/hadal_kit2/film.jpg`, `match.jpg`, `lance.jpg`. Before: `review/code_before_screen_zones/`.
NEXT: yolowen plays it, then the animations (Q, W, E, R, idle, recall) with the lance.

## 2026-12-24 - Hadal: the heart-jelly kit is PLAYABLE (rough). yolowen played it
yolowen: "Build it". Jelly, thread, three zones as bright, dim and dark water, Q Riptide, W Black Sand, E send, R blink and crush; borrowed animations, plain effects, no sounds. 118 tests pass, two computer matches of 12 min without errors.
Fixed on the way: the game could stop when a picture was drawn while Hadal was still loading (`stage.js`). Pictures `review/hadal_kit2/film.jpg`, `match.jpg`. First kit kept in `review/code_before_heartjelly/`.

## 2026-12-24 - Hadal: yolowen sets Q Riptide (short spiral dash), E moves the jelly, R blinks to it. yolowen said yes.
W Black Sand; R also brings shield, darkness and crushing depth (PM's joining of yolowen's wishes). `docs/HADAL_DEPTH.md` version 7. Nothing built.

## 2026-12-24 - Hadal: E Lifeline (he flies back to the jelly, shielded), R Crushing Depth.
No recast to move the jelly any more: it comes by itself when the thread is tight, R sends it out. W Black Sand. Middle zone = faster, agreed. Dropped: Descent, the whale. `docs/HADAL_DEPTH.md` version 6. Nothing built.

## 2026-12-24 - Hadal: passive with THREE ocean zones (yolowen), light collecting scrapped.
Sunlight = spells heal, Twilight = open (PM: a hit makes him faster), Abyss = armour penetration. Spells the same in every zone (PM). `docs/HADAL_DEPTH.md` version 5. Nothing built.

## 2026-12-24 - Hadal: heart-jelly moves to the PASSIVE (yolowen), Q W E all combat.
yolowen wants the kit rounded out before any more assets or animations. `docs/HADAL_DEPTH.md` version 4: the jelly comes by itself when the thread is tight, or on a double tap of W; W is yolowen's own speed boost with stun again. Nothing built.

## 2026-12-24 - Hadal: the bell becomes a HEART-JELLY (yolowen)
yolowen: "one of the red jellies we conceptualized ... Call it something like a heart-jelly ... he uses this jellyfish for light when traversing the depths". Its glow is the border between near and deep. Rules: `docs/HADAL_DEPTH.md` (version 3). Picture: `review/hadal_ideas/heartjelly.jpg`. `web/` untouched.

## 2026-12-24 - Hadal: diving bell, simpler version 2
yolowen likes the idea; worries about repositioning, counterplay, the bell under his tower and too many commands. `docs/HADAL_DEPTH.md` rewritten: two states instead of three, one button that calls the bell to where he stands, a 1500 line that cannot reach mid lane from the tower, a breakable bell, no second presses.

## 2026-12-24 - Hadal: yolowen's DIVING BELL, depth = distance from it (version 1, three depths)
yolowen: "the further or closer you were to the diving bell, or whatever you want to call it, your abilities changed or got stronger"; the bell can be set in place and recalled.
Worked out as a kit in `docs/HADAL_DEPTH.md` (three depths; Q Lifeline, W the bell, E Black Sand that becomes The Long Fall, R The Silent Giant home to the bell). Picture `review/hadal_ideas/bell.jpg`. Next after a yes: rough playable version with plain effects. `web/` untouched.

## 2026-12-24 - Hadal, second pass: six moments of the dive. yolowen answered with the diving bell (above)
yolowen: "more of the spells should play into the storytelling of a deep sea warrior venturing into the deepest part of the ocean. Let's have the agent come up with a couple more poses." The animator invented eight, six were posed.
Sheet `review/hadal_ideas/dive.jpg`: 10 The Long Fall, 11 The Trench, 12 Crush Depth, 13 The Silent Giant (whale, ultimate), 14 The Find, 15 Lifeline. First nine: `review/hadal_ideas/sheet.jpg`. Ideas, PM's pick, how to draw it again: `docs/HADAL_SPELL_IDEAS.md`.
PM's pick: passive The Find, Q Lifeline, W Black Sand, E The Long Fall, R The Silent Giant with yolowen's darkness in its wake. `web/` untouched.

## 2026-12-24 - Hadal: nine dynamic shots for a new kit. yolowen wants a SECOND PASS with more story (the dive to the deepest place)
yolowen on the kit: "I don't think I'm super pleased with the overall kit just yet. It feels uninspired." Wanted: Hadal posed "in a few different dynamic shots to help inspire us to come up with new spells", as for Borea.
Sheet `review/hadal_ideas/sheet.jpg`; ideas, poses, PM's pick and how to draw it again: `docs/HADAL_SPELL_IDEAS.md`. 1 Harpoon, 2 The Lure, 3 Engulf, 4 Black Sand (yolowen's idea), 5 Medusa Waltz, 6 Lantern Bloom, 7 Living Reef, 8 Riptide, 9 The Whole Weight of the Sea.
Stills only, `web/` untouched. After the pick: new rules in `HADAL.md`, rough playable version, then animation; the Cup Lance as a real game model in the same round.

## 2026-12-24 - Hadal's coral weapon: four looks. yolowen picked 3, CUP LANCE
In his hand in the real game: `review/hadal_weapon/look.jpg` (trident on top for comparison), close-ups `close.jpg`. 1 Branch Spear, 2 Reef Club, 3 Cup Lance (point of a spear, weight of a club; its red cups could light up with the lights he carries), 4 Antler Blade (broad, for kicking up ink). PM recommends 3.
Pale coral reads far better against his dark crimson than the grey rock did. Looks only: dense sculpts with painted corners (100,000 triangles and more); the chosen one must be rebuilt at about 2,000 triangles (trident: 1,410) with its paint in the texture, in `hadal_parts.py`. Nothing in the game has changed.
Make them again: `bash scripts/hadal_weapon_looks.sh` (about 25 s, game running); shapes in `scripts/hadal_coral_looks.py`.

## 2026-12-24 - Standards for every new champion, written by a new role: Director of Product. In use; three questions open
Linked in the notes, the role files and the PM skill after yolowen's "Add the links" (2026-12-24). That is a yes to using it, not to every judgement in it.
yolowen asked for a brief on Borea's principles that future agents can work from. Result: `docs/CHAMPION_STANDARDS.md` (Core for everyone, then chapters for model, colour, animation, effects, sound, order of work). Role: `roles/director.md`.
Drafted from yolowen's own messages, the approved and rejected work, and measured files. PM checked quotes and numbers. Then a fresh agent used only this document for an invented champion (a lighthouse keeper of storm and salt): it worked, and its findings are in.
Open: which of its judgements yolowen shares (Borea's W as "too many flakes"; must every champion be serious; own recall and defeat scene for each); yolowen was asked twice and has not answered, see `docs/NOW.md`. Not settled by any approved example: ranged attacks, people, effects always on the body, large ground areas.

## 2026-12-24 - Hadal the jellyfish: all 19 moves and the turning are IN THE GAME. model and animation LIKED by yolowen. NEXT ROUND below, not started
yolowen, 2026-12-24, after playing the full jellyfish set: "Looks really good. I really like his new model and animation - you did a great job bringing jellyfish warrior to life. We could definitely do some more work on his basic spells, idle animation, recall animation, and maybe reworking his trident to be more of a club or spear of deep sea coral. W Burst animation could be a little bit more dramatic, and I think it would be cool for the E if he used his weapon to kick up ink from the ground, almost like a sand spray. We can tackle this tomorrow, since it's late and I want to go to sleep."
Liked, keep: model, jellyfish motion. To do:
1. Weapon FIRST (a "maybe": show looks before building): club or spear of deep sea coral instead of the trident. It decides the poses of E, Q, idle and recall, so settle it before animating.
2. E: he kicks ink up out of the ground with the weapon, like a sand spray. Replaces both the plunge and the flat black stripe. The rules (line, damage, blind) can stay.
3. W burst: more dramatic. 4. Idle: rework. 5. Recall: rework.
6. "Basic spells": more work; ask what bothers yolowen beyond E and W (movement, effects or how they play?), Q above all.
Snapshot of what yolowen liked: `review/code_hadal_jelly_liked/`, `review/hadal_moves/hadal_jelly_liked.glb`.
yolowen wants to judge walking and turning "in the context of the whole kit" and then give overall feedback. No more partial previews.
Model file `web/public/champions/hadal/hadal.glb` = `review/hadal_moves/jelly4.glb` (8.1 MB). Seen in the real game: `review/hadal_moves/moves.jpg` (abilities), `life.jpg` (standing, stun, recall, arriving, attacks, defeat, coming back), `match.jpg`, `turn.jpg`.
- Turning: `web/src/view/hadalturn.js`. Moves melt into each other along one fixed path (`Melt` in `hadalmodel.js`): 951 interruptions, 0 flips (before: 70); check with `scripts/hadal_cut_check.js`.
- His own defeat (`fallen` in `hadalfx.js`): the deep opens and takes him; he used to burst into Borea's colours.
- Still weak: effects are the rough ones (ink stripe, target-like mark), no sounds, small petal/cloak crossings close up. Next after yolowen's feedback: effects, then code-made sounds as takes.
Rollback: `review/code_before_hadal_turn/`, old model `review/hadal_moves/anim_spider.glb`.

## 2026-12-24 - Hadal: real body and 18 animations are IN THE GAME. yolowen played: SPIDER, not jellyfish. Being redone
yolowen: model "looks pretty good", keep the aggressive lean; skirt and tentacles must be a jellyfish's, "swimming through the air"; more drama, Borea's principles, squash and stretch. New guide: top of `docs/HADAL_MOVES.md`. Clips keep their names.
First four rebuilt as a jellyfish (`idle` `glide` `stab` `rip`: `review/hadal_moves/jelly.glb`, strip `jelly1.jpg`, film `jelly_film.mp4` by `scripts/hadal_jelly_film.js`). NOT in the game yet: clips without size tracks would leave him stretched, so all 18 go in together.
Then `jelly2.glb` (strip `jelly2.jpg`): faults of those four mended, new `attack1` `attack2` `stance`; attacks tried in the game, hits on time. WHEN WIRING IN: export with `--fps 120`; `hadalmodel.js` must go to the loop `stance` when an attack clip has run out (now he stands frozen about 0.5 s until the next blow) and for about 2.5 s after the last one. yolowen on the film: "New jellyfish motif is fantastic, well done! I'm down to animate the rest. What if we also gave him some turn tech, like we did with Borea?"
Turning: `web/src/view/hadalturn.js` (every joint of skirt, tentacles, cloak keeps its old heading a little longer than the one before; look first, bank, trident follows the hand; over 100 degrees = brake with the open bell and jet off). `hadalmodel.js` also plays `stance` between and after blows. Looks only, no rule changed. Film `turn_film.mp4`, before/after `turn.jpg`. Code before it: `review/code_before_hadal_turn/`.
Menu name "Hadal (in progress)". Body `web/src/view/hadalmodel.js`, model `web/public/champions/hadal/hadal.glb` (7.2 MB, from `review/hadal_moves/anim.glb`), rules unchanged. Film `review/hadal_moves/film.jpg`, match `match.jpg`, strips `anim2.jpg` `anim3.jpg`. 109 tests pass. Code before it: `review/code_before_hadal_model/`.
Fixed on the way: attacks hurt before the trident arrived (`figure()` did not pass `hit`); R's black ground swallowed his tentacles; after a recall he rises at his base.
Still weak: closed cloak shows a dark gap in front (W); one-frame flicks when a move is cut short (rip, ink, attack2, into die); hem slightly in the ground in places. Effects are still the rough ones (ink, target-like mark), no sounds.

## 2026-12-23 - Hadal: model APPROVED for animation, yolowen picked his moves, animation under way
Pick: Undertow for stab, rip, ink and darkness; Hunter for everything else (`docs/HADAL_MOVES.md`).
First four clips made (`review/hadal_moves/anim1.jpg`): stab and glide good; sent back: stance (trident back, as in glide), rip (must match the picked still), tentacles like spider legs in glide. The other 14 clips follow in the same go.
Real body for the game: `web/src/view/hadalmodel.js`, NOT connected yet (`stage.js` still makes the stand-in). Check it with `scripts/hadal_body_check.js`. To connect: `hadal.glb` to `web/public/champions/hadal/`, `HadalModel.load()` in `stage.js`.
yolowen: "Yes, animate him". Three directions as still pictures first (`docs/HADAL_MOVES.md`), yolowen picks, then animation. Approved model kept as `review/hadal_model/hadal_approved.blend` and `.glb`. Not in the game yet.

## 2026-12-23 - Hadal: real model, round 3
Reshaped and fully repainted after yolowen's "unfinished" and "more demonic than deep sea": octopus arms with suckers, fish-fan crown, gills, webbed hands, rippling mantle, no spikes. Cloak unchanged (not picked by yolowen). 23,094 triangles, 138 bones, two 2048 textures. Sheet `review/hadal_model/sheet.png`; older rounds kept beside it.
PM: ready to animate. Small things left: step where arm meets chest, bare nape, hem tips in the picture pose. From behind he is nearly all cloak, so red and black still carry the mood there: offer yolowen sea markings on its back.

## 2026-12-23 - Hadal: real model, two rounds, a third under way. Not in the game yet
yolowen on round 2: "Looks unfinished, and reads more as demonic than deep sea." Change head, body and arms, skirt and tentacles; the cloak was not picked and stays. Directions: `docs/HADAL_MODEL.md`, top.
Built, painted and rigged by script in background Blender (`scripts/hadal_build.py` > `hadal.blend`, about 18,000 triangles, 138 bones, two 2048 textures, every corner weighted). Brief, bone list and gotchas: `docs/HADAL_MODEL.md`. Sheet: `review/hadal_model/sheet.png` (game, close-ups, beside yolowen's picture); round 1: `look_round1.jpg`.
PM: body, face, cloak and tentacles good. Still open: skirt petals jagged, hair too spiky, crown a bit like a flower, cloak red a touch too pink, arms poke through the closed cloak a little. No animations yet; the playable Hadal is still the stand-in.

## 2026-12-23 - Hadal: yolowen wants to keep going
yolowen, after the rough version: "Could definitely use some work on animations and the model, but I would definitely be open to keep working on this one."
Next: a proper look before any animation. Sculpt him closer to `refs/champion2/yolowen_reference.webp` than the stand-in, try versions of the cloak's BACK (what his player mostly sees), judge from the game camera, show yolowen one sheet. Only the picture was looked at so far; nothing sculpted, no game code changed.
Editing `web/src` reloads an open game: sketch in `scripts/` or on a second copy of the game (`game_shots.mjs --site`).

## 2026-12-23 - Hadal: rough version playable
yolowen: "Build it". All four abilities, Heartlight and Bring It Home, with a stand-in body and plain effects; no sounds, no final model. What was decided on the way and what is missing: `docs/HADAL.md`, "The rough version".
Shared rules: blind, zones of darkness, `onSlay`, `onRecalled`. Borea, map and match play as before. 108 tests (16 new). Played for real by script, alone and in a match; not yet by a person. Pictures: `review/hadal_rough/film.jpg`, `match.jpg`. Rollback: `review/code_before_hadal/`. Not on GitHub.
Rule tests do not run the effects: a crash on their first frame only showed in the real game. Always film new effects.

## 2026-12-23 - Second champion: Hadal, the Abyssal Guardian. CONCEPT agreed with yolowen, nothing built
yolowen brought a picture (`refs/champion2/yolowen_reference.webp`, "Mine or made for me") and stopped the PM's own three ideas before any was drawn. Name and collecting lights from enemies: "I like". Trident of deep-sea rock and Q, W, E, R are yolowen's; numbers, blind = attacks miss, the R heal and Bring It Home are the PM's. All of it: `docs/HADAL.md`.
Sheet `review/champion2/sheet.jpg` (first ability idea: `sheet_first_idea.jpg`), staged in the real game by `scripts/champion2_look_scene.js`: a stand-in for pictures only, not loaded by the game. Borea (Kit), map, match and `web/` untouched.
Next, if yolowen agrees: a rough playable Hadal from `web/src/champions/blockout/`, before any final model, animation or sound.

## 2026-12-23 - Kit is now Borea, The Colors of the Sky
yolowen chose the name, the title and the story (BRIEF.md, top). Visible texts only: menu, ability panel and tooltips, loading box (now with the title). Files, folders, ids and code keep "kit". 92 tests. Picture: `review/match/borea_name.jpg`. Rollback: `review/code_before_borea/`. Not on GitHub.

## 2026-12-23 - Mantle (Q) leaps over minions. In the game, APPROVED by yolowen ("Feels right")
yolowen: Q in a minion wave feels weird, Kit does not move at all. Measured in 19 waves with the cursor far ahead: 0 u before, 250 u now. Rules in KIT.md. An enemy champion on the way still stops the pounce (told yolowen, can change).
Also: standing champions are no longer stuck inside minions, those slide out from under them (`lane.js` `makeRoom`); `slipUntil` in `champion.js` lets Kit leave a wave after the landing. Picture: `review/match/mantle_in_wave.jpg`. 92 tests. Rollback: `review/code_before_q_through/`.

## 2026-12-23 - Black box on level-up: fixed
yolowen won a match (6 to 5, 19:34, level 15 against 13, Fair) and saw a black box whenever a champion levelled up. Cause: the level-up light column (`guardfx.js`) took `pow` of a number just below 0 on its top edge; that one invalid pixel was smeared into a big square by the glow, which only runs while something glows, so it never showed on a quiet screen.
Fixed in the column and in `glow.js` (invalid pixels are dropped, so no effect can do this again). Scan of every frame: 228384 black pixels before, 0 after. When checking an effect, check it with the glow running too.

## 2026-12-23 - Flight and E, after yolowen played the match. APPROVED ("Feels right", 2026-12-23)
yolowen: stacks on Kit's health bar, a more dramatic change from ground to flying, attacks refresh Flying, E point blank OR a drawn line.
1. Health bar: four segments under it (the last one before flight is brighter); while flying one bar empties with the time left and flashes when a hit fills it (`hud.js` `stacks`).
2. Every flying attack that hits starts the 4 s again. Measured: attacking waves without a pause, Kit now stays up 16 to 36 s instead of 4.
3. E is a line, tapped or drawn (`featherLine` in `kit/index.js`, `drawn` abilities in `controls.js`). It goes through everyone, so one E does about 50 % more to a whole minion wave (172 against 113); the most it can do to one enemy is unchanged. Pickups give less, see KIT.md.
4. Take-off (passive only; W and R keep theirs): anim pass 15 `_soar` (coil, straight up, wings snap open at the top) and `soar` in `hunt.js` (one ring, wind after Kit, wings of light). Sound unchanged. Pictures: `review/takeoff/`.
88 tests. Rollback: `review/code_before_flight/` (code and kit.glb), `scripts/anim_lib_pre_anim15.py`, `kit_champion_lowpoly_pre_anim15.blend`.
The full model export takes over two minutes: run it in the background.

## 2026-12-23 - Footsteps and horns: softer and rarer (yolowen, after playing: both "Too loud" and "Too often"). APPROVED ("Feels right")
Steps: 6 dB down (stone -15 to -21, grass -12 to -18) and two a running cycle instead of four (`footfalls` in `kit/index.js`). Horns: a wave only gets one when it brings a siege minion (every third, about every 90 s) and never within 10 s of another horn; wave -13 to -19, match start -8 to -13, guardian slain -9 to -13, tower won -8 to -12, tower lost -10 to -14. Victory and defeat, the guardian and all other sounds unchanged. 86 tests pass, recorded silently again.

## 2026-12-23 - World and match sounds in the game (yolowen: "Use your picks", the first take of every group). APPROVED after the footsteps and horns were softened, see above
`view/worldsound.js` decides (its `WORLD_SFX` has files and levels), files in `web/public/world/sfx/` and `web/public/champions/guardian/sfx/`. Garden and water loop (`audio.loop`; quiet in a hidden tab), footsteps follow the running clip (`footfalls` in `kit/index.js`), stone or grass by the map, the guardian is heard from where it stands and not when hidden (`fx.voice`), a stopped blow stops its sound.
The big call sounds at the start of a match, or with the first wave if the first click comes later. New because the ping sounds needed it: G "on my way", V "danger" at the cursor, at most three in 4 s.
Checked: `scripts/world_sound_scene.js` records 44 s of the real game silently: every sound on time, loudest moment 0.84 (quake) at full volume, nothing clips. 86 tests. Measured, not heard by the PM. Rollback: `review/code_before_world_sounds/`.

## 2026-12-23 - Longer lane, slower waves, and a 1v1 match. In the game, APPROVED by yolowen after winning a match ("Feels right", 2026-12-23)
yolowen: bigger lane, slower waves, "a real in-game scenario", more world sounds. Chose "1v1 lane match" against "a stone guardian".
Lane: about twice as long (`LANE` in `maps/garden.js`), two towers and a crystal per side, minions 250 instead of 325 (first clash after about 21 s, was about 12), a tower is safe while the one in front stands. The ground is painted in five sheets (`SHEETS` in `view/garden.js`).
Match: `engine/match.js` (all numbers in `MATCH`: start at level 3, R from 6, gold, XP, three goods to buy at the base), `engine/rival.js` (the computer player: Gentle, Fair, Fierce; same orders as a person), `champions/guardian/` (rules), `view/guardian.js` (body), `view/guardfx.js` (warnings, cracks, stun stars, level light), `view/matchhud.js` (score, shop, small map, end). Menu "Play": 1v1 match, Free practice, Training dummies.
Changed for Kit: a stun, knock-up or shove now ends a spell or a wind-up. Kit's own numbers are untouched; in a match bonus damage starts at 12 (60 in practice).
Balance, computer against computer on Fair: Kit wins more duels, towers fall on both sides, 14 to 17 min and longer. Someone who never shows up loses after about 10 min. Not yet played by a person. 79 tests; 8 ms per picture at 1080p in a full fight, as before.
The guardian's look: yolowen chose the Gatekeeper (`review/guardian/looks.jpg`); Bell Warden and Autumn Lion stay in `view/guardian.js`, mostly unanimated. Open: how the match plays. The world sounds are in, see above. Sheets: `review/match/`. Rollback: `review/code_before_match/`.
Whole-page pictures: `node scripts/game_shots.mjs --query "&scenario=match" --pages steps.mjs`.

## 2026-12-23 - Screen shake removed everywhere. Signed off by yolowen: "Feels right"
yolowen: "Can we remove the screen shake? It's a little jarring". All 18 calls, `fx.shake` and the camera part in `stage.js` are gone (spells, third claw hit, defeat, tower hits and falls, recall). New effects must not bring it back: weight comes from pose, dust, light and sound. Rollback: `review/code_before_no_shake/`.

## 2026-12-23 - The recall has its sound: "A day in eight seconds" (yolowen took the PM's pick). In the game, signed off by yolowen: "Feels right". The recall is finished
`web/public/champions/kit/sfx/Recall_*.wav`; when each starts: `recall.sounds` in `champions/kit/index.js`; `playRecall` starts them on the game's clock, `hushRecall` (from `cancelRecall` and `onDeath`) fades them in 0.15 s.
Recorded silently in the real game with `scripts/recall_sound_scene.js` (replace PART by 0, 1 or 2; the three can run at once): hatch 0.53 at 6.20 s, landing 0.48 at 8.40 s, as on the listening page; silent 0.35 s after five interruptions. 70 tests, build. Rollback: `review/code_before_recall_sounds/` (its tail fix is already in).

## 2026-12-23 - Sounds for the recall, made by code (picked, see above)
Three whole styles, `scripts/sfx_recall.mjs` + `scripts/sound_page_recall.py` -> `review/sounds_recall/listen.html` (plays with a film, whole or one moment at a time): A day in eight seconds (PM's pick), Something alive in there, Starburst. Only Starburst has notes besides a low hum: two faint glints.
Six parts so an interruption can stop them: wrap, inside, crack, hatch (loudest, 6.17 s), leap, home. When they fall and how loud: `PARTS`. Levels are for a file peak of -1 dB; the three styles of a part are equally loud. Check: `scripts/recall_mix.mjs`. Hatch -18.7 dB, a little above Kit's Updraft (-20.2). Measured only, not heard by the PM.
To wire in: play all parts from `recall()`, keep the handles, stop them in `cancelRecall` and in `die`; `home` from `arrive`; `inside` as `soft`.
Fixed on the way: facing up the lane, Kit's tail tip stuck out under the cocoon until 2.5 s. `recall.turn` 2.4 -> 1.15: Kit turns to the camera while the silk winds. 69 tests, interruptions clean.

## 2026-12-23 - Recall, the middle ground (effects only; signed off by yolowen: "Feels right")
yolowen on the calm version: "Can we find a middle ground between this and the first iteration? This one feels a little TOO muted". Kept quiet: the whole time Kit hangs in the cocoon. Rich again: dawn (12 sparks, 5 silk threads), sunset (20 embers), hatch (20 rays, 2 rings, 46 silk pieces, 52 sparks, second aurora with pink at 60 %), leap and landing (three tails). Clouds clearer, second faint star layer, soft sun rays, 7 light spikes before the hatch. Pool radius 265.
Compare `review/recall/three_versions.jpg`; the others are kept as `review/recall/skyrecall_busy.js` and `skyrecall_calm.js`.

## 2026-12-23 - Recall tidied up (effects only; yolowen: too muted)
yolowen: "Recall looks good, but I'm wondering if we can make it less visually busy. The pool of the sky is a good idea, but right now there's a lot going on." Rule used: one star per moment (pool, then cocoon, then Kit); night in green, teal and violet only.
Gone: all sparkles by day, sun rays, light spikes round the cocoon, stars on the silk, the small star layer, the second aurora, pink. Fewer: hatch rays 30 to 12, rings 3 to 1, silk pieces 84 to 26, loose sparks 349 to 48, silk threads 7 to 3, landing sparks 80 to 18. Softer: clouds, pool rim, cracks. Pool radius 285 to 250. Clip, timing and rules unchanged.
Compare `review/recall/tidy_compare.jpg`; the busier version is kept in `review/recall/skyrecall_busy.js` (copy it over `web/src/view/skyrecall.js` to go back). 69 tests, no black pixels, interruptions clean, speed as before.

## 2026-12-23 - The cocoon recall (pass 14): built; yolowen: "looks good", asked for it calmer
yolowen: "What if we combined the cocoon with the day/night cycle one? Kit encapsulates itself into a cocoon, then bursts through the night sky?" Timeline (8 s): dawn, Kit opens its wings to the sun (0-0.9); silk winds up from below (1.0-1.7); the sun crosses while Kit hangs inside and pushes at the shell (3.2, 4.3, 5.1, 5.5); night falls and light cracks the silk (5.2-6.1); hatch at 6.17 with rays, aurora and all four wings open to the camera; leap at 7.72; lands at home out of a falling star (`spawn` clip).
Clip: `Anim.recall`, built by `scripts/anim14_build_bg.py` (`-- --glb review/recall/try.glb` = quick preview, no save). Light: `web/src/view/skyrecall.js` (times in `AT`, colours of the hours in `DAY`). Rules: `RECALL` in `champion.js`; `recall: { turn }` in a champion's definition turns the scene on (Kit turns to the camera unseen inside the cocoon at 2.4 s). Radius 285; hits and orders cancel it as before, the sky fades in 0.4 s and the silk falls apart.
Lessons: facing the camera, wings need about -74 pitch to show their faces (facing away: -30 to -46); clamp uv in shaders on curtains, one overflowing pixel turns into black blocks in the glow; hashes built on sin() give blocky clouds, use the one in skyrecall.js. Checks: `scripts/recall_check_scene.js` (every frame for black pixels, six interruptions, glow off), `scripts/recall_speed_scene.js`, `scripts/compare_glb.mjs` (what changed between two models). Results: 69 tests, no black pixels, 39 other clips and the mesh identical to before; about 11 ms per 1080p picture against 10 standing; the first B no longer hitches (`warm` in skyrecall.js really draws everything once behind the loading box; without it 110 and 72 ms). When timing, wait for the graphics card after every picture, or skipped ones pile up and look like freezes. Rollback: `kit_champion_lowpoly_pre_anim14.blend`, `review/code_before_recall/`. No sound yet. Sheet `review/recall/film.jpg`.

## 2026-12-23 - Recall ideas (pictures only; yolowen chose 3 + 1 combined)
yolowen wants small vignettes for the recall (B), theme: Kit as the embodiment of the colours of the sky. Four storyboards, staged in the real game with existing poses: 1 A Whole Day in Eight Seconds (PM's pick), 2 The Last Firework, 3 Aurora Cocoon, 4 After the Storm. Sheet `review/recall_ideas/sheet.jpg`, scene `scripts/recall_ideas_scene.js` (run with `game_shots.mjs --run`).
Facts for the build: the channel is 8 s, any order or damage cancels it, today it has the body clip `recall` and no light or sound. It must end cleanly at any moment when cancelled, and stay inside about 300 units so it does not hide a fight.

## 2026-12-23 - The polished Kit is in the game (yolowen chose "Same Kit, polished", played it and signed it off: "Feels right")
`kit_champion_lowpoly.blend` = `kit_model2_same.blend` now, `kit.glb` exported from it (40 clips, 14,348 triangles, 2.9 MB). Same skeleton, every animation value identical to the old file (3,840 channels compared). Tests 68/68, build fine.
Filmed 15 moves in the real game (walk, turn, attacks, Q/W/E/R on the ground, Q/E/attacks in the air, recall, both defeats): nothing tears, wings and antennae glow, defeat drains and dissolves. Speed about the same (10 to 12 ms per 1080p picture for both).
Back to the old model: `kit_champion_lowpoly_pre_model2.blend` and `review/code_before_model2/kit.glb`. Rebuild scripts in `scripts/model2/` start from that old file. The bolder looks stay in `review/model2/bold/`.
New: `game_shots.mjs --film` (moves in motion as rows of frames) and `--perf`; `export_web_glb.py -- --out <file>` for a full export to a test place.

## 2026-12-23 - Model pass 2: polished Kit and three bolder looks (pictures only, NOT in the game, waits for yolowen's choice)
yolowen: "Same Kit, better made", then "I would also be interested in seeing what a bolder redesign looks like too." Sheet: `review/model2_compare.jpg`; shared brief: `review/model2/BRIEF.md`. Three agents (wings, body, bold), reviewed by the PM.
Same Kit: `kit_model2_same.blend`, built by `scripts/model2/same.py` (body.py + body_paint.py, then wings.py) from the untouched game file, about a minute. 14,348 triangles, same skeleton, `GAME_Antennae` is new, `GAME_Cards` is empty. Face mesh unchanged.
Bolder looks (3D sketches, same skeleton): a Storm Owl, b Luna Drake, c Silk Monarch: `scripts/model2/bold.py`, `review/model2/bold/`. PM's pick of the three: Silk Monarch.
New tools: `scripts/game_shots.mjs` (pictures of any model in the real game, about 17 s, no open tab touched) and `export_web_glb.py -- --model-only` (10 s instead of 4 minutes).
Sent back by the PM on the way: leaf-like feathers and wing roots, too much teal, startled eyes, long pink-tipped shoulder feathers that read as bunny ears.
Not checked: the moves in motion, wing glow during abilities, speed, the full export. Known: wing root goes into the shoulder feathers at the top of the flap; in recall a wing passes the lower face; the back of the head still has leaf-like green feathers.

## 2026-12-22 - Kit's defeat has its sound: "Last cry" (yolowen's choice). Signed off by yolowen 2026-12-22: "Feels right"
Files `Defeat_cry.wav`, `Defeat_crash.wav`, `Defeat_breath.wav`; keys `cry`, `down`, `breath` in Kit's `sfx`, started in `Kit.onDeath`; `Kit.update` stops the cry at the landing (0.8 s, in the air 0.6 s).
Fixed on the way: Kit dying during the Moth Dust shiver left `shakeSound` set, so the next Updraft had no dust sound.
Checked: 68 tests, build, real sound mix of both versions in the browser (loudest 0.75, no clipping). Rollback: `review/code_before_defeat_sound/`.
Lesson: the way to check sound timing is an OfflineAudioContext put in as `lab.audio.ctx` with `suspend()` stepping `lab.frame`: silent, exact, works in a hidden tab. And a tab I opened becomes yolowen's once it has been shown to them.

## 2026-12-22 - Kit's defeat (pass 13): in the game (signed off by yolowen 2026-12-22: "Feels right")
yolowen: "Kit's defeat". Two new clips, `defeat` (down at 0.80 s) and `defeat_air` (down at 0.60 s), builder `Anim._defeat`, built by `scripts/anim13_build_bg.py`: blow, last beat, a wing gives way, crash, head goes down last, stillness. `_drape` lays each wing on the ground whatever the body does.
Game: `def.defeat` in `kit/index.js` holds clips, landing times and when the colour drains (1.3 to 3.1 s, wingtips first) and the body dissolves (3.7 to 5 s). Light, feathers and the shader patch (`mortal`): `web/src/view/defeat.js`. A champion without `def.defeat` still gets the old flinch.
Fixed on the way: every glowing ring was too dim over a third of its circle, with a visible seam (`show(-0.01` is now `show(-1`), so the rings of Q, W, R and the attacks are complete too.
Sound: three styles, `scripts/sfx_defeat.mjs`, page `scripts/sound_page_defeat.py` -> `review/sounds_defeat/listen.html` (plays with a film of the game). PM's pick: "Last cry". Three parts: `blow` (stop it at the landing), `down`, `fade` (from 1.3 s). Wired in, see the entry above.
Checked: 67 tests, build, browser with glow on and off, champion switch during a defeat, colours back after the return, slowest frame 17 ms. Sheet `review/defeat_game.png`. Rollback: `kit_champion_lowpoly_pre_anim13.blend`, `review/code_before_defeat/`.

## 2026-12-22 - The project is on GitHub, public
yolowen: "Maybe I can upload this project to Github?", then "Keep it public". https://github.com/yolowen/LolChampTester (branch main). The working folder is NOT a Git folder: `scripts/publish_github.mjs` builds a clean copy in `github/LolChampTester/`, which is the Git folder.
To publish a new version (only when yolowen has approved a pass and says so): `node scripts/publish_github.mjs`, it must end with "clean", look at `git status` in the copy, run the tests there, commit, push. Changed a .blend? First `blender -b <file>.blend --python scripts/publish_blend_bg.py -- C:/Users/Public/<new folder>`, move the result into the copy, delete the rest.
Left out on purpose: `refs/` pictures (other artists), ElevenLabs files, Unreal leftovers, renders, old Blender versions, listening pages. Private paths and names are replaced in texts, PNG metadata is stripped, commits use GitHub's no-reply address. The old versions still exist on this computer only.

## 2026-12-22 - Lane sounds are in the game (signed off by yolowen 2026-12-22: "Feels right")
yolowen: "Use your picks" (Stone on stone, Soft flame, Mortar, Rockfall, Angry crystal, Slow collapse). Files: `web/public/lane/sfx/`. Rules, levels and hooks: `web/src/view/lanesound.js` (`LANE_SFX`, `GAP`, `DUCK`, `heard`). It only decides, `audio.js` plays.
`audio.js`: two sound sets (champion, lane), so changing champion keeps the lane's; `play(key, lead, rate, { db, pan })` for sounds out in the world. `soft: true` in a champion's `sfx` = the lane does not step back for it (Kit: swing, pickup, dust).
`scripts/lane_mix.mjs` now uses the game's own `LaneSound`: 151 of 151 sounds as in the approved scenes, 2 of them 5 dB louder (they start just before Kit's sound is known).
Checked in the browser: about 10 lane sounds a second in a clash, loudest moment 0.66 of 1 (no clipping), none failed to play, no errors. 66 tests. Rollback: `review/code_before_lane_sounds/`.
Lesson: yolowen may already be playing in the preview tab. Test in a tab of your own (`tabs_create`), never in theirs.

## 2026-12-22 - Sounds for minions and towers, made by code (yolowen took the PM's picks, built above)
yolowen: "Lane sounds". Three styles each for hammer soldiers, monks, cannon turtle, falling apart, tower (warning, shot, hit) and the tower's fall. Page: `review/sounds_lane/listen.html`. No chimes: a last hit by Kit is a louder, sharper crack instead.
PM's picks: Stone on stone, Soft flame, Mortar, Rockfall, Angry crystal, Slow collapse. Made by `scripts/sfx_lane.mjs <group>` (all takes of one part equally loud), `scripts/lane_mix.mjs` (two scenes from the real rules), `scripts/sound_page_lane.py`.
Crowd rules (now in `web/src/view/lanesound.js`): a raw clash makes about 17 minion sounds a second, so equal sounds keep a gap (`GAP`), pitch varies 5 %, minions drop 5 dB while Kit's own sounds start (`DUCK`), level falls with distance (`heard`), the tower's warning is always at full level.
Still silent, not part of this set: a tower standing up again, wave start, Kit's defeat, footsteps, water and birds.

## 2026-12-22 - Minions, towers and brush are playable (in the game, signed off by yolowen 2026-12-22: "Feels right")
yolowen chose "Temple Guard". Rules: `web/src/engine/lane.js` (all numbers in `RULES`). Bodies and motion: `web/src/view/legion.js`. Shots, dust, tower fall, aim: `web/src/view/lane.js`. Sheet: `review/minions_towers.jpg`.
Waves: 3 melee + 3 casters per side every 30 s, a cannon turtle in every third. They target minions first, then towers, then Kit. Left alone, a 15-minute war stays even. Panel switch "Minions and towers"; off = the old practice lane with three dummies.
Tower: 3000 health, shoots minions first, each shot in a row on Kit hurts 40 % more. Near it a range ring shows; red ring + beam + spinning mark = it aims at Kit. Only basic attacks hurt it, spells do not. Falls, stands again after 60 s (practice map). Knock-ups, dust and stuns work on minions only.
Brush hides whoever stands in it until an enemy steps into the same patch, or for 1 s after they hurt someone. Kit gets a "Hidden" tag. Kit can die now: back at the base (behind the blue tower) after 6 s; the base heals; recall leads there. Last hits are counted at the top.
Motion: march, hammer wind-up and smash, staff cast, cannon recoil, death = the stones burst apart from the last pose and sink. All poses go to the graphics card as one small picture: one draw per kind of minion.
Movement: own minions step aside for Kit, enemy ones are walked around (`flow` in champion.js). Fixed on the way: an order onto Kit's own spot stopped the game (`Arena.clearLine`). A random player ran one hour of game time without errors. 61 tests.
Stand-ins: Kit's defeat is only light and the old flinch clip, no real death animation yet. Tower damage numbers and Kit's health are first guesses. Rollback: `review/code_before_minions/`.

## 2026-12-22 - Minions: three families to choose from (yolowen chose Temple Guard, built above)
yolowen: "Minions and towers". Looks first, then rules. `web/prototypes/minion_looks.js` (made in code, no downloads): Temple Guard, Sproutlings, Beetle Legion, each with melee, caster and siege in blue and red. Sheet: `review/minion_looks.jpg`, real map, real Kit.
PM's pick: Temple Guard (belongs to the ruins and towers, serious enough next to Kit). Beetle fireflies have wings, so they can be confused with Kit in a crowd.
Size 1.15 on the raw models. Triangles per minion: about 700 to 1000 (Guard), 2000 to 3300 (the others). Lesson: a light orange-red turns brown on the path, the enemy red must be crimson.
For the build, after the choice: moving parts and walk, attack, death motion; waves (3 melee, 3 casters, a siege minion now and then); towers that shoot, warn and break; brush that hides. `src/view/shape.js` is the model helper, shared with view/garden.js.

## 2026-12-22 - Sunken Garden is the playable map (in the game, signed off by yolowen 2026-12-22: "Feels right")
yolowen chose "Sunken Garden". Now real: `web/src/maps/garden.js` (layout, `field`, heights, obstacles) and `web/src/view/garden.js` (everything you see, made in code). Sheet: `review/garden_map.jpg`.
Walls: `engine/arena.js` turns a map's `field(x, z).wall` into true distances on a 25-unit grid, so walking, path finding and dash stops work on any shape. Boxes and circles still work. `?map=testlane` opens the old lane (the tests still use it).
Layout: closed lane, river pool with waterfall (right, up-screen), jungle nook behind a broken arch (right, down-screen); R crosses the wall between them. Two towers (ally blue at the bottom, enemy red at the top), five brush patches, columns that block.
Checked in the game: Mantle stops at the cliff, R goes pool to nook, Kit walks round towers, brush bends away from whoever stands in it. 52 tests.
SIGHT RULE: the camera looks up-screen, so something h high hides the ground for 0.67 h behind it. Every tree and bush is tested against that (`seen` in view/garden.js), and cliffs are lower below open ground. Before it, Kit vanished in half the nook. Of 694 open spots 13 now hide Kit's head, all right behind a tower or a column.
Speed at 1600x900 on yolowen's PC, hidden tab, picture read back each frame: 13 to 15 ms (old lane 8, same scene before slimming 21). 0.9 to 1.2 million triangles (the look mock-up had 2.6). What helped: matte shading, tiles off screen skipped, leaves only on the upper half, coarser rocks. Map build 0.3 s. In yolowen's visible tab (853x1404 pixels, Intel graphics, standing still): 4.5 ms a frame, slowest 11. A second busy tab drags it down to 16 fps, so close test tabs before judging speed.
Not done: towers do not shoot and cannot be hit, brush does not hide anyone, no minions, no water or bird sounds. Rollback: `review/code_before_garden/`.

## 2026-12-22 - Arena: three looks to choose from (yolowen chose Sunken Garden, built above)
yolowen: "Start the arena". `web/prototypes/arena_looks.js` draws the lane in code (no downloads): Moonlit Mothwood, Amber Highlands, Sunken Garden. Sheet: `review/arena_looks.jpg`, game camera, real Kit and W. PM's pick: Mothwood.
Shared layout in `field(x, z)`: lane, four brush patches, river mouth on the right edge of the lane, second jungle opening, tower. Ground is painted once by a shader into one picture.
Looks only: walls, brush and tower do nothing yet. For the real build: collision from the same `field` (arena.js knows only boxes and circles), brush rules, two towers or one, and speed (2.6 million triangles, 12 to 14 ms a frame at 1600x900; aim for a third: skip what is off screen, fewer leaves).
Lessons: the ground must be darker and greyer than Kit; leaves need the same light on both sides or half go black; the river opens onto the lane, it does not cross it.
Checked from a second server with its own cache (`--config`, port 5174, no hot reload) so yolowen's tab never reloads.

## 2026-12-22 - Updraft's own sounds, made by code
yolowen on pass 12: "Yes, do the sounds". `scripts/sfx_updraft.mjs` + `scripts/sound_page_updraft.py` -> `review/sounds_updraft/listen.html`: wingbeat (Deep breath, Storm front, Thunderclap) and dust shake
(Dry rustle, Gold dust, Falling sand). PM's picks: Deep breath + Gold dust. No notes in any beat. Levels kept below the Nosedive crash.
yolowen: "Use your picks", so Deep breath (`Updraft_beat.wav`) and Gold dust (`Updraft_dust.wav`) are in the game. `updraft` replaces `takeoff` + `slam` for W only; `dust` starts 0.56 s after W while the clip
is still `updraft*`. `Audio.play` now returns a handle with `stop()` (short fade), so a dive or an attack cuts the dust. In the running game: beat on the push, dust 0.40 s later, mix peak 0.68 (Nosedive crash 0.74),
no console errors. 47 tests. Hidden browser tabs run at 1 fps: drive frames from the audio clock when timing sound there. Signed off by yolowen 2026-12-22 ("W is done"). Rollback: `review/code_before_updraft_sounds/`.

## 2026-12-22 - Animation pass 12: Updraft gets its own wingbeat
yolowen on the first playable W: "Good, animate it". Two clips in `Anim._updraft`: `updraft` (40 f, idle -> fly) and `updraft_air` (32 f, fly -> fly): coil f5, push f7, upright f12 (the W1 idea pose),
hang to f17, then the wings shiver and shed the dust, one light beat, hover. Passive flight keeps `takeoff`, Nosedive keeps `climb`. Effects follow the clip: wings charge in the coil, five puffs of
glitter with the shiver (`charge`, `puff` in `moth.js`; an attack or a dive cuts them short). First crouch put a foreleg joint through the floor; the front is higher now.
46 tests, GLB check clean, no console errors. Longest W frame 30 ms (one dropped frame on the burst). Sheet: `review/web_anim12_updraft.png`. Sound is still the stand-in. Approved by yolowen 2026-12-22 ("Yes, do the sounds").
Rollback: `kit_champion_lowpoly_pre_anim12.blend`, `review/code_before_anim12/`.

## 2026-12-22 - New W: Updraft + Moth Dust, and dust on R (first playable version)
yolowen: "Let's combine updraft with moth dust. It would be a cool synergy if moth dust is also applied when dashing with R."
Rules in docs/KIT.md, numbers are starting points. Engine: `Unit.push` (slides, walls stop it); pushed dummies walk back at 325 u/s, so slows can be seen. Effects: `web/src/view/moth.js`, `Glow.haze`.
45 tests. 21 patches on screen: 5.8 ms a frame against 3.8 idle on yolowen's PC. Sheet: `review/web_updraft.png`. Animation is still the old take-off (climb in the air), sound is a stand-in. Waiting for yolowen.
First haze was neon paint with bands; fixed with fine noise and low cover. Rollback: `review/code_before_updraft/`.

## 2026-12-22 - Pose ideas for a new W (inspiration stills; no game, clip or model change)
With the dive on Q, W only takes flight. yolowen: "Show me W ideas". Rule for all six: W still takes flight, because Nosedive needs it; the takeoff gets a job the kit lacks.
`review/pose_ideas_w.png` (full size in `review/pose_ideas/w*.png`): W1 Updraft (knock away), W2 Barrel Roll (dodge), W3 Silent Flight (vanish, only the shadow shows), W4 Moth Dust (slowing trail), W5 Hunter's Mark (one prey), W6 Aurora Curtain (wall of light).
Re-render: `pose_ideas_render.py ... w` (poses in `scripts/pose_ideas_w.py`). PM's pick: Updraft, second Barrel Roll. yolowen chose W1 + W4, see above.

## 2026-12-22 - Kit rework: Q has two forms
yolowen: "when grounded - not flying - it is the mantle pounce. When flying however, it turns into the nosedive. We should carry the W logic over as well - the Q cooldown gets reset once per R cast."
Q in the air = the old W dive, numbers unchanged, now on Q's cooldown and rank. Dive charges are gone. R resets Q once; PM's reading: if Q is ready at that moment the reset is kept for the first dive, so R is still worth two dives.
W = take flight for 3 s, nothing else. Engine: `form` on an ability and `champion.ability(key)`; the spell bar changes name, text, range and colour. 39 tests.
No longer played: pounce_air, mantle_air (still in the GLB). Balance to watch: dive every 7 s instead of 16; W has little left. Waiting for yolowen.
Rollback: `review/code_before_q_two_forms/`.

## 2026-12-22 - Animation pass 11: calmer movement, folded wings, smooth turns
yolowen on pass 10: squash and stretch "reads more as goofy and unserious"; fidget "looks really good" (idle2 approved, unchanged); wings opening every step make "the profile way too large"; turning "looks really cool", "do another pass to make it smoother".
Body scale in all movement clips cut to a quarter (`_grave`, `CALM`), legs stretch at most 1.16, less bounce and sway. Run = low lope, wings folded: span 3.2 m mean / 3.9 max (was 7.4 / 9.6), hips bounce 0.29 m (was 0.57). Stop: span 5.2 m max (was 8.1).
Turn: `yaw` still snaps (aim and hits exact), the drawn body follows `viewYaw` on a critically damped spring; `lean` and `bend` come from its turning speed; `Curve` in stage.js bends spine/neck/head into the turn, tail trails. Shares per bone in the kit's `bend`. Attacks and spells turn it at once.
Fades: walk 0.20, stop 0.18 in / 0.25 out, hover <-> forward flight 0.35. Largest one-frame joint step at the stop 34 -> 17 deg, into the run 29 -> 22. 37 tests, 2.8 ms a frame of script time.
Lesson: judge squash and stretch in motion, not on stills. With the scale gone, deep crouches push the elbows through the floor: raise the hips. Approved by yolowen in play 2026-12-22 ("Feels right").
Rollback: `kit_champion_lowpoly_pre_anim11.blend`, `scripts/anim_lib_pre_anim11.py`, `export/kit_pre_anim11.glb`, `review/code_before_anim11/`.

## 2026-12-22 - Animation pass 10: movement, standing, arriving, leaving
yolowen: count what is left from Unreal, make new ones, "Walking, flying", squash and stretch like the attacks, "characteristic and dramatic so it reads unique from the camera angle".
Count: 7 clips the game still played were Unreal-era (idle, idle2, walk, fly, land, recall, spawn). Idle's first pose is kept, the approved ground clips start and end on it. Forward flight had no clip of its own. All replaced; two new: `fly_move`, `halt`.
Unused leftovers still in the GLB, never played: tailflip, cast, cast_air, hit, attack, pose_*, test_wing_fold.
Walk = lope, 2 bounds per 41 f loop (coil, spring with wings a blade, wings thrown open, catch). Hover = 0.8 s beats, talons hanging. fly_move = two beats + glide. Land/spawn = brake, slam, shake. Recall = cocoon, burst, launch.
Tools in anim_lib.py: `around` (looping key poses), `reach_paw` (leg stretches before the heel lifts), `unsquash` (planted paws stay put under hips scale; set `P.sq`), `leg_mix`. Old `fly` = `_fly5`, still the anchor of the approved air clips; the game fades 0.22-0.25 s into the new loops.
Game: `Kit.baseClip` picks fly/fly_move, `def.halt` (skid after a run over 0.3 s), `updateLean` (18 deg ground, 34 deg air). Built by `scripts/anim10_build_bg.py`. 35 tests, no jump above the approved takeoff's.
Sheet: `review/web_anim10_movement.png`. NOT yet judged by yolowen in motion.
Rollback: `kit_champion_lowpoly_pre_anim10.blend`, `scripts/anim_lib_pre_anim10.py`, `export/kit_pre_anim10.glb`, `review/code_before_anim10/`.

## 2026-12-22 - Quieter chimes
yolowen on the full set: "Sounds okay. I think we should tone down the chime motifs, especially for Q and W takeoff."
Notes now sit behind the impact: softer starts, shorter, much quieter in Mantle slam, takeoff (three low notes, no bells), landing, claw hits, heavy hit and all of R. Feather pickup 3.5 dB quieter. Impacts and timing unchanged.
Measured as ring after the hit above the same sound without notes: slam 8.2 -> 0.9 dB, takeoff 2.3 -> 0.2, dash 6.9 -> 1.9, brake 8.0 -> 2.1. Chime level approved by yolowen 2026-12-22 ("That's right").
Lesson: one glowing chord is special, a chime on every move is a motif that wears out. Keep notes for moments that need a signal.
Rollback: `review/sounds_before_quieter_chimes/` (all 21 .wav files as they were).

## 2026-12-22 - Sounds for attacks, takeoff, landing, W and R, made by code
yolowen: Q and E sounds "way better than what I had ElevenLabs running originally", redo the rest. Three styles per move on `review/sounds_kit/listen.html`; yolowen: "Use your picks".
In the game: Claws of light (3 swings, 3 hits in turn, own heavy pair; 1.1x pitch in the air), Rising light (takeoff), Fading light (landing), Meteor (W: climb, fall, crash), Aurora (R: charge, dash, strike, stop).
Bug fixed in `audio.js`: sounds without a lead started up to 0.05 s late. Real-time run in the game: every part on its moment, scream ends on the crash, mix peak 0.74, no console errors. 33 tests.
Lesson: claws need bright energy (5 kHz and up) or they sound like thuds; keep W crash above the Mantle slam in total energy. Measure at the browser sample rate (96 kHz here), not 48 kHz.
Rollback: old .mp3 files in `web/public/champions/kit/sfx/`, no longer loaded.

## 2026-12-22 - Sounds for Mantle (Q) and Feather Fan (E), made by code
ElevenLabs was down, so yolowen asked for code-made sounds. `scripts/sfx_synth.mjs`: layered noise bands, gliding whistles, feather grains, falling low tones, glassy tones from one A major pentatonic scale.
yolowen chose "Use your picks": pounce Heavy, slam Burst of light, throw Blades, pickup Glass. New in the game: pickup sound, up to 8 rising steps, 0.09 s apart, back to the first after 1 s of quiet.
`audio.js`: .wav files and a play rate. Checked in the real game: slam peak 0.225 s after the cast, five separate chimes, mix peak 0.68, no console errors. 31 tests.
Lesson: plain noise bursts look (and sound) like static; a thin gliding whistle gives the swoop of the approved dive sound. The PM cannot hear: check spectrograms, let yolowen judge. Approved by yolowen in play 2026-12-22 ("Sounds great").
Rollback: the old files are still in `sfx/` (Q_tailflip_1-4, E_icicle_feathers_1), no longer loaded.

## 2026-12-22 - Animation pass 9: basic attacks chain, claw light
yolowen: VFX on the autoattacks in the same visual language, smoother transitions, "the champion still defaults to its idle animation between autoattacks".
Two causes. (1) Rule bug: the attack started at full reach, then Kit walked the last 5 units after the hit, and any step cuts the attack clip -> walk -> idle. Now in reach = stand still
(`updateMove`). (2) Every attack clip began and ended in ready(). Now each ends in the coil the next claw starts from (`chained`, LOAD1/LOAD2/LOW and AIR_* in anim_lib.py), wings half open.
New loop clip `stance`: low combat crouch held 2.5 s after the last swing, then a 0.45 s ease into idle (`def.stance`). Built by `scripts/anim9_build_bg.py`; 36 actions.
Light: `web/src/view/claws.js`. `swipe` follows the claw from 0.6 of the wind-up (engine hook `onAttackSwing`), `hit` = three slashes + flakes + flash; heavy = both claws crossing in an X with
a ground ring; flying adds a violet ring. Damage, range, hit times and attack timer unchanged. 30 tests. 2560x1600: 13 ms between hits, 17 ms (90 %: 19) while a slash is lit.
Lesson: vertical arcs straight ahead of Kit foreshorten to little bars from the game camera; sweep from the sides. Lift cuts 150 units toward the camera or the target hides them.
Sheet: review/web_anim9_attacks.png. Approved by yolowen 2026-12-22 ("Look fantastic, well done"). Pass 8 (Q, E) approved by yolowen as well.
Rollback: kit_champion_lowpoly_pre_anim9.blend, scripts/anim_lib_pre_anim9.py, export/kit_pre_anim9.glb.

## 2026-12-22 - Animation pass 8: Mantle (Q) and Feather Fan (E)
yolowen played the rough version: "Good, animate them". Six new clips in `scripts/anim_lib.py`, saved into the .blend by `scripts/anim8_build_bg.py` (35 actions now):
pounce / pounce_air 8 f (ends exactly on the 0.225 s hit), mantle 25 f, mantle_air 22 f, fan / fan_air 21 f. Built pose to pose (`Anim.through`), new `Pose.WS` = wing stretch, 1.46 at the slam.
Lesson: the mantling owl as drawn in the still (wings pitched forward) goes edge-on and shrinks from the game camera; pitched back about 46 deg the faces turn up and it reads huge.
Game: slam light now runs past the wing tips, wings and light sweep with the throw, take-off ring restyled to match R. Kit faces the throw for 0.3 s while walking on
(`holdFace`), and the leap is not cut short by walking (`breakAfter`). Damage, ranges, cooldowns and hit times unchanged. 27 tests pass, every seam 0.0, old clips same lengths.
Sheet: review/web_anim8_q_e.png. Not signed off: yolowen's eyes at full speed; Q and E still have their old sounds.
Rollback: kit_champion_lowpoly_pre_anim8.blend, scripts/anim_lib_pre_anim8.py, export/kit_pre_anim8.glb.

## 2026-12-22 — Q Mantle and E Feather Fan, rough playable version (waiting for yolowen)
yolowen picked "Mantle + Feathers", then "Build it" on the draft in docs/DESIGN_Q_E.md. Rules in `web/src/champions/kit/`, effects in
`web/src/view/hunt.js`. New engine features any champion can use: root, slow, shield. Stand-in clips: dive, slam, cast. Old Q / E sounds
still play. Feather gathering widened from 200 to 240 so the main combo returns all five. 26 tests pass, trial build fine, nothing left behind
after use. Frame time at 2560x1600 with yolowen's tab also open: 13-14 ms idle, about 16 (up to 20) with feathers lit; recheck with one tab.
Sheet: review/q_e_rough_playable.png. Not signed off: feel, numbers, all looks. Next: yolowen plays, then animations.

## 2026-12-22 - Glow and spell light test on R only (switch in the game panel, on by default)
yolowen asked whether effects like the pose stills could run in the game, and chose a test on R. Sheet: `review/web_glow_test_r.png`. APPROVED by yolowen ("Keep it"): this is the effects style for R and the base for the new Q and E.
`web/src/view/glow.js` = glow drawing, a pool of 3 spell lights, `ribbon` and `motes` shapes, usable by any spell. `web/src/view/ace.js` = R's effects. The `ace*` functions in `fx.js` pick glowing or plain. Wings light up through `model.glow` (the wing material's name).
Rules, timings, damage, clips and kit.glb unchanged. Switch off = the previous R effects. The glow drawing runs only while a glowing effect is alive.
Three's stock bloom cost ~23 ms a frame at 2560x1600 on the laptop's Intel graphics (the browser does not use the RTX 5080), so glow.js has its own: ~13 ms during R, ~7.5 ms with the switch off. Limit for 60 fps is 16.7 ms.
Look rules learned: on bright sand use deep colours, a thin white core and high `cover`, or everything turns pastel; keep the trail behind Kit so the silhouette reads.

## 2026-12-22 - Pose ideas for a Q and E redesign (inspiration stills; no game, clip or model change)
yolowen approved pass 7 ("The new R animation and VFX look really cool") and says passive, flying W and R fit the theme, but Q and E feel tacked on; asked for dramatic poses as inspiration.
Six stills on the real model, `review/pose_ideas_q_e.png` (full size in `review/pose_ideas/`): Q1 Mantle, Q2 Gale, Q3 Comet Tail, E1 Aurora Flash, E2 Feather Fan (yolowen's 2026-11-08 idea), E3 Moth to the Flame.
Re-render: `scripts/pose_ideas_render.py` (poses in `scripts/pose_ideas_lib.py`; background Blender, never saves). `P.aim` points a wing exactly where wanted. A wrapped-wing cocoon was tried and dropped: stiff wing plates cannot wrap.
From the game camera Flash and Gale read best, Mantle is smallest. NOTHING CHOSEN YET: yolowen picks the direction; Q and E stay as they are until then.

## 2026-12-22 - Prompts updated for Claude Opus 5.6 (role briefs, skills, README; no game or model change)
yolowen confirmed one behaviour from Anthropic's guide: visuals come out too plain. Visual briefs now ask for a polished result, the PM sends back plain
work, and the Blender pass keeps improving instead of stopping after two rounds. yolowen reported none of the guide's other behaviours, so that wording is untouched.
Also approved: briefs moved from Unreal to the browser game, Artist palette matched to BRIEF (no eye-mask, no eyespots), Unreal role and skill marked retired.
Originals: `archive/prompts_2026-12-22/`.

## 2026-12-22 - Animation pass 7: Aerial Ace (R)
yolowen approved pass 6 ("so much better and impactful"), made dramatic animation the standing rule (BRIEF.md, roles/animator.md) and asked for the same on R.
brace (10 f, unchanged length): slams low, wings snap to full span, hauled back 0.44 m like a drawn bow, release. dash (13 f loop): one full corkscrew roll behind
outstretched claws (limb stretch 1.45). NEW clip `dash_end` (17 f): wings burst open, body rears, both claws rip apart, settles on fly. 29 actions in the .blend now.
Game: `ROLL` 0.4 s clip rate-matched so every dash is exactly one roll; wingtip ribbons (`fx.spiral`), closing ring on the wind-up, dust and ring at launch and brake.
Damage, range, speed, stun and lockout untouched; dash_end never blocks input. Checked: 18 rules tests, all seams 0.0, `review/web_anim7_aerial_ace.png`.
Known: elbows dip about 0.13 m (8 units in game) into the ground at the bottom of the crouch. UNVERIFIED: yolowen's eyes; no new sound made for the brake.
Rollback: `kit_champion_lowpoly_pre_anim7.blend`, `scripts/anim_lib_pre_anim7.py`, `export/kit_pre_anim7.glb`.

## 2026-12-22 - Animation pass 6: bigger, fiercer attacks, takeoff and dive (PM working from the Animator brief)
yolowen, after playing the browser version: better, now go further: ferocious swipe, dramatic takeoff, more aggressive posture when the dive begins.
Rebuilt 9 clips in `scripts/anim_lib.py`, lengths and hit frames unchanged. attack1/2: whole body wrings about 45 deg each way, lunge 0.5 m, claw sweeps outside the body
outline, striking limb stretches to 1.75x at the hit (new `Pose.LS`). attack3 rears 50 deg then crashes down. Air rakes bank hard. takeoff: 0.2 s crouch with wings thrown
up, launch on one down-stroke, hang with wings spread. climb: rears up with claws bared, then tips into a steeper `dive`; `slam` re-matched to it. Every seam 0.0.
Game: Kit leaves the ground (hover, ring, dust, sound peak) when the crouch releases, `LAUNCH` 0.2 s; flying bonuses still start at once.
Checked: 18 rules tests, GLB check, in-game sheets `review/web_anim6_attacks.png`, `review/web_anim6_fly.png`. Elbows dip up to 0.1 m (6 units in game) into the ground at full lunge.
UNVERIFIED: yolowen's eyes. Rollback: `kit_champion_lowpoly_pre_anim6.blend`, `scripts/anim_lib_pre_anim6.py`, `export/kit_pre_anim6.glb`.

## 2026-12-21 - Moved to the browser: Champion Lab, first playable (PM)
yolowen: rework the project into a web platform for designing fan champions; drop Unreal; lose nothing; name roadbumps early. Built `web/` (three.js 0.188, Vite 8):
rules engine, Kit with Q/W/E/R/passive and the League attack chain, template champion `blockout`, test lane, HUD, the 11 approved sounds. Kit exported by
`scripts/export_web_glb.py`: 2.19 MB, 11,606 tris, 32 joints, 26 clips at source length. 18 rules tests pass (attack interval and hit time at 30/60/144 fps, damage,
Q/W/E/R per KIT.md, stutter-step, walls). Browser checks with real clicks and keys: attack chain, all spells, recast, held right-click, attack-move, stop, recall,
zoom, champion switching; no console errors. FIXED on the way: damage event name overwritten by its own field; crash when switching to a champion without a model.
UNVERIFIED: feel at full frame rate with a real hand on the mouse, how the sounds line up by ear, browsers other than the built-in one.
Unreal content archived and checked identical. Later the same day yolowen approved the cleanup: the project folders and caches went to the Recycle Bin. Differences from the Unreal version: docs/WEB.md.

## 2026-12-11 - Animation pass 5 + Unreal pass F: League-style attack chain (Animator, Unreal Agent; PM verified)
yolowen: attacks look stiff because each one snaps back to the default pose; wants variants that chain and a ready stance held between attacks, as in modern League.
yolowen's calls: ground variants CLAWS ONLY (right swipe, left swipe, heavy two-claw pounce), plus two flying attacks.
ANIM 5: `attack1/2/3` 45 f (1.4667 s), hit f10 (0.300 s), all start/end on one shared `ready` stance (frame diff 0.0); `attack_air1/2` 29 f (0.9333 s), hit f7
(0.200 s), start/end on `fly_ready`. Builders + HIT table in `scripts/anim_lib.py`; sheets `review/anim5_pass.png` (side), `review/anim5_moba.png` (overhead).
Export 26 actions, bind_dev 0.0 (`export/game/check.json`); old FBX kept as `kit_champion_game_pre_anim5.fbx`, blend backup `kit_champion_lowpoly_pre_anim5.blend`.
UNREAL F: 5 clips imported (26 anims; old `attack` unused). Generator `scripts/ue_gen_kitchampion_dsl.py` has ONE "BASIC ATTACK TABLE" with every number. Clip spans
the attack timer P (1.47 ground / 0.92 flying; rate = len / P, cap 1.6); AtkStage 1 windup (locked) -> hit -> 2 settle (free) -> 0. Ground alternates 1<->2 with a
25 % attack3 roll (never twice), air alternates; >= 3 s gap restarts on attack1/air1. Blends: first 0.12 (air 0.09), chain 0.03, clip end -> idle 0.28 (fly 0.15).
Move in windup = cancel, no damage, timer reset; move after hit = free (stutter-step), timer keeps running; one left click queues during cooldown. Attack montages
HOLD their last frame (blend-out trigger 0, blend-out 30 s) so chaining never shows an empty slot. Self-test `DebugScript`=2 (125 s real): 34 attacks, intervals
1.463-1.483 s ground / 0.917-0.933 flying, hit at 0.300 / 0.200 s, cancel and stutter-step measured (`review/ue_attack_chain_selftest_log.txt`).
PM re-checked: 26 anim assets, BP_KitChampion/BP_KitDummy/BP_KitHUD/NewMap not dirty, CDO DebugScript 0 (AtkSpeedMul and DbgRoll are set at BeginPlay, CDO 0 is
fine), last PIE in the editor log clean (Spawn, fidget every 10 s, no errors), backup `/Game/KitArena/Backup/BP_KitChampion_pre_anim5` exists.
NOT asked for but added by the agent: self-tests moved to BP functions (DbgScript1, DbgAtkTest, DbgLine; generator also writes `bp_kitchampion_fn_*.dsl.txt`),
`AtkSpeedMul` hook, spell cancelling a windup resets the timer, E/recall usable during the settle. UNVERIFIED (yolowen's eyes): blend smoothness, whether attack1 and
attack2 read as different from the game camera, attack3's wing opening (reads wide from above in `review/ue_attack_chain_1.png`; yolowen said claws only, so this is
yolowen's call; `ATTACK3["fold"]` in anim_lib.py), takeoff cutting the 4th attack's follow-through, real mouse clicks, low frame rates.
Rollback: BP backup above + `scripts/ue_gen_kitchampion_dsl_pre_anim5.py`. yolowen by hand: close the floating "Message Log" window the FBX import opened.

## 2026-12-08 — Unreal pass E: Q reliability, W/R dash distance, League move feel (Unreal Agent; PM verified)
yolowen's play-test: Q 'works half the time', W dash 'barely moves', movement stiff (turn before moving), held right-click only moves on release.
ROOT CAUSES: (Q) gate dropped presses while bAttacking (0.67 s of each 1.47 s attack cycle) / bCasting (0.85 s after flight end, 2.35 s per fidget), no buffer,
and any tick with RMB down skipped spells; (W/R/Q hop) 'blocked' test compared two pure nodes after the move → always true → Phase 11 on the first dash frame;
(move) no input until RMB released (dummy-cast branch dead-ended the tick), accel 4000 / brake 4000 / friction 8, CMC ticked before the actor, 80 cm deadzone.
FIX: EventGraph regenerated from `scripts/ue_gen_kitchampion_dsl.py` (→ `scripts/bp_kitchampion_dec07.dsl.txt`, now the source of truth): Q casts at Phase 0 off
cooldown, cancels an attack windup, 0.35 s press buffer; attack/fidget/spawn on world time, not Delay; dashes pre-clamp by sphere trace then move straight,
`WDiveRange` 550; RMB press OR held re-issues the move every tick; CMC accel/brake 100000, friction 100, yaw 1500 deg/s, same-frame input. SELF-TEST `DebugScript`
(CDO int, 0 = off): move 5.75 cm on the command frame at 345 cm/s; Q hop 120 cm idle / in attack windup / buffered through landing lockout; W dive 500.0 cm
(climb 0.333 + fall 0.317 s); R 750.0 cm; wall dive stops 46 cm short, no clipping. PM re-checked: asset saved, DebugScript 0, CDO values, DBG lines in the editor
log, clean PIE (review/ue_pie_dec08_fixes.png). UNVERIFIED: real-mouse hold, right-click on a dummy, turn look at 1500 deg/s, attacks now face the target.
Rollback: /Game/KitArena/Backup/BP_KitChampion_pre_dec07. One stall mid-pass (PC slept 00:13–04:30); resumed via SendMessage, nothing lost.

## 2026-12-07 — Session 3 kickoff: project copy + AnimBP skeleton repair (PM)
Editor now runs `Unreal Projects/MobaArena 5.8` — a copy Unreal made on open (original uproject EngineAssociation was a GUID that no longer resolved;
copy has "5.8"; content identical to 2026-11-09). WORKING PROJECT = `MobaArena 5.8`; old `MobaArena` kept untouched as backup. After the restart
ABP_KitChampion failed to compile ("skeleton asset ... is missing": TargetSkeleton was never set, MCP cannot set it) → Kit frozen in bind pose in PIE.
Fix: `scripts/ue_fix_abp_skeleton.py` run by yolowen in the editor console (`py "<path>"`): target_skeleton set, ABP + BP_KitChampion compiled + saved.
PIE verified: idle plays, dummies + HUD present (review/ue_pie_dec07_fixed.png). yolowen's play-test of passes A–D still pending.

## 2026-11-09 — Unreal pass D: 9 ability clips imported + hooked, clip-switch blending live (Unreal Agent)
Imported via temp-folder recipe (existing 12 untouched; 21 anims in /Game/KitChampion/): tailflip 0.467 s, climb 0.333, dive 0.3, slam 0.5, brace 0.3, dash 0.4,
cast 0.4, cast_air 0.4, hit 0.3. Blending: /Game/KitChampion/ABP_KitChampion (AnimGraph = Slot 'DefaultSlot' → Output) set as the mesh AnimClass; all 30 clip
calls are PlaySlotAnimationAsDynamicMontage(.., 'DefaultSlot', blend 0.12/0.12, LoopCount 9999 loops / 1 one-shots); 0 PlayAnimation left. Walk rate via
Montage_SetPlayRate(WalkMontage, speed/345). NextClip 3 = 'rest' (fly/walk/idle by state) re-arms after every one-shot. Keys: Q tailflip; W dive climb → dive loop
→ slam → fly; R brace → dash loop → fly (recast = dash only); E cast / cast_air non-rooting; attack, takeoff/land unchanged; hit imported only. ABP TargetSkeleton
not settable over MCP (runs fine; yolowen sets it if a warning appears). All assets saved; only NewMap dirty (yolowen Ctrl+S). PIE clean, review/ue_clips4.png.
Blend/hits/dash-stop not verifiable without keys → YOLOWEN TEST. Gotchas → UNREAL.md.

## 2026-11-09 — Unreal pass C: dash wall-stop, hittable dummies, real hits, targeting, dummy HP bars (Unreal Agent)
yolowen: 'model keeps trying to clip into a wall if you W/R into it'. Dashes now pre-clamp DashTarget with a 45 cm sphere sweep (Camera channel, −50 cm) and move
with SetActorLocation sweep=true; a short step = arrival (Phase 11: W slam / Q cone / reset). Capsule ignores Pawn during a dash (passes dummies, stops at walls).
Limit: stop-at-walls only, no terrain crossing / open-ground search, no lane clamp. BP_KitDummy (Actor, capsule r45 h90, cylinder + M_Dummy tint grey/yellow stun/
white flash): HP 1000, Armor 40, MR 32, regen 25 %/s after 5 s, knock-up parabola +150 over 0.75 s, dead → hidden 5 s → respawn; TakeHit(Amount,bMagic,Knockup,Stun).
Dummy_1/2/3 at (450,130)/(560,0)/(450,−130) z 122 replace Ref_Minion_1-3 (LEVEL UNSAVED → yolowen Ctrl+S). Hits (KIT.md rank 1, AD 122): attack 150/250 cm 90° →
122 phys (+14 magic flying); Q 118 / 177 sweetspot, stacks only on hit; W slam r200 → 122 + knock-up; R per-tick capsule contact once per DashId → 210 + stun 0.25;
E 88 magic each + heal 20 %. Flying attack delays ÷1.6. Right-click dummy = TargetDummy auto-attack every 1.47 s (0.92 flying). HUD: dummy HP bars + rising damage
numbers (orange phys / violet magic). PIE clean (review/ue_dummies.png). Not verifiable over MCP: hits, knock-up, stun, dash stop. Gotchas → UNREAL.md.

## 2026-11-09 — Animation pass 4: ability clips (Animator) + GAME export (PM)
9 clips on KitChampionRig, in place, timed to the BP phase machine: tailflip 15 f (impact f8 = 0.233 s, 360° body spin + tail arc, squash/stretch), climb 11 f
(two hard beats, ends on dive f1), dive 10 f LOOP (wings swept 52°, nose down), slam 16 f (hips −0.30 m squash, wings mantle, hold f5–7, back to fly), brace 10 f
(crouch, wings back, hop into dash), dash 13 f LOOP (arrow: +10 % stretch, wings pinned 62°), cast 13 f + cast_air 13 f (release f4–5, wings snap forward),
hit 10 f. Continuity 0.0 at every seam, paws ≥ 0.02 on grounded frames. Sheet review/anim4_pass.png (+json). PM review: slam/dash/cast read clearly from 56°;
Q reads as a pirouette (Animator: a true front-flip needs root motion — revisit when the UE hop carries it). Rig flags: fore legs near-straight at rest limit
talons-forward/crouch; slam mantle sinks one forewing vertex 17 cm into the shoulder shingles (hidden); hindwing root inside shoulder in every pose (pre-existing).
Backup kit_champion_lowpoly_pre_anim4.blend. EXPORT: CLIPS += 9, export/game/kit_champion_game.fbx 5.6 MB, 21 actions, 32 bones, bind dev 0.0, 11,606 tris;
previous FBX kept as kit_champion_game_pre_anim4.fbx. NEXT: Unreal pass D (import 9 clips, hook to phases, clip blending) after pass C dummies lands.

## 2026-11-09 — Kit port pass A+B: flight state machine + real W/R/Q/E in BP_KitChampion (Unreal Agent)
Per docs/KIT.md. Passive: attacks (+1 at 0.3 s, not while flying) → 4 FlyStacks → flight 4 s (takeoff → fly loop, MaxWalkSpeed ×1.1, mesh hover +60 cm interp);
flight end → land → idle, WCharges 0. W: first cast CD 14 → flight 3 s + 1 charge, no move; recast with charge → dive: cursor ≤550 cm, 0.32 s climb (+150), dash
min(1500, d/0.28), slam DebugSphere r200 + text, 0.2 s lockout. R: CD 90, 0.3 s brace (takeoff if grounded) → 750 cm line dash at 1900 (DebugLine 140), grants
flight 6 s + 2 charges + 6 s recast (same dash, no CD). Q: CD 7, 120 cm hop over 0.225 s → DebugCone 80°/325 + 1 stack. E: 50 energy, 0.6 s lockout, DebugCone
50°/520, castable flying. Resource = Energy 200, +10/s, +10/+20 per attack. Timed phases use world time (vars Phase/PhaseUntil/DashKind/DashTarget/DashSpeed/
NextClip/ClipUntil/FlightReq/MeshZ/BaseSpeed). HUD: gold Energy bar, passive readout 'Stacks n/4' / 'FLYING n s', E greys <50. PM read back the whole graph:
gates/phases consistent. NOT yet: damage/knock-up/stun/heal/AS+range bonus (no targets), dive ground search, R lane clamp, Q vertical arc. PIE clean, All Saved,
review/ue_kit_port.png. Gotchas → UNREAL.md. NEXT: yolowen test → pass C hittable dummies with HP bars → clip blending.

## 2026-11-09 — Kit audit: Unreal spells were placeholders, real kit restored as the target (PM)
yolowen: 'kit-text-to-gameplay is still bugged'. Read BP_KitChampion EventGraph: W = LaunchCharacter 1400 toward cursor 0.5 s on fly clip; R = takeoff/fly 2 s/land in
place, no movement; Q = vertical hop; E = 3 BP_KitProjectile fan; no passive. Original kit (Kit Arena 3D artifact EwuiJvjJDVZaCWGfDd8PCP): passive Flying stacks, Q hop +
cone sweetspot, W fly-then-dive knock-up, E energy cone + heal, R brace + line dash + stun + recast. Cause: 'Placeholder gameplay' option + kit text never in docs/ +
PM locked 'liked W/R' into BRIEF. Fixed docs: docs/KIT.md (full kit + porting order), BRIEF corrected, ROADMAP. yolowen: 'full speed ahead' → Unreal pass A (flight state).

## 2026-11-09 — Run rebuilt as a leaping bound (Animator) + export (PM)
yolowen: bound took too many steps for the distance → `walk` rebuilt: 30 f period (1.0 s), NOMINAL 575 cm/s at scale 1.0 (1.0× in UE at 345 / mesh 0.6), stride 5.75 m,
one bound per cycle, airborne 74 %, hips −0.20 gather → +0.40 apex → −0.12 catch, hips scale +8 %/−3 % at apex, wings half-spread at the apex, head counter-rotates
3.5 f ahead, tail lags 6–8 f, Catmull-Rom curves, IK-planted feet (slide ≤ 1.7 mm/f). Backup `kit_champion_lowpoly_pre_anim3.blend`; sheet review/anim3_pass.png.
PM accepted; re-exported export/game/kit_champion_game.fbx (3.83 MB, 12 actions, bind dev 0). Open: frame 1 has hind legs ~0.4 m up → idle→walk hop without a
UE blend; fore legs tuck tight under the chest (may read cramped top-down). UNREAL SWAP DONE: new SK_KitChampion_Anim_walk (1.0 s) via Import2 temp folder, walk
PlayAnimation pin re-set, PlayRate = speed/345; PIE clean (review/ue_run_swap.png). Blend plan (Unreal Agent): one-node AnimBP (DefaultSlot → Output) + replace
PlayAnimation with PlaySlotAnimationAsDynamicMontage(blend 0.12 s) — next UE pass after yolowen's test.

## 2026-11-09 — W/R regression fixed in BP_KitChampion (Unreal Agent)
Root cause: left-click attack set the shared `bCasting` for 0.67 s and W/R were gated on it → constant clicking swallowed W/R presses; the attack's trailing idle
PlayAnimation could land after a cast started; Q/E had no cast gate and fired mid-W/R. Fix: `bAttacking` owns the attack clip, `bCasting` owns spawn/W/R/fidget,
`busy` = casting|recalling|attacking gates Tick idle/walk, Q, E, attack, recall, fidget; W/R cancel an attack on fire and set PlayRate 1; attack delays are
RetriggerableDelay with a bAttacking check before unlocking. Compiled, saved; PIE clean (review/ue_wr_fix.png). yolowen to confirm W/R by hand. Gotcha → UNREAL.md.

## 2026-11-08 — Unreal: clip set 2 re-imported + spawn/attack/fidget/recall hookups (Unreal Agent)
`import_file` refuses an existing name → imported to /Game/KitChampion/Import2/ on the existing skeleton, old 8 anims deleted, 12 new `SK_KitChampion_Anim_*` moved
into /Game/KitChampion/, temp SK deleted (33 bones, slots intact, lengths match check.json, legacy FbxFactory). Hips SCALE tracks: unverifiable over MCP — yolowen judges
takeoff/spawn squash by eye. `BP_KitChampion` graph rewritten (deleted anims nulled PlayAnimation pins): walk PlayRate = speed/270, spawn clip on BeginPlay (1.3 s lock),
LMB attack facing the cursor (0.3 s lock, 0.67 s), idle2 after 10 s idle, B recall 8 s → teleport to (−200,0,140), cancels on input. PIE: Spawn + Fidget logged, no script
errors (review/ue_anim2_pass.png). YOLOWEN'S TEST: hookups mostly good, animations janky, W + R broken (regression) → first item next session. Open: Q/E don't
cancel an in-flight attack, empty UI/WBP_KitHUD. Session closed 2 am; UE assets + NewMap + Blender file all saved, PIE stopped.

## 2026-11-08 — Animation pass 2: deeper locomotion/flight + attack, recall, spawn, idle2 (Animator)
Backup `kit_champion_lowpoly_pre_anim2.blend`; builders `scripts/anim_lib.py` (pass 1 kept as `anim_lib_pass1.py`). Clips @30 fps in place: idle 120 f (breath/scan/
wing settle), idle2 75 f NEW (head shake → wing stretch → preen), walk 15 f = flutter-bound, IK-planted, NOMINAL 4.5 m/s at scale 1.0 (UE play-rate = speed/4.5),
fly 30 f (beat + glide, body squash), takeoff 36 f (crouch −0.20 → overshoot +0.44), land 30 f (impact −0.14, splay, flare), attack 21 f NEW (hit f10 = 0.30 s),
recall 240 f NEW (unfurl, rise +0.5 m, loopable hold f60–240), spawn 40 f NEW (3 m drop). Squash/stretch = translation/rotation + hips-only scale ≤ ±7 % while
airborne; FBX scale round-trip PASSED in Blender (UE import of scale tracks unverified). Sheet review/anim2_pass.png. PM: bound/takeoff/land/recall read well;
attack too shallow → FIXED (hips lunge −0.35 m, beak jab, wing half-flare f7–13, hit f10 kept); fly down-stroke capped −26° (tips 0.21 m above paws).
PM ACCEPTED. GAME EXPORT run by the PM: export/game/kit_champion_game.fbx 3.79 MB, 12 actions, 33 UE bones, 11,606 tris, bind-pose dev 0, textures unchanged.

## 2026-11-08 — Q/W/E/R placeholder spells + League-style HUD + scroll zoom (Unreal Agent)
`BP_KitChampion` event graph rewritten: vars HP/MaxHP 650, Mana/MaxMana 400 (+6/s), Level, CdQ/W/E/R, ZoomTarget; keys read with WasInputKeyJustPressed on Tick
(no Input settings). Q hop z450 (8 s/50), W 1400 cm/s dash to cursor on the fly clip 0.5 s (14 s/70), E 3× `BP_KitProjectile` fan ±20° (10 s/60), R takeoff→fly 2 s→land
(90 s/100); scroll ±125 on ZoomTarget 1000–2250, FInterpTo 8. HUD = `BP_KitHUD` (AHUD DrawRect/DrawText; MCP has no widget-tree tools, empty `UI/WBP_KitHUD` left behind)
set on BP_KitGameMode: portrait, HP/mana bars + numbers, QWER slots with cooldown shade/seconds, D/F/B. PIE: HUD draws live 650/400, no script errors (review/ue_hud_pass.png).
NOT verified over MCP (needs yolowen's keys): spells, cooldown overlay, zoom. Open: HUD text tiny, flat colours; rename NewMap → L_KitArena; delete empty WBP_KitHUD.

## 2026-11-08 — Champion scale LOCKED 0.6 + size references in the lane + camera signed off (PM as Unreal Agent)
The lane arena was saved as `/Game/KitArena/NewMap` (game-mode override set, 13 arena cubes); `L_TestArena` is an EMPTY template level — work in NewMap
until yolowen renames it. `BP_KitChampion` CDO: CharacterMesh0 RelativeScale3D 0.4 → 0.5 (≈1.27 m tall), RelativeLocation z −64, CollisionCylinder r30/h70 →
r38/h64 (SK origin is at the feet, bounds z −2.6…252.8); BP saved. Size refs (StaticMeshActors, outliner folder Arena/SizeRefs, M_Arena_Wall): Ref_Minion_1-3
0.6×0.6×1.1 m at x 450–560, Ref_Champion 0.8×0.8×1.8 m at (250,−300), Ref_Tower cylinder Ø3 m × 8 m at (950,250); lane top z=32. Screens review/ue_pie_scale05.png.
YOLOWEN: 0.5 too close to minion height → LOCKED 0.6 (≈1.53 m; scale 0.6, z −77, capsule r45 h77; review/ue_pie_scale06.png) and the League camera
SIGNED OFF as is (BRIEF). Level NOT saved (no MCP save) — yolowen Ctrl+S in NewMap; tower height (8 m) is a guess, not League-measured.

## 2026-11-03 — League camera + lane arena + champion scale trial (PM)
yolowen: demo must feel like Summoner's Rift (ref: Rumble top gameplay). Camera → pitch −56°, 2250 units, FOV 66° h (≈40° v), locked, no lag; walk
speed 345; turn 720. Arena → 10 m dirt lane between 6 m-thick 2 m jungle walls + brush blocks, grass ground, flat-colour materials. Kit at 1.0 filled a
third of the lane → TRIAL mesh scale 0.4 (capsule r30 h50); reads as a large League champion. Gotchas: location-only set_actor_transform resets scale
(floor + path collapsed to 1 m cubes once), PIE world needs restart after edits. Screens review/ue_pie_league_cam3.png. Open: yolowen to confirm scale
(0.4 vs ~0.5) and camera; walk cycle now slides at 345 cm/s with 0.4 scale (Animator: stride/play-rate); level still unsaved.

## 2026-11-03 — Playable prototype in MobaArena (PM as Unreal Agent)
`/Game/KitArena/`: `BP_KitChampion` (Character: SK mesh, capsule, CharacterMovement 500 cm/s orient-to-movement, SpringArm pitch −56 / 2000 cm absolute
+ camera FOV 55; event graph via Blueprint DSL: right-mouse-held → cursor hit → steer with AddMovementInput, speed-driven idle/walk PlayAnimation),
`BP_KitPlayerController` (cursor on), `BP_KitGameMode` (pawn + PC), World Settings override, 60×60 m cube arena (4 walls, 6 pillars) built in the
editor's Untitled level (MCP cannot save it → yolowen Save As). PIE verified: spawns, camera, idle, no script errors (review/ue_pie_editor.png).
Blueprint-DSL gotchas → docs/UNREAL.md. Not done: fly/takeoff/land hookup (no input yet), ability clips, level saved by yolowen.

## 2026-11-02 — Locomotion clip set + Unreal verification (Animator + PM)
Actions `idle` 120 f, `walk` 30 f, `fly` 24 f (hips +0.30 m, legs trailing), `takeoff` 36 f, `land` 30 f on `KitChampionRig` (30 fps, in place,
loops close, takeoff f36 == fly f1, land f30 == idle f1); builders `scripts/anim_lib.py`, preview `scripts/anim_preview_bg.py` → review/anim_pass.png
(+ .json metrics). PM round 1: flap axis swept forward through the ruff + legs dangling → fixed (hinge = world Y through the root, per-frame
body-intersection check 0, tips below the back line). EXPORTER BUG FOUND + FIXED (both export scripts): connected bones were scaled x100 twice
(parent tail moves child head) → every clip rotating body bones exploded in UE; now scaled from stored originals + assert. Re-imported into
MobaArena: 8 clips (`SK_KitChampion_Anim_<name>`), fly/walk verified in the viewport (review/ue_anim_pass.png). Walk is procedural (no toe-off,
short stride) — polish later. Open: shoulder-shingle stretch in fly (Blender Agent), champion scale, level unsaved.

## 2026-11-02 — Team registry: Unreal Agent role + kit-unreal-pass skill, Artist trained for UE5 (PM)
New `roles/unreal-agent.md` (UE5 technical artist / integration inside MobaArena), `docs/UNREAL.md` (toolset map, call_tool convention,
standard review camera poses, conventions, gotchas), skill `kit-unreal-pass` (.claude/skills + skills/ Cowork copy), helpers
`scripts/ue_capture_decode.py` + `scripts/ue_sheet.py` (self-tested). `roles/artist.md` gained a "Working in Unreal" section (texture
round-trip, material-instance tuning, judge from the MOBA capture). Registered in roles/pm.md, kit-champion-pm skill, HANDOFF §2, README.

## 2026-11-02 — GAME export + first Unreal import (PM + Blender Agent)
`scripts/export_game_fbx_bg.py` (background, re-runnable) → `export/game/kit_champion_game.fbx` 1.06 MB cm, 33 bones (armature node = `root`;
UE 5.8 Interchange keeps the null), 3 skinned meshes (wing plates baked + skinned to wingF/H bones), 3 NLA clips @30 fps, 3 PNGs from packed
pixels, `check.json`. Source fixes: `GAME_Kit_premantle` mesh deleted; 152 mantle-shingle verts had NO weights → copied from nearest skin (L/R symmetric).
Imported over Unreal MCP into MobaArena `/Game/KitChampion/` (SK_KitChampion 11,606 tris / 8,864 verts, skeleton, 3 anims, 3 textures, hand-built
M_Kit_Body/Wing/Cards), placed in the open level, 2.55 m tall. Sheet review/ue_import_pass.png (UE ¾, close ¾, MOBA). Level is unsaved (`/Temp/Untitled_1`).

## 2026-11-03 — GAME mantle-top simplification: geometric shingles (Blender Agent)
Backup `kit_champion_lowpoly_prementle.blend` (+ in-file mesh `GAME_Kit_premantle`), `lowpoly/T_Kit_Game_Albedo_paint3.png`, `..._prepaint_premantle.png`. `scripts/mantle_lib.py` (`rebuild(gk)`):
top locks 6/7 (+mirrors) removed, top zigzags softened (masked Laplacian, 20% kept), 4 conformed draped feather shingles/side fanning from the collar + 4-piece spine crest
(face lock 101–104 / 1101–1104 / 151–154, attrs sh_s/sh_t/sh_b), hidden body faces under them deleted; weights = nearest skin, smoothed, mirrored. GAME_Kit 11,208 tris (was 11,302).
UVs: L+crest strips packed at 0.5× density, R shares mirrored L islands. Re-bake + `mantle_prepaint_bg.py` (changed faces only) + paint 6b = one feather per shingle from (s,t), merged
into pass 3 (`lowpoly/paint_seeds_pass3.npz`). Yaw/crouch/folded clear of wings. Sheet review/mantle_pass.png.

## 2026-11-02 — GAME painted feathers round 3: MOBA top-down (Artist)
Rollback `lowpoly/T_Kit_Game_Albedo_paint2.png`. `scripts/paint_feathers.py` section 6b: up-facing back/mantle (NZ>0.25, Y −0.74…1.05) gets 20 designed mirrored
shingles (L 42 cm, 6 rows × 2 staggered per side, ray-snapped) + 12-feather spine crest; crisp lilac shadow bands, base desaturated to white, aurora rims the
trailing outlines. Aurora everywhere now uses the FeatherCard `au_ramp` stops/mapping (per-feather 3D noise stands in for au_noise). Locks: counter-shaded vs LD_key
(lock normal = outward from body), crisp quill, fewer chevrons/edge darks. Deleted orphan `T_Kit_Game_Albedo.001` (M_Game_Body.001 already purged). Sheet review/paint3_pass.png.

## 2026-11-02 — GAME painted feathers, texture only (Artist)
Backups `kit_champion_lowpoly_prepaint.blend`, `lowpoly/T_Kit_Game_Albedo_prepaint.png`. `scripts/paint_feathers.py` (background Blender, ~1 min, re-runnable from the
prepaint PNG) repaints `T_Kit_Game_Albedo` (2048², packed + lowpoly/T_Kit_Game_Albedo.png). Pattern is defined in 3D (own UV rasterizer → per-texel rest pos/normal), so it is
seamless: mirrored Poisson feather seeds, upstream feather wins, cool lilac shadow under tip edges, warm tip highlight, aurora tips on hero zones. Scales: big 19 cm
mane/ruff/mantle/lower shoulder/spine; med 12 cm chest/lower chest/flanks; small 6.5 cm belly/legs/abdomen/head-back; fur strokes on paws; 38 locks = one bold feather each.
Base = prepaint low-passed in a 3D voxel grid (blotches/speckles/seams gone), hero base desaturated so aurora sits on tips; body mean value kept. Face/eyes/beak/pads/talons/antennae/tuft unchanged. Sheet review/paint_pass.png.

## 2026-11-02 — GAME pass 2c: front silhouette (V-taper + modelled feather locks) (Blender Agent)
Backup `kit_champion_lowpoly_pass2b.blend`. Torso V-tapered in place (`scripts/lowpoly2c_lib.py` `vtaper`, params text `lp2c_params`, rollback
`lowpoly/kit_pre_2c.npy`): scapular bulge, lower chest narrowed to a keel, armpit arches lifted, elbow bulges/outer contour pulled in (0.77 top → 0.59).
38 conformed feather-lock shells (19/side mirrored, face attr `lock`): 5+2 mantle, 5 lower-shoulder/elbow, 5 ruff, 2 flank; 20 tris each, part 0,
weights = ½ nearest skin + ½ root, exact L/R. GAME_Kit 11,302 tris (total ≈11.7k). Old UVs bit-identical, lock islands placed in free atlas space
(0.6× density); full re-bake + Artist layers. Crouch/yaw/folded OK, rest restored. Sheet review/lowpoly2c_pass.png.

## 2026-11-02 — GAME geometry pass 2: head, symmetric body, legs, paws, re-bake (Blender Agent)
Backup `kit_champion_lowpoly_pass1.blend`. `GAME_Kit` rebuilt from work objects (collection `GAME_WORK`, hidden): head = 12x12 equal-angle cube-sphere
with eye-socket/lid/cere loops + facial-disc rim loop (`scripts/lowpoly2_head.py`; shape LOCKED by yolowen, refs/yolowen_liked_face_shape_2026-11-02.png),
loft beak, eyeball caps; body = half+mirror (exactly symmetric topology + weights), Taubin-relaxed skin, designed elliptical legs (hock/heel), mirrored
bold locks only on mane/ruff/mantle/crest (`scripts/lowpoly2_lib.py`); 4 built paws (toes, knuckles, toe/metacarpal/carpal pads, talons from toe tips).
10,542 tris (+wings/cards = 10,940). New UVs, re-bake `scripts/bake_lowpoly2_bg.py` + Artist layers `lowpoly/layer_*.png`. Sheets review/lowpoly2_pass.png, lowpoly2_deform.png.
2b (PM): torso rounded in place (per-slice ellipse pull + lower-chest taper + front profile 0.60→0.74, `round_torso`, params text `lp2b_params`,
rollback `lowpoly/kit_pre_2b.npy`), hock +2 cm knee/heel by shape; UVs kept, re-baked albedo + layers. Sheet review/lowpoly2b_pass.png.

## 2026-11-02 — LoL-budget GAME model, separate file (Blender Agent)
NEW FILE `kit_champion_lowpoly.blend` (main file untouched). Collection `GAME`: `GAME_Kit` (body QuadriFlow + forefront subdiv, envelope-displaced
over the card volume, feather-lock zigzags as vertex tips; decimated head/eyes/lids/beak/stems/tuft; talons) 10.2k tris, one atlas
`T_Kit_Game_Albedo` 2048² baked from EXPORT (colour x AO x top light x root-tip, `scripts/bake_lowpoly_bg.py`); 4 polar wing plates 380 tris
(`WingTexB` UVs); `GAME_Cards` 9 alpha impostor cards (plume, antennae, `T_Kit_Game_Cards` 1024²). Total 10.6k vs 1.74 M. Skinned to
`KitChampionRig` (crest_L/R now deform), max 4 inf. Helpers `scripts/lowpoly_lib.py`; sources hidden in this file. Sheet review/lowpoly_pass.png.

## 2026-11-01 — procedural sculpt TEST, separate file (Blender Agent)
TEST ONLY in `kit_champion_sculpt_test.blend` (main file untouched). Collection `SCULPT_TEST`: voxel shells offset per vgroup, feather
plates / hero locks / polar owl-disc rows displaced by numpy (`scripts/sculpt_test_lib.py`), card colours → vertex `Col` + cavity.
`SC_*High` 1.48 M tris, `SC_*Game` (decimate) 72 k, `SC_*Low` 27 k + baked normal/colour maps (packed). Static, unskinned, at rest;
sculpt objects hidden (eye + render off) for inspection. vs cards 1.55 M (head+body+cards). Sheet review/sculpt_test.png.

## 2026-10-31 — UE5 export pass (Technical Artist)
Backup `kit_champion_pre_export.blend`. New re-runnable `scripts/build_export.py` builds collection `EXPORT` (hidden): rig copy `Armature`
(+`root` bone), 14 skinned `EXP_*` meshes, cards realized ONCE at rest (render-level surface = approved layout) and skinned by root weights →
no popping (body cards 13,134 in every pose vs source 13,134→13,098). Colour baked to vertex colour `Col`; grooms `export/*.abc`; FBX via
`scripts/export_fbx_bg.py` (background Blender, cm, re-import + anim check OK). 1.74 M tris (head cards 1.1 M). Housekeeping: rollback attrs,
`ruff_c`, `*_old` meshes/curves, WingTex/WingTexA/WingTexB_old, ring_ramp, Collar, KitBody_old, HeadB/C removed. Sheet review/export_pass.png.

## 2026-10-31 — polish 2: wing mirror, plume, crest, curtains, weights, beak (Blender Agent)
Backup `kit_champion_pre_polish2.blend`. R wings rebuilt as true X-mirrors of L (old meshes `wing*_R_moth_old`, bones in text
`pre_polish2_wingR`); R fold keys = mirrored L; folded roof flattened (fore 22°, hind 27° from horizontal, front +0.08) so MOBA
shows two bands (old actions `*_old`). `WingTexB` regenerated (irregular curtains; old `WingTexB_old`). TailPlume re-groomed in
clumps (`TailPlume_old`), pinker ramp. New `SpineCrest` scatter (vgroup `fx_crest`). `FeatherScatterMasked` now tags `is_card`.
Neck/shoulder/elbow weights reworked (orig in text `pre_polish2_weights`). Beak base/tip widened (`pre_polish2`).
Follow-up (yolowen): roof now fore 35° / hind 40°, forewing +0.04 z; `WingTexB` re-made crisp on dark violet/indigo ground
(`scripts/wingtexB_gen.py`); `Wing` mat translucency 0.28, sheen 0.25, coat 0.05 (old values in mat props `pre_polish2b/c`).
0 plate/body/card intersections, crest 15 cm clear. Sheet review/polish2_pass.png.

## 2026-10-31 — wing fold rig (Animator)
Backup `kit_champion_pre_wingfold.blend`. New plate bones `wingF_L/R`, `wingH_L/R` (children of `wing_L/R`, non-deform);
wing fans re-parented with no movement (rest is pixel-identical). Actions (fake user): `pose_wings_spread`, `pose_wings_folded`,
`test_wing_fold` (frames 1→19, scene fps now 30); fold params in text `wing_fold_params`. Folded = tented roof, 0 plate/body
intersections outside the embedded roots. Sheet review/wingfold_pass.png. Open: from MOBA the far forewing reads edge-on.

## 2026-10-31 — target moves to Unreal Engine 5 (yolowen)
PM reviewed rig_pass: deforms cleanly in all 5 poses. yolowen: the champion will ship into a new UE5 arena he is building;
the GLB/three.js limits are retired (BRIEF updated, ROADMAP rewritten). Next: export prep — rest-pose cards (no popping),
fur/plume as UE grooms or cards, test FBX into UE5.

## 2026-10-31 — rig + skin pass (Animator)
Backup `kit_champion_pre_rig.blend`; old rest pose in text `pre_rig_bones`. Re-seated hips/spine/chest (body centre), hind
legs (were fully outside the mesh), tail chain (tail_4 now runs into TailTuft); new `neck_1`/`neck_2` (S-curve), head bone
moved up to skull base. HeadA, wings, TailTuft, talons bone-parented; antennae on `crest_L/R`. KitBody: Armature mod first,
auto weights + masked cleanup; vgroups `head`/`spine` renamed `fx_head`/`fx_spine`. Rest = pixel-identical. Sheet review/rig_pass.png.

## 2026-10-31 — BODY LOCKED (yolowen)
yolowen locked body + colour as of review/cleanup_pass.png. Deferred polish: plume paddle, spine line under wings, wing
curtain regularity. Next: Animator — neck bones, skinning (new raptor beak, lids, TailPlume, antennae), clip re-check.

## 2026-10-31 — cleanup + feather emphasis + raptor beak (Blender Agent)
Backup `kit_champion_pre_cleanup.blend`. 6 abdomen ring bands in `BodyColC` (orig `pre_cleanup_col`) + 0.018 constrictions
(`pre_cleanup`). Plume = curve strands `TailPlume` (`Fur2_Plume` intercept ramp), cards only at base. Belly fleck/shoulder
clump: stray + stacked cards (scatters land on earlier cards) → `FeatherScatterMaskedBody` (skips cards). New `Spine`,
`ShoulderLow`, `WingRoot` scatters; ThighFeathers quieted. Beak mesh `HeadA_beak_raptor` (old `HeadA_beak_hook` kept).
PM: raptor beak reads in ¾/side; shoulder mantle + wing-root collar read; hindquarters lean; rings read from MOBA.
Open: plume reads as a smooth paddle/brush (not fluffy); spine line hidden by wings from MOBA; shoulder clump unverified.

## 2026-10-31 — finish + body side-profile rebuild (Blender Agent)
Plume: new node group `FeatherScatterGrad` (size × vgroup `plume_size`), tip lengthened; antennae re-profiled into a low
back-swept arc (rollback `pre_finish`). Body: backup `kit_champion_pre_rebuild.blend`, rollback `pre_rebuild` (+stages
`rb_stage1..3`); thorax +0.2 rear stretch +0.15 upper extension, waist pinch at y≈0.48, hips/thigh narrowed; rig, wings
(+0.204), hind talons/TailTuft (+0.2) moved. Sheets: review/finish_pass.png, review/rebuild_pass.png.
PM: waist + longer thorax now read in side view, hip lump much reduced — accepted. Antennae read as insect feelers
(no longer ears) — accepted. Plume tip still an onion/bud. Abdomen rings faint; dark card clump at shoulder crease.

## 2026-10-31 — polish 2d round 2 (Blender Agent)
Brow overhang −30%; new `brow` vgroup + `Brow` radial masked scatter (5000/0.08/0.015) — unibrow gone, face signed off
by PM. Antennae raised to z≈2.29: still read as small upright ear tufts from the front. Plume 0.78 long, tapered, but
tip still bulbs (uniform 0.24 cards overshoot the thin tip) — needs a size/mask gradient toward the tip.

## 2026-10-31 — polish pass 2d (Blender Agent)
Backup `kit_champion_pre_polish.blend`; rollback `pre_polish` (HeadA, wings), `pre_polish_col` (brow BodyColC),
`pre_polish_mw`. Visor band → `disc` cards; lids rebuilt level/calm; new beak `HeadA_beak_hook` (`BeakHorn`/`BeakTip`,
old `HeadA_beak_old`); antennae laid back over crown; wings +18°/12° incidence + dome camber (front read OK); plume
1.7× wider. PM: face finally reads as a snowy owl. Open: grey spiky band above lids, antennae now too hidden,
plume tip bulbs into a rosebud.

## 2026-10-31 — wings + tail pass 2c (Blender Agent)
Backup `kit_champion_pre_wings.blend`; old meshes `wing*_old`, `TailTuft_old` (fake user). Wings rebuilt as moth fans
(`wingF/H_L/R_moth`): falcate-tip forewing, round overlapping hindwing, soft wave margin, camber; planar UV re-applied
so `WingTexB` holds. Tail tuft = spindle plume `TailTuft_plume` (0.60 long, back+up). PM: moth outline reads well
from MOBA/¾; still slivers from the front (needs dihedral); plume too thin/ragged, reads as a tail extension.

## 2026-10-31 — head pass 2b, 2 rounds (Blender Agent)
Backup `kit_champion_pre_head.blend`; rollback attr `pre_head` on HeadA, `pre_head_mw` on eyes/beak/antennae. Disc
flattened 35%, brow shelf, chin −0.09; eyes 0.88 deeper/forward; new lids `HeadA_lid_L/R`,`HeadA_lidlow_L/R`; beak 0.85
tucked; `Disc` cards cover whole face (4200/0.15/0.06); pupil ~48% of iris; antennae rebuilt `antenna_L/R_comb`
(`CombA/B`, old kept as `antenna_*_old`). PM: much closer to snowy owl; still a bald "visor" band above the brow, stern
lid/brow slant, flat wedge beak from front, antennae read as bunny ears from front. Not signed off.

## 2026-10-31 — body pass 2a (Blender Agent)
Backup `kit_champion_pre_body.blend`; rollback attr `pre_body` on KitBody. In-place deform (topology kept, colour/vgroups
intact): lower forequarter V-taper ~19% narrower, belly tucked 0.10–0.16, waist pinch 10%; forelegs taper 0.75× at
wrist, elbow point, carpal pad. leg_FL/FR bones re-seated on the joints. PM: front no longer a sphere (now broad
shoulders, gorilla-ish); side still a slab + thigh lump — moth plan only partly there. Belly-midline dark fleck (Artist).

## 2026-10-31 — colour pass 3: aurora wings (Artist)
yolowen picked wing B. `WingTexB` rebuilt procedurally (polar from root): ~3 green/teal curtains per wing on dusky
violet→indigo ground, magenta fringe, pink rims (stronger on hindwings), white root, veins 12%. `WingVariant`=1 default.
PM: reads as aurora from MOBA; curtains too regular (pinwheel spokes) — loosen at texture-bake stage.

## 2026-10-31 — colour pass 2: aurora + snowy eyes (Artist)
yolowen redirect: snowy-owl eyes, no eye-mask, aurora theme. Eye `snow_ramp` (yellow iris, black pupil, lid rim, sheen
cut). `BodyColC`: white head/body, aurora stream face→mane→chest. Card tips `au_ramp` green(head)→pink(tail), Tip 1.0
on Ruff/Mane/TailTuft/antennae. Wings A (`WingTexA`, 1–2 eyespots) / B (`WingTexB`, bands+veins), switch `WingVariant`.
PM: colour now reads; eyes cartoonish (flat discs, needs lid/brow shape); A's eyespots read as googly eyes.

## 2026-10-31 — first colour pass (Artist)
`BodyColC` repainted: cream back/flanks → near-white underside; eye-mask band + chin horseshoe dark (0.17/0.14/0.18);
disc rim grey-lilac. Cards inherit body colour; new `Tip` socket (Socket_8) → lilac tips on Ruff_a/b 0.85, Mane 0.7.
Far-wing black fixed (Wing: 40% Translucent BSDF). Eye sclera darkened (rollback `pre_colour_sclera` on `Eye`) —
taste call NOT yet approved by yolowen. PM: colour too timid to read; torso/forequarter still plush — silhouette problem.

## 2026-10-30 — scanning head pose + disc rim
HeadA rotation (+5° pitch, −10° yaw), antennae re-parented to HeadA. New `disc_rim` vgroup + `DiscRim` modifier
(radial masked, density 4500, size 0.143). Brow shelf +0.035. Renders: bruiser_pass_moba/body34. yolowen: head must
read as scanning, never posed to camera.

## 2026-10-30 — stance + chest
Forelegs inward 0.06 (+0.02 at paw), `leg_FL/FR` bone chains moved to match. Sternum keel +0.03, pectoral concavity,
chest coat split into `ChestCoat_L/R` (diverging flow). Added MOBA 55° camera render; face nearly invisible from it.

## 2026-10-30 — bruiser forefront (two rounds)
First round overshot (pinecone ruff, bear forelegs) — rejected by PM. Final: forelegs ×1.12/1.08, scapular mass,
pectoral shelf 0.04, open-front ruff `Ruff_a/b` (sizes 0.18/0.22), mane lift 0.25, antenna plumes fixed
(`antenna.Feathers` flow along shaft), Crown 0.4. Sternum fold removed. Rollback attr `pre_bruiser` on KitBody.

## 2026-10-30 — facial disc pass
`disc` vgroup, fur restricted to behind the disc, `HeadA.Disc` radial masked cards (density 6500, size 0.11,
narrow 55%, size gradient), cere mound, beak sunk 0.03. Eye-mask horseshoe kept bare for paint (yolowen).
BodyCoat densified 900 / size 0.075 / lift 0.02; MaskEdge clamp added to masked scatter groups.

## 2026-10-29 and earlier
Lookdev → moth direction → feather/fur blend → face A/B/C → real mesh + wings → neck rebuild (S-curve, 1.5×) →
sculpted Head A chosen and fitted. Archive renders in renders/archive/<pass>/.
