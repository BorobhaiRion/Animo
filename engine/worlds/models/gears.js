// Gear wheels that turn each other.
import { THREE, V, group, put, cog, rod, block, paint, metal, soft } from './kit.js';
export const hue = '#ffb03d';
export function build(scene) {
  const g = group(scene, [0, .15, 0]), M = .098, make = (teeth, color, at) => { const r = teeth * M / 2 * 1.02, q = group(g, at); put(q, cog(teeth, r, .34), metal(color, .3)); put(q, rod(.13, .9), metal('steel', .2), [0, 0, 0], [Math.PI / 2, 0, 0]); const mark = put(q, new THREE.SphereGeometry(.085, 24, 16), paint('red', { glow: 1.4 }), [0, r * .78, .19]); q.r = r; q.teeth = teeth; q.mark = mark; return q; };
  const big = make(32, 'brass', [-1.0, 0, 0]), small = make(16, '#6fa8ff', [0, 0, 0]), third = make(24, 'copper', [0, 0, 0]);
  small.position.x = big.position.x + big.r + small.r + .02; third.position.set(small.position.x + (small.r + third.r + .02) * Math.cos(.55), (small.r + third.r + .02) * Math.sin(.55), 0);
  put(g, block(5.4, 3.5, .16, .1), paint('dark', { rough: .6, metal: .3 }), [.35, .1, -.55]);
  const handle = group(big, [0, 0, .3]); put(handle, block(.16, 1.0, .1, .04), metal('steel'), [0, .42, .05]); put(handle, rod(.09, .5), paint('red'), [0, .85, .32], [Math.PI / 2, 0, 0]); const load = group(g); const rope = put(load, rod(.022, 1), paint('#e8d8b8', { rough: .9 })), box = put(load, block(.6, .5, .5, .06), paint('wood', { rough: .7 }));
  let a = 0;
  return {
    update(dt, t, p) {
      a += dt * p.speed; const k = big.teeth / small.teeth, from = small.position, to = third.position, dir = Math.atan2(to.y - from.y, to.x - from.x);
      big.rotation.z = a; small.rotation.z = -a * k + Math.PI + Math.PI / small.teeth; const q = small.teeth / third.teeth; third.rotation.z = a * k * q + dir * (1 + q) + Math.PI + Math.PI / third.teeth - (Math.PI + Math.PI / small.teeth) * q; third.visible = p.third > .05; third.scale.setScalar(Math.max(.01, soft(p.third)));
      handle.visible = p.handle > .3; load.visible = p.load > .3; if (load.visible) { const x = small.position.x + .13, y = -1.25 + ((a * k * .13) % 1.0 + 1) % 1.0; box.position.set(x, y, .42); rope.scale.y = Math.max(.05, small.position.y - y); rope.position.set(x, (small.position.y + y) / 2, .42); }
      big.mark.visible = small.mark.visible = third.mark.visible = p.marks > .3; g.rotation.y = -.18 + .1 * Math.sin(t * .4);
    },
    spots: p => ({ 'large gear': [V(big.position.x - .5, .15 + big.r * .5, .2), .12], 'small gear': [V(small.position.x, .15, .2), small.r], 'third gear': [V(third.position.x, third.position.y + .15, .2), p.third > .5 ? third.r : 0], teeth: [V(big.position.x + big.r, .15, .2), .15], handle: [V(big.position.x, .15, .6), p.handle > .3 ? .5 : 0], load: [V(small.position.x + .13, -.7, .42), p.load > .3 ? .3 : 0] }),
  };
}
