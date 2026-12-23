// Plain test lane, same proportions as the Unreal one: 1000-wide path, jungle walls at 900. Up-screen is -z.
export default {
  id: 'testlane', name: 'Test lane', spawn: { x: 0, z: 200 }, pathWidth: 1000,
  bounds: { minX: -900, maxX: 900, minZ: -2975, maxZ: 2975 },
  obstacles: [
    { x: -640, z: -750, w: 240, d: 240, h: 170 }, { x: 640, z: -1150, w: 240, d: 240, h: 170 },
    { x: 600, z: 500, w: 600, d: 110, h: 190 },            // thin wall: Q is stopped by it, W and R cross it
    { x: 0, z: -2300, r: 95, h: 520, tower: true },
  ],
  dummies: [{ x: 130, z: -450 }, { x: 0, z: -560 }, { x: -130, z: -450 }],
};
