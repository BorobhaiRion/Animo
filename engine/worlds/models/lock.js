// A door lock cut open: five pins with springs, a core that can turn, and a key.
import { THREE, V, group, put, block, rod, paint, metal, soft, mix, curve, tube } from './kit.js';
export const hue = '#3d8bff';
const CUTS = [.16, .34, .08, .28, .2], WRONG = [.34, .1, .3, .06, .36];
export function build(scene) {
  const g = group(scene, [.15, .1, 0]), X = i => -.95 + i * .42, half = (r1, r2, w) => { const s = new THREE.Shape(); s.absarc(0, 0, r1, Math.PI, Math.PI * 2, false); s.absarc(0, 0, r2, Math.PI * 2, Math.PI, true); return new THREE.ExtrudeGeometry(s, { depth: w, bevelEnabled: false, curveSegments: 40 }).translate(0, 0, -w / 2).rotateY(Math.PI / 2); };
  put(g, block(2.75, 1.35, .32, .06), metal('brass', .3), [0, 1.02, -.42]); put(g, block(2.75, .12, 1.0, .04), metal('brass', .3), [0, 1.66, -.08]); put(g, half(.86, .62, 2.75), metal('brass', .32), [0, 0, 0]); put(g, block(2.75, .4, .3, .05), metal('brass', .3), [0, .3, -.72]);
  const core = group(g); put(core, new THREE.CylinderGeometry(.6, .6, 2.85, 60, 1, false, Math.PI * .5, Math.PI).rotateZ(Math.PI / 2), paint('#f0c869', { metal: .8, rough: .32, both: true, coat: 0 })); put(core, block(2.85, 1.12, .03, .01), paint('#c98f2c', { metal: .7, rough: .45, coat: 0 }), [0, 0, 0]); put(core, new THREE.CylinderGeometry(.66, .66, .1, 60).rotateZ(Math.PI / 2), metal('brass', .25), [1.45, 0, 0]);
  const slots = CUTS.map((_, i) => put(g, block(.27, 1.5, .02, .008), paint('#5b4316', { rough: .8, coat: 0 }), [X(i), .92, -.24]));
  const pins = CUTS.map((c, i) => { const low = put(core, rod(.105, 1, .105), metal('#ff6a5e', .25), [X(i), 0, .12]), tip = put(core, new THREE.ConeGeometry(.105, .12, 30).rotateX(Math.PI), metal('#ff6a5e', .25), [X(i), 0, .12]), high = put(g, rod(.105, .42), metal('#5fa8ff', .25), [X(i), 0, .12]), points = []; for (let k = 0; k <= 90; k++) points.push(V(.085 * Math.cos(k * .7), k / 90, .085 * Math.sin(k * .7))); const spring = put(g, tube(new THREE.CatmullRomCurve3(points), .016, 260), metal('white', .3), [X(i), 0, .12]); return { low, tip, high, spring, long: .36 + (.42 - c) }; });
  const key = group(core), blade = cuts => { const s = new THREE.Shape(); s.moveTo(-1.35, -.34); s.lineTo(1.5, -.34); s.lineTo(1.5, .1); let x = X(4) + .3; s.lineTo(x, .1); for (let i = 4; i >= 0; i--) { const y = -.24 + cuts[i]; s.lineTo(X(i) + .13, y); s.lineTo(X(i) - .13, y); s.lineTo(X(i) - .2, y + .1); } s.lineTo(-1.35, -.2); s.closePath(); return new THREE.ExtrudeGeometry(s, { depth: .09, bevelEnabled: true, bevelSize: .012, bevelThickness: .012, bevelSegments: 2 }).translate(0, 0, .07); };
  const silver = metal('#e8edf5', .2), right = put(key, blade(CUTS), silver), wrong = put(key, blade(WRONG), metal('#b9a7ff', .25)), bow = new THREE.Shape(); bow.absarc(0, 0, .52, 0, Math.PI * 2); const hole = new THREE.Path(); hole.absarc(.18, 0, .17, 0, Math.PI * 2, true); bow.holes.push(hole); put(key, new THREE.ExtrudeGeometry(bow, { depth: .12, bevelEnabled: true, bevelSize: .03, bevelThickness: .03, bevelSegments: 3, curveSegments: 40 }), silver, [1.98, -.12, .05]);
  const line = put(g, block(2.8, .025, .02, .008), paint('green', { glow: 2.2 }), [0, .64, .34]), EDGE = .64;
  return {
    update(dt, t, p) {
      const bad = p.wrong > .5, cuts = bad ? WRONG : CUTS, away = 3.1 * (1 - soft(p.key)); key.position.x = away; right.visible = !bad; wrong.visible = bad; core.rotation.x = p.turned * 1.25 + (bad && p.key > .95 ? .05 * Math.sin(t * 22) * Math.max(0, Math.sin(t * 2.4)) : 0);
      let fits = true;
      pins.forEach((q, i) => {
        const at = X(i) - away; let y = -.2;                                       // without a key, the pins hang down
        if (at > -1.45) { const near = CUTS.map((_, k) => Math.abs(at - X(k))), k = near.indexOf(Math.min(...near)); const ride = at > X(4) + .3 ? .1 : at < -1.2 ? -.2 : -.24 + cuts[k] + Math.min(1, Math.max(0, near[k] - .1) / .1) * .12; y = Math.max(-.2, ride); }
        const top = y + .1 + q.long; if (Math.abs(top - EDGE) > .035) fits = false;
        q.low.scale.y = q.long; q.low.position.y = y + .1 + q.long / 2; q.tip.position.y = y + .05; const high = Math.max(top, core.rotation.x > .06 ? EDGE : -9); q.high.position.y = high + .21; q.spring.position.y = high + .42; q.spring.scale.y = Math.max(.1, 1.58 - high - .42);
      });
      line.material.color.set(fits ? '#4cff7a' : '#ff5b5b'); line.material.emissive.set(fits ? '#4cff7a' : '#ff5b5b'); line.visible = p.edge > .3;
    },
    spots: p => ({ pins: [V(X(2) + .15, .55, .1), .2], springs: [V(X(0) + .15, 1.35, .1), .2], key: [V(2.13 + 3.1 * (1 - soft(p.key)), 0, 0), .5], core: [V(-1.0, -.35, .3), .2], 'the line': [V(1.45, .7, .3), p.edge > .3 ? .08 : 0] }),
  };
}
