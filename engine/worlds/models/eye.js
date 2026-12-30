// An eye from the side, cut open: light goes in through the pupil, the lens bends it, and a small picture stands upside down at the back.
import { THREE, V, group, put, ball, rod, tube, curve, paint, glass, Stream, soft, mix } from './kit.js';
export const hue = '#5b8dff';
export function build(scene) {
  const g = group(scene, [.95, .15, 0]), R = 1.25, cut = (r, m) => put(g, new THREE.SphereGeometry(r, 64, 48, Math.PI, Math.PI), m); // the front half is away
  cut(R, paint('white', { rough: .3, coat: .9, both: true })); cut(R - .05, paint('#c9483a', { rough: .5, both: true })); const net = cut(R - .08, paint('#ff9a7a', { rough: .5, both: true, glow: .12 }));
  for (let i = 0; i < 9; i++) { const a = 1.0 - i * .25, c = []; for (let k = 0; k <= 8; k++) { const f = k / 8 * 1.35, b = a + .16 * Math.sin(k * 1.7 + i); c.push([(R - .1) * Math.cos(f) * Math.cos(b * .9), (R - .1) * Math.sin(b * .9) * Math.cos(f * .3), -(R - .1) * Math.sin(f) * .96]); } if (i % 2 === 0) put(g, tube(curve(...c), .014, 40), paint('#a01f2a')); }
  put(g, new THREE.TorusGeometry(R, .045, 14, 80), paint('white', { rough: .3 }));
  const cornea = put(g, new THREE.SphereGeometry(.68, 40, 30), glass('glass', .3), [-.86, 0, 0], [0, 0, 0], [.72, 1, .85]);
  const iris = group(g, [-1.02, 0, 0]), iris1 = [1, -1].map(s => { const m = put(iris, block3(), paint('#3f8f6b', { rough: .35 }), [0, 0, 0]); m.scale.y = s; return m; });
  function block3() { return new THREE.CylinderGeometry(.5, .5, .06, 40, 1, false, Math.PI, Math.PI).rotateX(0).rotateZ(Math.PI / 2).translate(0, 0, 0); }
  iris1.forEach(m => m.visible = false); const lid = [1, -1].map(s => put(iris, new THREE.BoxGeometry(.07, .5, .5), paint('#2f9d78', { rough: .35, coat: .8 }), [0, 0, -.1]));
  const lens = put(g, ball(.4, 40), glass('#d8f0ff', .55), [-.72, 0, 0], [0, 0, 0], [.42, 1, .9]);
  put(g, tube(curve([R - .06, -.12, -.1], [R + .4, -.22, -.12], [R + .95, -.3, -.15]), .17), paint('#ffcf7a', { rough: .5 }));
  const spark = new Stream(g, curve([R - .1, -.1, .05], [R + .4, -.2, .12], [R + 1.0, -.3, .1]), 8, .06, paint('yellow', { glow: 3 }));
  const tree = parent => { const q = group(parent); put(q, rod(.09, .5), paint('wood'), [0, .25, 0]); put(q, ball(.36), paint('green', { rough: .6, glow: .15 }), [0, .72, 0]); put(q, ball(.25), paint('green', { rough: .6, glow: .15 }), [.2, .55, .05]); put(q, ball(.24), paint('green', { rough: .6, glow: .15 }), [-.2, .55, .03]); put(q, ball(.07), paint('red', { glow: .5 }), [.1, .8, .33]); put(q, ball(.07), paint('red', { glow: .5 }), [-.16, .62, .24]); return q; };
  const real = tree(g); real.position.set(-3.35, -.62, 0); real.scale.setScalar(1.25); const small = tree(g); small.position.set(R - .2, .3, .05); small.rotation.z = Math.PI; small.scale.setScalar(.5);
  const ways = [['#ffd23d', .62, -.24], ['#ffd23d', .62, -.24], ['#8fd6ff', -.55, .26]], rays = [[.6, .12, -.27], [.6, -.1, -.27], [-.5, .1, .27], [-.5, -.12, .27]].map(([from, at, to], i) => { const c = new THREE.CurvePath(), a = V(-3.0, from, .1), b = V(-.86, at, .1), d = V(-.6, at * .95, .1), e = V(R - .16, to, .1); [[a, b], [b, d], [d, e]].forEach(([x, y]) => c.add(new THREE.LineCurve3(x, y))); const k = i < 2 ? '#ffd23d' : '#7fd0ff'; return { line: put(g, new THREE.TubeGeometry(c, 60, .014, 8), paint(k, { glow: 1.6, opacity: .9 })), run: new Stream(g, c, 9, .04, paint(k, { glow: 3 })) }; });
  rays.forEach(r => r.line.castShadow = false);
  return {
    update(dt, t, p) {
      const w = .06 + .2 * (p.pupil + p.change * .48 * Math.sin(t * 2.2)); lid.forEach((m, i) => { m.position.y = (i ? -1 : 1) * (w + .25); m.scale.y = (.52 - w) / .5; m.position.y = (i ? -1 : 1) * (w + (.52 - w) / 2); });
      rays.forEach((r, i) => { r.line.material.opacity = .85 * p.light; r.line.visible = p.light > .03; r.run.move(dt, .4, p.light); }); real.visible = p.object > .05; real.scale.setScalar(1.25 * soft(p.object)); small.visible = p.image > .05; small.scale.setScalar(.5 * soft(p.image)); spark.move(dt, .8, p.signal); lens.scale.x = .42 + .16 * p.near; g.rotation.y = .1 * Math.sin(t * .45);
    },
    spots: p => ({ pupil: [V(-0.10, 0, 0), .22], lens: [V(0.23, -.05, .1), .38], retina: [V(1.95, .75, -.3), .1], 'optic nerve': [V(2.95, -.25, 0), .2], object: [V(-2.40, .2, 0), .7 * p.object], picture: [V(1.95, -.02, .1), .3 * p.image], light: [V(-1.15, .35, .1), p.light > .4 ? .1 : 0] }),
  };
}
