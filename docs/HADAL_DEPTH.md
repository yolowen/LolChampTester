# HADAL_DEPTH - his new kit around the heart-jelly (version 7, 2026-12-24; BUILT as a rough version the same day, exact numbers in `HADAL.md`)
REPLACED by `HADAL_KIT5.md` on 2026-12-25: no zones any more.
NO new pictures, models or animations until yolowen has played it and is happy with the kit. yolowen: "I think we should round out the kit a little bit more before we start generating more assets and animations."

## What yolowen has said
1. "some type of mechanic that measures how far he is from, let's say, like an anchor or something ... the further or closer you were to the diving bell ... your abilities changed or got stronger."
2. Wants it fair ("plenty of counterplay for the enemy", not parked under his tower) and light ("without being too cumbersome to maneuver or having too many spell commands to think about").
3. "What if instead of a bell it's one of the red jellies we conceptualized? Call it something like a heart-jelly. The story can be he uses this jellyfish for light when traversing the depths".
4. With the jelly on W "the champion really only has 2 combat spells to work with ... tough for a character in modern-day League of Legends. I'm thinking maybe we tie the Heart Jelly to the champion's passive, find a way to be able to reposition it, maybe with a cast of a spell ... a double tap of a button ... so that the champion can have, full combat spells".
5. "I think tying the heart jelly to the passive is the right move. At this point, I think we can scrap the light collecting aspect of the passive and instead write more rules into it." Close to the jelly: "your spells heal you for, a percentage of the damage dealt". Middle: "we can figure that out". Furthest, abyssal: "increased armor penetration or lethality or something like that".
6. Faster in the middle zone "so he can either access bonus damage or extra healing is a good idea". Not happy with "a recast of a spell to move the bell"; "maybe ... make it the R ultimate and tie some additional bonuses into it, but I still don't feel really confident about that either". Likes "a swift return to the bell accompanied with ... something like a shield or otherwise a lifeline. I just think it might tie the whole kit together", "playing with darkness or blinding effects", "inflicting a crushing depth on the enemy".
7. "I think we should have E be the repositioning of the jelly spell, and R can blink him to it. That way, he can E the jelly into a fight, press R, and blink to it. This also means if he needs to reposition in an emergency, it has to be done with the ultimate. Additionally, being able to bring the jelly close by allows him to get access to his healing." Q: "a short spiral dash, similar to the Riptide ability we drafted earlier. This also allows him to quickly reposition between jelly zones."
Decided by that: Q = Riptide, E = moves the jelly, R = blink to it. Earlier: jelly = PASSIVE, Q W E are all combat spells. The rest is the PM's proposal; numbers are first guesses in game units.

## Passive - Heart-Jelly
A red jellyfish, the light he takes into the depths, tied to his heart by a thread. Look: `review/hadal_ideas/heartjelly.jpg` (two zones and "W: call it" there are out of date; `bash scripts/hadal_heartjelly_sheet.sh`).
His distance from it decides what his SPELLS do on a hit. One sentence per zone:
| zone | distance | a spell that hits |
|---|---|---|
| Sunlight Zone (yolowen: heal) | 0 - 500 | heals him for 15 % of the damage; a third of that from minions |
| Twilight Zone (faster: yolowen agreed) | 500 - 1000 | makes him faster for 1.5 s |
| The Abyss (yolowen: armour penetration) | 1000 - 1500 | ignores 20 % of the target's armour |
- Armour penetration as a SHARE, not lethality: lethality suits assassins against soft targets, a share suits a fighter who meets tough ones. It only works on physical damage, so all his spells deal physical damage.
- Seen by coloured light at the edges of his player's screen, and by the thread's colour, for both players. (First built as bright, dim and dark water. yolowen after playing: "The fog of war is a core gameplay element of MOBAs, and with the perpetual darkness it looks like you are nearsighted.")
- Scrapped (yolowen): collecting lights. Dropped with it by the PM: the flat protection and slow healing near the jelly, since the healing now comes from hitting.
- The real ocean from the top: sunlight, twilight, midnight, abyssal, hadal zone. He carries the name of the deepest.

### How it moves
1. E sends it where he points (yolowen).
2. By itself: at 1500, in any direction, the thread is tight and the jelly snaps after him, into the middle zone (yolowen wrote "intertidal zone ... that way he can quickly choose which zone he'd like to play in after snapping"; the PM reads that as the middle one). A warning shows before it does (yolowen). (PM on following by itself; so that walking the lane needs no button and it cannot be left at the tower: the lane's middle is 2650 from there).

## Spells
- Q, Riptide (yolowen; shot 8, shorter): he shuts his bell and spirals forward about 350, damaging everyone he passes through. About 7 s cooldown. PM's rule: the zone where the dash ENDS decides what it does. Dash toward the jelly = heals, away from it = pierces.
- W, Black Sand (yolowen's ink; shot 4): a spray in a line, damage and blind.
- E, Heart-Jelly (yolowen; name open): the jelly swims to a place up to about 800 away and stays there; whoever it passes is stung: damage and a slow. About 14 s cooldown. Into a fight, or to his side for the healing.
- R, Crushing Depth (yolowen: blink to the jelly; shield, darkness and crushing depth from yolowen's wishes in 6; shots 9 and 12): after a short wind-up he is at the jelly, with a shield. Its light goes out and the deep sea comes down around it for about 3 s: who is outside cannot see in, who is inside sees only what is close, is slowed, and is crushed harder the longer they stay. Meanwhile his hits inside count as from the Abyss; when the light comes back they heal.

## How it plays
Fight: E the jelly in, R to it, W blinds, Q finishes. Emergency: R to a jelly left behind; costs the ultimate. In lane without R: E, Q and W, with Q hopping between the zones.

## Counterplay
1. Jelly, light and thread show his zone and where R will land him. The jelly swims in first: that is the warning.
2. In the dark he does not heal; in the light he does not pierce.
3. About 4 basic attacks put out its light: it slips back to him, no zones for about 12 s, and R then only works where he stands, no blink.
4. With E used, the jelly's place is fixed for a while.

## Dropped, and why
E Lifeline (R does the return and carries the shield); Descent with its stun; the whale; dragging enemies on Q. He has NO stun; control comes from blind and slows.

## To judge in play later
Is dash plus blink plus speed too much movement for a fighter; does R do too much at once (blink, shield, dark, crush), if so the shield goes first; does he heal too much beside the jelly; can 500 a zone be felt; do the screen edges read at a glance without getting in the way; does the jelly cover too much of a fight.
## Movements he will need
Q: from shot 8. W: his present ink move, reworked with the lance. E: new, a sending gesture. R: new, vanish and arrive, from shot 9.
