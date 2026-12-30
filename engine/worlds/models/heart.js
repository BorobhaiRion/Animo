// A heart one can look into: two halves, four rooms, and the blood on its way.
import { THREE, V, group, put, ball, tube, curve, paint, Stream, soft } from './kit.js';
export const hue = '#ff5470';
export function build(scene) {
  const g = group(scene, [0, .05, 0]); g.rotation.z = .12; g.scale.setScalar(1.12);
  const shape = ball(1, 72), q = shape.attributes.position;
  for (let i = 0; i < q.count; i++) { let x = q.getX(i), y = q.getY(i), z = q.getZ(i); const k = 1 - .38 * Math.max(0, -y) ** 1.4 - .05 * y; const dent = .2 * Math.exp(-((x + .03) ** 2) * 9) * Math.max(0, y); const vein = .018 * Math.sin(x * 9 + y * 4) * Math.sin(y * 8 - x * 3); q.setXYZ(i, (x * 1.03 * k - .16 * Math.min(0, y) * .9) * (1 + vein), y * 1.16 - dent, z * .8 * k * (1 + vein)); }
  shape.computeVertexNormals();
  const body = put(g, shape, paint('#c2293d', { opacity: 1, rough: .34, coat: .9 })); body.material.transparent = true;
  const wall = put(g, ball(1, 30), paint('#8f1b2d', { rough: .5 }), [.12, -.28, 0], [0, 0, .16], [.07, .74, .5]);
  const rooms = [['blue', [-.42, .5, .02], [.34, .3, .36]], ['blue', [-.27, -.22, .02], [.36, .56, .4]], ['red', [.42, .5, 0], [.33, .29, .36]], ['red', [.42, -.27, 0], [.34, .62, .42]]].map(([c, at, s]) => { const m = put(g, ball(1), paint(c, { rough: .3, coat: .8, glow: .25 }), at, [0, 0, .12], s); m.home = s; return m; });
  const pipes = [['red', .2, curve([.2, .55, .05], [.1, 1.25, .0], [.32, 1.72, -.05], [.78, 1.7, -.15], [.98, 1.2, -.3])], ['blue', .17, curve([-.12, .5, .28], [-.02, 1.15, .3], [-.35, 1.5, .1], [-.95, 1.52, -.1])], ['blue', .17, curve([-.62, 1.75, -.1], [-.6, 1.2, -.05], [-.5, .6, 0])], ['blue', .16, curve([-.62, -1.5, -.2], [-.66, -.6, -.25], [-.52, .3, -.1])], ['red', .13, curve([1.35, .75, -.1], [.95, .68, -.05], [.5, .55, 0])]].map(([c, r, w]) => { put(g, tube(w, r), paint(c === 'red' ? '#d62f3f' : '#3c64c8', { rough: .35, coat: .7 })); return w; });
  const in_ = curve([-.62, 1.9, .2], [-.58, 1.2, .3], [-.45, .5, .42], [-.27, -.3, .45], [-.12, .4, .5], [-.02, 1.15, .5], [-.35, 1.52, .32], [-1.15, 1.55, .1]), out = curve([1.5, .78, .15], [.95, .7, .25], [.45, .52, .42], [.42, -.35, .46], [.24, .5, .42], [.1, 1.25, .3], [.32, 1.8, .22], [.8, 1.76, .1], [1.05, 1.1, 0]);
  const blue = new Stream(g, in_, 22, .062, paint('#6fa0ff', { glow: 1.1 })), red = new Stream(g, out, 22, .062, paint('#ff6a5e', { glow: 1.1 }));
  let beat = 0;
  return {
    update(dt, t, p) {
      beat += dt * p.rate; const u = beat % 1, up = Math.exp(-(((u - .12) / .07) ** 2)), down = Math.exp(-(((u - .36) / .1) ** 2));
      body.scale.set(1 - .05 * down + .03 * up, 1 - .035 * down, 1 - .06 * down + .03 * up); body.material.opacity = p.open > .02 ? 1 - .84 * soft(p.open) : 1; body.material.depthWrite = p.open < .05; body.castShadow = true;
      rooms.forEach((m, i) => { const k = 1 - .17 * (i % 2 ? down : up); m.scale.set(m.home[0] * k, m.home[1] * k, m.home[2] * k); m.visible = p.open > .05; m.material.emissiveIntensity = .15 + .55 * (i < 2 ? p.blue : p.red); }); wall.visible = p.open > .05;
      const push = .12 + .5 * (down + up); blue.move(dt, push * p.rate, p.blue); red.move(dt, push * p.rate, p.red);
      g.rotation.y = .22 * Math.sin(t * .5);
    },
    spots: () => ({ heart: [V(0, 0, 0), 1.25], 'right half': [rooms[1], .4], 'left half': [rooms[3], .4], 'to the lungs': [V(-1.05, 1.7, 0), .18], 'to the body': [V(1.05, 1.75, 0), .2], 'from the lungs': [V(1.45, .95, 0), .15], 'from the body': [V(-.75, 1.95, 0), .15] }),
  };
}
