# HADAL_KIT5 - his half, then the jelly's half (APPROVED by yolowen "Build it", 2026-12-25; IN THE GAME as a rough version; reshaped 2026-12-29 after yolowen's first long match and APPROVED by yolowen the same day: "I'll go ahead and approve the kit. I don't need to play a full match out". yolowen has not played a full match with the reshaped numbers)

Source of truth for Hadal's gameplay. Replaces the kits in `HADAL.md`, `HADAL_DEPTH.md` and `HADAL_KIT4.md`. Numbers live in `web/src/champions/hadal/data.js`, tests in `web/test/hadal.test.js`.
Decided while building: Bright Sand and Undertow both reach 280 (one faint circle round the jelly, shown only while W or E waits); the jelly's halves hurt minions 30 % more; Implosion is possible from the second beat on (about a second in), so a double press cannot waste the ultimate; a light that goes out in mid-swell cancels what was coming.
Signs that a press waits: the leaves on the jelly's bell fill with light (yolowen, 2026-12-30: "when it has a cast ready, it can light up. Visual clarity for when the Jelly is ready to receive a command is crucial."); the key takes the jelly's name, turns violet, a bar runs down; the letter floats over the jelly; one mark a key under his health bar. A little jelly over an enemy: one half has struck, of black sand if it was his, a dim ember if it was the jelly's; the other half wakes it and it swims home to him (yolowen, 2026-12-30: "3, the little jelly").
Still rough: his commands have no gesture yet, `stab` is the clip of the first kit, effects are simple, no sounds.

## What yolowen said (2026-12-29, after a match of almost 40 minutes with the two-part kit)
"Okay, I've got an idea to reshape the kit. Right now, it's really starting to come together. I really like the idea of him being a combo heavy, high APM fighter. The big spells to play around right now are Q and E. I think the E cooldown could stand to be a bit shorter at max rank. With this kit shape, the W feels a little out of place as well, with not much to do. Much of his kit is played by spacing the jelly with Q and getting your damage off with Jelly E. It's genuinely more fun when you can combo your spells. A big weakness I noticed he has is a distinct lack of sustain and sticking power. [...] a lot of times the enemy would live on extremely low HP, and I couldn't end the game because he would just run away. I mean, the game is going for almost 40 minutes. I don't really mind him not having sustain on the wave, but more often than not the enemy moves too fast and does too much damage for the player to pose a threat. I think this is mostly because Hadal is underpowered, not necessarily because the enemy is too strong. I think we could make the first cast of W a lingering slow, the give our Hadal more opportunity to kite out the enemy and play into his combos."

What was done with it:
- Asked for by yolowen: W1 lies on the ground and slows (it no longer blinds; blinding is the jelly's alone, so each half has its own use); E comes back in 8 s at full rank (was 10).
- Decided by the PM for "sustain", "sticking power" and "underpowered", to be judged by yolowen in play: Both Halves heals a fixed amount (the old heal was a share of the damage after armor and shrank to almost nothing late), ignores half the armor, and hurts up to twice as much the less health the enemy has left; every spell gains more from attack damage. Only enemy champions heal him, never the wave.

## What yolowen said (2026-12-25, after test rounds against the bot)
"I ... found it was really difficult to keep up in damage. Cooldowns are too low, controlling your distance from the jelly is cumbersome and unintuitive. I think it would be cool if each skill had a two part cast, with each recast commanding the jellyfish to do something. With this in mind, each skill in itself can't be too strong. Most League champions have their primary skill on their Q. As such, I think the Q2 recast should be a reposition of the jellyfish. Q1 to do something (poke, waveclear, main trade pattern), and Q2 should allow you to recast the jellyfish. Maybe waveclear isn't super necessary on Q1 since we will be able to clear waves with the jellyfish."

Read as: his spells come back too slowly.

After the first version: "I like the shape of this. I think the recast of each spell to command the jelly should rhyme with the spell its recasting."

## Every pair rhymes
**The jelly answers with the same motion, in light instead of darkness.** Whoever knows the first press can guess the second. It rhymes, it does not copy: same gesture, same kind of effect, another place and another use.

| Key | The shared motion | Hadal, dark | The jelly, light |
|---|---|---|---|
| Q | **Thrust** | stabs forward in a line | draws itself long and thin like a lance and shoots forward in a line |
| W | **Burst** | kicks up black sand: a fan of ink that blinds | snaps open, and its heart throws a rose window of light on the ground: it blinds |
| E | **Spin** | rides a spiral current through his enemies | spins on the spot, the same way round, and the current drags enemies in |
| R | **Pressure** | brings the deep sea down on them | clenches, and the same sea snaps shut |

**The jelly's effects are light, never water** (yolowen, 2026-12-29, on the storyboard for W): "I like C for the first part of the sand toss ability. I think we should think about the jelly VFX a little differently. Remember - the jelly is supposed to be a light source for when Hadal is doing deep dives into the abyss. Having it release sea waves is a little too beachy. The jelly's VFX should reflect its sacred duty. With that said, I'd also be okay for remodeling the jellyfish at some point too." So: Hadal's W is black sand (style C). The jelly's effects show the holy lamp that lights his way down; no waves, foam or splashes in any of its spells. This goes before "the same shape" below where the two disagree: the gesture and the rhythm still rhyme. Of three directions yolowen picked "1, the rose window": its heart shines through its body and throws a stained-glass window on the ground, exactly the size of the hit. A new effect of the jelly belongs to the same lamp: ivory and crimson light, wine-red under it inside the circle only (warm light alone turns pale pink on the sunny lane).

**How often a spell is cast decides how quiet it is** (yolowen, 2026-12-29, choosing the ray for Q): "It's the least visually busy of the lot. Like you said, this is the bread and butter spell. The stain glass trail on the jelly throw is a little too much visually." So Q is one plain shape per press, without stained glass. yolowen on 2026-12-30, after playing: his first press must sit on the lance itself and linger, "dark energy surrounds his spear as he sends it out, and lingers for a moment after the strike". The PM's reading for the rest, not yet put to yolowen: stained glass stays with W; keep the basic attacks as quiet as Q, and let R be the big one.

**The circle must be readable** (yolowen, 2026-12-29, choosing the lighthouse for E): "That looks really cool and gives a clear outline of the AOE on E2." So a spell with a circle shows it as one sharp line from the first moment, exactly as big as the rule.

**R is 500 wide to each side** (yolowen, 2026-12-29: 400 was "pretty small and cramped"). yolowen asked for "a little larger"; 500 is the team's number, damage unchanged, to be judged in play.

For the looks: the jelly's move has the same rhythm and the same silhouette as his, and its effect the same shape. His is ink and crimson, its is light. For the sounds: the same sound, higher and clearer, but never a tone.

**No musical notes in any of Hadal's sounds** (yolowen, 2026-12-30, on the first listening page): "I don't really like many of these. Can we move away from the musical motifs? For basic attacks, a mixture between hollow coral and black sand could be cool. Generally, I'd like to try to keep sounds as abyssal-themed as possible, so please, NO MUSICAL NOTES!!!!!" So: no hum, bell, flute, howl, singing bowl or ringing knock, for him or for the jelly. Material: pressure, implosion, grinding stone, breaking coral, sliding black sand, muffled rumble, crackle.

## The rule
Press a key: Hadal does his half. Press it again within 4 s: the jelly does its half, from where it floats. The cooldown starts with the first press. Commanding the jelly never stops him; he can walk, and it costs nothing.

**Passive, Both Halves.** An enemy champion hit by one of his halves and then by one of the jelly's within 4 s (either order, any keys) takes extra damage, up to twice as much the less health they have left, half their armor ignored, and Hadal is healed. This is the reward for playing the two together, and where his damage comes from.

| Key | 1: Hadal | 2: the jelly |
|---|---|---|
| Q | **Lance Thrust.** Quick stab in a line, a little beyond attack range. Poke and trade | **Light Lance.** It shoots to the cursor in a straight line, stings everyone on its way and stays there. This is how it is moved |
| W | **Black Sand.** Ink that hurts, lies on the ground for 2.5 s and slows whoever wades through it, and for a second after. Only the wave itself hurts | **Bright Sand.** It swells, then bursts: hurts and blinds everyone around it. Main wave clear |
| E | **Riptide.** The spiral dash (now on Q) | **Undertow.** It spins, and the current pulls everyone close toward itself |
| R | **Crushing Depth.** He goes to the jelly with a shield, the deep sea comes down (as now) | **Implosion.** It clenches and the sea snaps shut: ends early, three quarters of the damage that was left, at once |

## The jelly
- No zones, no bonuses by distance, no circles, no colour at the screen edges.
- It stays where it was sent. More than 1200 away it swims back to his side by itself.
- Counterplay stays: four basic attacks from an enemy champion put out its light, for 8 s (was 12, because now half of every spell hangs on it). It swells before Bright Sand bursts.

## Numbers (the source is `data.js`)
| | Cooldown | His half | Jelly's half |
|---|---|---|---|
| Q | 6 to 4 s (was 8 to 6) | 55 to 155 + 90 % bonus AD, 475 long | 30 to 90 + 40 %, sent up to 800 |
| W | 12 to 8 s (was 13 to 9) | 50 to 150 + 60 %, slow 35 to 55 % while the ink lies there (2.5 s) and 1 s after leaving it | 60 to 180 + 60 %, radius 280, blind 0.7 to 1.1 s |
| E | 14 to 8 s | 45 to 145 + 60 %, dash 350 | 45 to 145 + 60 %, radius 280, pull 160 |
| R | 100 to 70 s (was 110 to 80) | as now | 75 % of what is left |
| Both Halves | | 25 + 8 per level + 50 % bonus AD, half the armor ignored, up to twice as much on the nearly dead; heals 5 + 5 per level + 35 % bonus AD | |

## Measured
2026-12-29, whole matches to the end (40 min at most), the same computer playing each champion against the Stone Guardian on Fair, 10 each (`scripts/kit6_test/long.mjs`, `sum.mjs`):

| | Won | Length | Kills : deaths | Damage per minute | Taken | Enemy nearly dead, then got away |
|---|---|---|---|---|---|---|
| Hadal, 25th | 3 | 25.5 min | 90 : 16 | 1040 | 784 | 25 of 117 |
| Hadal, 29th | 5 | 21.0 min | 115 : 6 | 1559 | 635 | 28 of 145 |
| Borea | 6 | 18.1 min | 94 : 4 | 1432 | 566 | 11 of 107 |

The hunt (`one.mjs`): the Guardian runs home with 15 % health, Hadal 250 behind it with everything ready. Caught before: 0 of 20 at levels 3, 6, 11 and 18. Now 20, 20, 20 and 10 of 20. With 30 % health it still gets away, which is right. In whole matches the share that gets away has hardly changed (21 to 19 %): the computer often has its spells on cooldown by then, so only play can tell.

2026-12-25, first round. 18 matches of 8 minutes, computer against the Stone Guardian on Fair, the same computer playing each champion:

| | Damage to the opponent per match | Taken | Kills : deaths |
|---|---|---|---|
| Hadal today | 2705 | 4409 | 34 : 34 |
| Hadal, two halves, first version | 5876 | 4458 | 67 : 19 |
| Hadal, two halves that rhyme | 5935 | 4399 | 66 : 25 |
| Borea | 5897 | 3460 | 72 : 3 |

On a target that stands still for 10 s: level 3: 543 today, 747 new, 1008 Borea. Level 6: 899, 1194, 1703. Today about 70 % of his damage at level 3 is basic attacks.
Limits: a computer is not a person. It shows that the numbers are in the right place, not that it feels good. Wave clear by the jelly at these numbers (Q2 and W2 together) is about what W and E do today; if that is too slow in play, let its halves hurt minions a third more.

## What it takes
- Rules, keys, the mark while the second press waits (on the key and on the jelly), the tests. Zones out.
- Animation: Lance Thrust (an old clip `stab` exists, made for the first kit; needs checking with the new lance and ways in and out), a small gesture for a command that plays over walking, the jelly's four moves (thrust, burst, spin, clench), each made beside his own half so they match. Riptide, Black Sand, Crushing Depth and their joins stay.
- Order: rough playable first, animation when yolowen likes how it plays.

## Where it could go wrong
- Eight things to press. The second press always does the same kind of thing (the jelly, where it is), which keeps it learnable.
- Slow, drag and blind in one combo: the enemy may feel held for long. The slow is the first number to lower.
- Q2 needs the cursor, the other three do not.
