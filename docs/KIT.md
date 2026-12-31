# KIT — Kit Champion abilities (source of truth for gameplay)
The champion is called **Borea, The Colors of the Sky** since 2026-12-23; "Kit" below is the working name.
Copied 2026-11-09 from the Kit Arena 3D artifact (Help tab "Kit as implemented" + the DEFAULTS tunables), which is where
yolowen designed and play-tested the kit. Numbers are League units (100 u = 1 m) and placeholders yolowen
tuned by feel — keep the SHAPE of each spell exactly; numbers may be retuned with yolowen. Ranks: Q/W/E 1–5, R 1–3.
Rank-up levels: Q 1/3/5/7/9, W 2/8/10/12/13, E 4/14/15/17/18, R 6/11/16.

## Base stats
HP 620 (+104/lvl). AD 62 (+3.4/lvl), items +60 bonus AD. Armor 36 (+4.5), MR 32 (+2.05). Attack speed 0.68 (+2.5 %/lvl, items +25 %).
Move speed 345. Attack range 150 (melee claw), radius 65. Resource: ENERGY 200, regen 10/s, +10 per attack landed (+20 while flying).
Basic attack: windup 0.22 s / AS, SFX: a swing before the hit, then the hit (three versions in turn); the heavy crossed attack has its own pair.

## Passive — Flying
Attacks and Q hits build Flying stacks (1 per attack, 1 for a Q wing hit, 2 for a Q pin). At 4 stacks Kit takes flight for 4 s:
hovers (wings spread, fly clip), +60 % attack speed, +100 attack range, bonus magic damage on hit (10 + 4/lvl), +10 % move speed.
Every attack that hits while flying, on anything, starts the 4 s again (yolowen 2026-12-23; before: only champions). Stacks don't build while flying. Take-off SFX when flight begins
(except from R, which has its own), landing SFX when flight ends. Takeoff/land clips carry fold↔spread.

## Q — two forms, one cooldown (yolowen 2026-12-22)
CD 7/6.5/6/5.5/5, shared. On the ground Q is MANTLE, while flying it is NOSEDIVE. The spell bar shows the form Kit has right now.

### Q on the ground — Mantle
(Replaced Tailflip 2026-12-22. Design and reasons: docs/DESIGN_Q_E.md.)
Pounce up to 250 u toward the cursor, landing at 0.225 s, over minions (yolowen 2026-12-23; before: it stopped at the first enemy touched, so in a wave Kit did not move).
An enemy champion on the way stops it: Kit lands on them. Walls block it. For 1.25 s after landing minions do not block Kit, so Kit can walk out of a tight wave.
Pinned is that champion, otherwise the enemy nearest to the landing spot that Kit touches. PIN: that enemy takes 70/105/140/175/210 (+0.8 bonus AD) physical and is rooted 0.5 s. WING SLAM, also on a miss:
every other enemy within 200 u takes 60 % of that and is slowed 35 % for 1 s. Collects every E feather within 240 u.
Flying stacks: 2 for a pin, 1 for only a wing hit. Kit is held 0.25 s after landing.
SFX: pounce on cast, slam at 0.225 s.

### Q while flying — Nosedive (was the W recast until 2026-12-22)
Dive-bomb the cursor location up to 550 u away: climb 0.32 s (hard flaps, gains height), then fall at 1500 u/s (fall never shorter
than 0.28 s), land with a slam: 80/125/170/215/260 (+0.7 bonus AD) physical to everything within 200 u, knock-up 0.75 s, 0.2 s
landing lockout (camera shake removed 2026-12-23, yolowen). Crosses terrain, lands on nearest open ground. Kit stays in flight afterwards.
Each R resets Q once: at once if Q is on cooldown, otherwise the reset is kept (a dot on the Q button) and used by the first Nosedive of
that flight. Unused, it ends with the flight. The R recast gives no second reset.
SFX: two flaps, a falling scream that ends on the landing, the crash.

## W — Updraft (was Dogfight until 2026-12-22)
CD 16/15/14/13/12. One huge wingbeat, 0.2 s after the press: everyone within 260 u takes 40/65/90/115/140 (+0.4 bonus AD) magic and is
pushed 200 u away in 0.28 s (cannot act meanwhile, walls stop it). Kit takes flight for 3 s and can move at once. In the air the beat is the same and
extends flight to at least 3 s. Q pressed right after W: the beat still goes off, then Kit dives. Clips: `updraft` from the ground, `updraft_air` while flying (push on f7 = 0.20 s, then the wings shake the dust off).
SFX: `updraft` (Deep breath, lands with the push) and `dust` (Gold dust, with the shiver 0.56 s after the press; a dive or an attack cuts it).

## Moth Dust (W and R)
Glittering dust that lies on the ground for 3 s. An enemy in it is slowed 35 %, and for 0.6 s after leaving. No damage.
W sheds it where the beat went off (260 u) and along Kit's path for the 3 s after it (95 u to each side), Nosedive included. R leaves it along the
whole dash, on the recast too. Flight from the passive sheds none.

## E — Feather Fan
(Replaced Icicle Feathers 2026-12-22.)
CD 5 s, 50 energy. Five feathers rake along a LINE (yolowen 2026-12-23, like Viktor E / Rumble R; before: a 50 degree fan). Cast when the key comes UP.
Tap: from Kit to the cursor, 240 to 520 u, so with the cursor on Kit it is point blank. Hold and drag 70 u or more: the line starts where the key went
down (at most 350 u from Kit), runs the way of the drag and is 420 u long; the feathers hop over everyone to its start (0.16 s). While the key is held the line lies on the ground; Escape cancels.
55/85/115/145/175 (+0.55 bonus AD) magic to EVERYONE on it (40 u to each side), every extra feather on the same enemy adds 20 %. Each then sticks in the ground for 6 s (10 at most, the oldest goes first).
Moving within 110 u of a feather that has stood 0.6 s (or Q, at once) collects it: +8 energy, 0.3 s off E's cooldown, shield 8/12/16/20/24
(+0.06 bonus AD) for 3 s; shields add up. (Lowered from 10, 0.5 s and 12-36, because a line is much easier to walk along than a fan.) No heal. Castable while flying. SFX: throw on cast, a chime per feather that climbs a scale.

## R — Aerial Ace
CD 110/90/70. Brace 0.3 s (rooted, charge-up SFX), then a LINE DASH 750 u toward the cursor at 1900 u/s, hitbox width 140:
150/250/350 (+1.0 bonus AD) physical, champions hit are stunned 0.25 s. The line is left covered in Moth Dust. On the dash: grants Flying 6 s and resets Q
once (see Nosedive). ONE recast of the dash within 6 s (no new cooldown). Dash crosses terrain, ends on nearest open ground. SFX: dash, one strike per enemy hit, wings braking; the recast has no charge-up.

## Controls (League standard)
Right-click ground = move, right-click enemy = attack. A = attack-move. Q/W/E/R cast toward the cursor. S = stop. B = recall.
Y camera lock toggle, Space hold = centre on champion, scroll = zoom (1000–2250). Walls block walking and Mantle; Nosedive and R dash
cross terrain.
