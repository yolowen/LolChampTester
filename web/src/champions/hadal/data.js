// Every number of Hadal in one place. Source of truth: docs/HADAL_KIT5.md. Lists are per rank. To be tuned in play.
// Every key has two halves: his (damage, ad) and, on the second press, the jelly's (`light`).
export const DATA = {
  window: 4,   // seconds after his half in which the same key commands the jelly
  jelly: { reach: 1200, warn: 1000, follow: 1300, beside: 160, blows: 4, dark: 8, radius: 280, minion: 1.3 },   // reach: farther away than this it swims back to his side by itself. warn: from here on the thread tightens. blows: basic attacks of a champion that put out its light. dark: seconds until it shines again. radius: how far Bright Sand and Undertow reach, one circle for both. minion: its halves hurt minions this much more
  both: { within: 4, damage: 25, level: 8, ad: 0.5, pierce: 0.5, finish: 1, heal: 5, healLevel: 5, healAd: 0.35 },   // passive: an enemy champion struck by both halves, in either order, takes this on top. pierce: share of the armor it ignores. finish: up to this much more, the less health is left. heal, healLevel, healAd: what he gets back, whatever armor the enemy wears
  Q: { cooldown: [6, 5.5, 5, 4.5, 4], windup: 0.2, rest: 0.15, length: 475, width: 65, damage: [55, 80, 105, 130, 155], ad: 0.9,
    light: { range: 800, speed: 1500, longest: 0.8, width: 90, damage: [30, 45, 60, 75, 90], ad: 0.4 } },   // longest: however far it has to swim, never longer than this
  W: { cooldown: [12, 11, 10, 9, 8], windup: 0.3, rest: 0.15, length: 600, width: [60, 130], speed: 1400, damage: [50, 75, 100, 125, 150], ad: 0.6, stays: 2.5, slow: [0.35, 0.4, 0.45, 0.5, 0.55], cling: 1,   // stays: seconds the ink lies on the ground and slows whoever wades through it. cling: seconds the slow lasts after they have left it
   
    light: { swell: 0.4, damage: [60, 90, 120, 150, 180], ad: 0.6, blind: [0.7, 0.8, 0.9, 1, 1.1] } },
  E: { cooldown: [14, 12.5, 11, 9.5, 8], length: 350, speed: 1500, width: 70, damage: [45, 70, 95, 120, 145], ad: 0.6,
    light: { swell: 0.25, damage: [45, 70, 95, 120, 145], ad: 0.6, pull: 160, pullFor: 0.25 } },
  R: { cooldown: [100, 85, 70], windup: 0.35, rest: 0.15, radius: 500, lasts: 3, sight: 250, tick: 0.5, crush: [180, 280, 380], ad: 0.8, slow: 0.3, shield: [100, 160, 220], shieldAd: 0.4, shieldFor: 3,
    light: { after: 2, swell: 0.2, share: 0.75 } },   // radius: 500 (yolowen, 2026-12-29: 400 was "pretty small and cramped"); one who stands 200 from the middle now needs 1.3 s to walk out, longer than the 1 s until the jelly may shut it. crush: for staying the whole time; every beat hurts more than the last. light: from the second beat on the jelly can snap it shut, for this share of what was left
};
