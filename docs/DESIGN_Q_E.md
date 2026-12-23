# New Q and E: Mantle and Feather Fan
Status: 2026-12-22 yolowen said "Build it". Step 1 (rough playable version: rules, tests, stand-in animations, simple glow effects) was played and approved ("Good, animate them"). Steps 2 and 3 (animations, glow and light) were approved, and the sounds yolowen picked went in 2026-12-22. All four steps are done: `docs/KIT.md` is the source of truth for the rules again; this file keeps the reasons.
yolowen's choice from `review/pose_ideas_q_e.png` (Q1 + E2). yolowen's reason for the redesign: Q and E "feel tacked on"; passive, flying W and R fit.
Numbers are starting points to tune by feel. (kept) = same as today.

## Q: Mantle
An owl drops on its prey and covers it with its wings.
1. Pounce up to 250 toward the cursor in 0.225 s (kept: impact time). Stops at the first enemy touched. Walls block it (kept).
2. Pin: the enemy under the claws takes full damage, 70/105/140/175/210 +0.8 bonus AD (kept), and is rooted 0.5 s.
3. Wings slam down round Kit, radius 200: every other enemy takes 60 % damage and is slowed 35 % for 1 s. This happens on a miss too.
4. Flying stacks: 2 for a pin, 1 for only a wing hit (takes over from today's sweetspot).
- Cooldown 7/6.5/6/5.5/5 (kept). Kit is held in place 0.25 s after landing, so it is a commitment.
- **Changed 2026-12-22 (yolowen): in the air Q is now the Nosedive, see docs/KIT.md.** Before that: same spell, pounce reach 350, and Kit lifts off again afterwards. It does not end or extend flight and does not use a dive charge.
- Different from W: W is a long area dive with a knock-up and needs flight. Q is short, picks one target and works on the ground.

## E: Feather Fan
Kit throws five glowing aurora feathers that stay on the ground as something to go back for.
1. Five feathers over 50 degrees, range 520 (kept). Magic damage 55/85/115/145/175 +0.55 bonus AD (kept). Each extra feather on the same enemy adds 20 %, so point blank hurts most.
2. A feather passes through the first enemy it hits, then sticks in the ground at the end of its flight for 6 s.
3. Moving or flying within 110 of a feather collects it: +10 energy, 0.5 s off E's cooldown, and a shield of 12/18/24/30/36 (+0.06 bonus AD) for 3 s. Shields add up.
- Cost 50 energy (kept), so all five feathers pay it back. Cooldown 5 s instead of 0.6 s, otherwise a full collect could be repeated forever.
- The shield replaces today's heal. At most 10 feathers on the ground; the oldest fades first.

## How they connect
Mantle's wing slam sweeps up every feather within 240 (wider than its 200 damage area: with 200, pouncing on someone in the middle of the fan brought back only three of the five). Throw E through an enemy, Q onto someone standing among the feathers, and all the shields arrive as Kit lands.
W and R collect whatever they pass over.

## Look (dramatic, judged from the game camera, built with the approved glow and lights)
- Mantle: wings thrown wide and high in the pounce, then slammed into a tent over the target. Light bursts out from under the wings and rakes the ground. Wider wing spread than the still, which was the smallest of the six from the game camera.
- Feather Fan: Kit rears and whips both wings forward; five separate coloured streaks; each feather lands with a small flash and stays softly lit with a ring, blinking in its last second. Collected feathers fly to Kit as light. No ice.

## Risks
- Kit gains a third gap closer beside W and R, so the pounce is kept short.
- Root, knock-up and stun together could feel oppressive. First things to turn down: the root, then the slow.
- Up to ten lit feathers: they glow without using spell lights. Check speed.

## Build order after approval
1. Rules and tests, with stand-in animations and simple effects, for yolowen to play. 2. Animations in Blender. 3. Glow effects, light and sound. 4. Update KIT.md.
