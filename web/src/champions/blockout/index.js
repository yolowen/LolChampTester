// The smallest complete champion: no model, no clips, no sounds. Copy this folder to start a new design.
import { Champion } from '../../engine/champion.js';
import { along } from '../../engine/math.js';

class Blockout extends Champion {
  bolt({ dir }) {
    this.face(dir); const w = this.world, view = w.fx.orb(0xffb454, 22);
    w.projectile({ owner: this, dir, speed: 1400, range: 900, radius: 45, onHit: t => { w.damage(this, t, 90, 'magic', 'Q'); w.fx.spark(t, 0xffb454); }, view });
  }
  *step({ dir }) { this.face(dir); yield* this.dash(along(this.pos, dir, this.world.arena.sweep(this.pos, dir, 300, 45)), { speed: 1200 }); }
}

export default {
  id: 'blockout', name: 'Blockout', title: 'starting point for a new design', Class: Blockout,
  model: { shape: 'capsule', color: 0xffb454, height: 170, radius: 42 },
  stats: { hp: 600, armor: 30, mr: 30, ad: 60, attackSpeed: 0.7, moveSpeed: 340, attackRange: 150, resource: { name: 'Mana', max: 300, regen: 5, color: '#5aa9ff' } },
  attack: { length: 1.4, hit: 0.3, clips: ['attack'], fadeIn: 0.1, restFade: 0.2 },
  abilities: {
    Q: { name: 'Bolt', text: 'A straight skillshot.', cooldown: [4], cost: 40, range: { r: 900 }, cast(a) { return this.bolt(a); } },
    E: { name: 'Step', text: 'A short dash that walls stop.', cooldown: [8], range: { r: 300 }, cast(a) { return this.step(a); } },
  },
};
