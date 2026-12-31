// Every number of the kit in one place. Source of truth: docs/KIT.md. Lists are per rank.
export const DATA = {
  passive: { stacksNeeded: 4, duration: 4, attackSpeed: 1.6, bonusRange: 100, magicOnHit: 14, moveSpeed: 1.1, energyOnHit: 10, energyOnHitFlying: 20, hover: 60 },
  Q: { cooldown: [7, 6.5, 6, 5.5, 5], reach: 250, impact: 0.225, hold: 0.25, slip: 1, damage: [70, 105, 140, 175, 210], ad: 0.8, root: 0.5, radius: 200, gather: 240, wing: 0.6, slow: 0.35, slowFor: 1,
    dive: { range: 550, climb: 0.32, speed: 1500, minFall: 0.28, damage: [80, 125, 170, 215, 260], ad: 0.7, radius: 200, knockUp: 0.75, lockout: 0.2 } },   // Q while flying
  W: { cooldown: [16, 15, 14, 13, 12], flight: 3, radius: 260, push: 200, pushFor: 0.28, damage: [40, 65, 90, 115, 140], ad: 0.4 },
  dust: { slow: 0.35, cling: 0.6, stay: 3, pool: 260, trail: 95, gap: 70 },   // Moth Dust: W sheds it at take-off and along its flight, R along the dash
  E: { cooldown: [5], cost: 50, count: 5, speed: 1700, width: 40, damage: [55, 85, 115, 145, 175], ad: 0.55, extra: 0.2,
    tap: [240, 520], start: 350, length: 420, drag: 70, hop: 0.16, gap: 0.025,   // tapped: a line from Kit to the cursor, this short to this long. Drawn: it starts up to `start` away and is `length` long; a drag shorter than `drag` counts as a tap
    stay: 6, max: 10, settle: 0.6, collect: 110, energy: 8, refund: 0.3, shield: [8, 12, 16, 20, 24], shieldAd: 0.06, shieldFor: 3 },
  R: { cooldown: [110, 90, 70], brace: 0.3, range: 750, speed: 1900, width: 140, damage: [150, 250, 350], ad: 1.0, stun: 0.25, flight: 6, recastWindow: 6 },
};
