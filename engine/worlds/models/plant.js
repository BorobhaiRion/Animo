// A plant in a glass pot, so one sees its roots. Water climbs, light falls on the leaves, air goes in and out.
import { THREE, V, group, put, ball, rod, ring, tube, curve, paint, glass, Stream, soft, mix } from './kit.js';
export const hue = '#4cb944';
export function build(scene) {
  const g = group(scene, [0, -1.72, 0]), pot = new THREE.LatheGeometry([[0, 0], [.72, 0], [.78, .05], [.95, 1.0], [1.0, 1.06], [.96, 1.08]].map(p => new THREE.Vector2(...p)), 60);
  put(g, pot, glass('glass', .28)); put(g, new THREE.LatheGeometry([[0, .04], [.7, .05], [.88, .86], [.6, .9], [0, .93]].map(p => new THREE.Vector2(...p)), 60), paint('soil', { rough: .95, coat: 0, opacity: .5 }));
  for (let i = 0; i < 70; i++) { const f = n => { const s = Math.sin(i * 12.9 + n * 78.2) * 43758.5; return s - Math.floor(s); }, a = f(1) * 6.28, r = Math.sqrt(f(2)) * .72, y = .1 + .74 * f(3); put(g, ball(.03 + .05 * f(4), 10), paint(f(5) > .6 ? '#7a5438' : '#46301f', { rough: 1, coat: 0 }), [r * Math.cos(a), y, r * Math.sin(a) - .12]); }
  const plant = group(g, [0, .9, 0]), stalk = curve([0, 0, 0], [.05, .5, .02], [-.05, 1.05, 0], [.04, 1.65, 0], [0, 2.05, 0]); put(plant, tube(stalk, .055), paint('leaf', { rough: .5 }));
  const roots = [], root = new THREE.Group(); g.add(root); for (let i = 0; i < 9; i++) { const a = i * .7 - .2, l = .35 + .3 * ((i * 37) % 10) / 10, c = curve([0, .92, 0], [.18 * Math.cos(a), .72, .14 * Math.sin(a) + .1], [l * .7 * Math.cos(a), .48, .22 * Math.sin(a) + .18], [l * 1.1 * Math.cos(a + .2), .2 + .1 * (i % 3), .2 * Math.sin(a) + .2]); roots.push(c); put(root, tube(c, .022, 40), paint('#f0dfbf', { rough: .7, glow: .12 })); }
  const leafShape = () => { const s = new THREE.Shape(); s.moveTo(0, 0); s.bezierCurveTo(.3, .12, .42, .55, 0, 1.05); s.bezierCurveTo(-.42, .55, -.3, .12, 0, 0); const q = new THREE.ShapeGeometry(s, 18), a = q.attributes.position; for (let i = 0; i < a.count; i++) { const x = a.getX(i), y = a.getY(i); a.setZ(i, -.38 * y * y * .55 + .5 * x * x); } q.computeVertexNormals(); return q; };
  const leaves = [[.32, .7, .78], [.5, 3.6, .85], [.68, 1.6, .74], [.8, 5.0, .72], [.93, 2.6, .6], [1, .3, .55], [1, 3.4, .5]].map(([u, a, s]) => { const l = group(plant); l.position.copy(stalk.getPointAt(u)); l.rotation.set(0, a, 0); const m = put(l, leafShape(), paint('leaf', { both: true, rough: .45, coat: .5, glow: .05, glowColor: '#9cff6a' }), [0, 0, 0], [1.0, 0, 0], s); put(l, tube(curve([0, 0, 0], [0, .02, s * .5], [0, -.1, s * .95]), .012, 20), paint('#a9dd7c'), [0, .012, 0], [0, 0, 0]).visible = false; return { l, m, s }; });
  const seed = put(g, ball(.1), paint('#c98a4b', { rough: .6 }), [0, .62, .28], [0, 0, .5], [1.35, 1, 1]);
  const sun = put(g, ball(.42), paint('yellow', { glow: 2.6 }), [-2.45, 3.35, -.4]), shine = new THREE.PointLight('#ffd98a', 0, 9); shine.position.set(-1.8, 3, 1); g.add(shine); sun.castShadow = false;
  const rays = [0, 1, 2].map(i => new Stream(g, curve([-2.1, 3.15 - i * .12, -.2], [-1.2, 2.75 - i * .2, 0], [-.25 + .2 * i, 2.55 - i * .25, .15]), 9, .045, paint('yellow', { glow: 3 })));
  const up = new Stream(plant, stalk, 16, .072, paint('#58b7ff', { glow: 1.6 })), drink = roots.slice(0, 7).map(c => new Stream(g, new THREE.CatmullRomCurve3([...c.points].reverse()), 5, .045, paint('#58b7ff', { glow: 1.6 })));
  const airIn = new Stream(g, curve([2.4, 2.1, .5], [1.5, 2.35, .4], [.55, 2.3, .2]), 9, .06, paint('#c9ced8', { glow: .5 })), airOut = new Stream(g, curve([.45, 2.75, .2], [1.3, 3.1, .4], [2.3, 3.35, .4]), 9, .06, paint('#7fe3ff', { glow: 1.3 }));
  for (const s of [up, ...drink]) s.mesh.renderOrder = 3; up.mesh.material.depthTest = false;
  let grown = null;
  return {
    update(dt, t, p) {
      grown = grown === null ? p.grown : grown + (p.grown - grown) * Math.min(1, dt * 1.6); const k = Math.max(.001, grown);
      plant.scale.setScalar(k); plant.visible = root.visible = grown > .02; root.scale.set(.35 + .65 * k, 1, .35 + .65 * k); seed.visible = grown < .3;
      const dry = soft(p.dry), green = new THREE.Color('#3fa34d').lerp(new THREE.Color('#b8923f'), dry); leaves.forEach(({ l, m, s }, i) => { m.material.color.copy(green); m.rotation.x = 1.0 + .95 * dry + .05 * Math.sin(t * 1.3 + i); m.material.emissiveIntensity = .05 + .5 * p.light * (.6 + .4 * Math.sin(t * 2 + i)) * (1 - dry); });
      sun.visible = p.light > .03; sun.scale.setScalar(Math.max(.01, soft(p.light))); shine.intensity = 16 * p.light; rays.forEach(r => r.move(dt, .45, p.light));
      up.move(dt, .28, p.water); drink.forEach((d, i) => d.move(dt, .3 + .03 * i, p.drink)); airIn.move(dt, .3, p.air); airOut.move(dt, .3, p.air);
      g.rotation.y = .12 * Math.sin(t * .4);
    },
    spots: p => ({ roots: [V(.45, -1.25, .3), p.grown > .3 ? .2 : 0], leaves: [V(.55, .75, .2), p.grown > .5 ? .3 : 0], stem: [V(.05, -.2, 0), p.grown > .5 ? .12 : 0], water: [V(-.45, -1.35, .3), p.drink > .4 || p.water > .4 ? .12 : 0], Sun: [V(-2.45, 1.62, -.4), .45 * p.light], 'carbon dioxide': [V(1.9, .5, .4), .12 * p.air], oxygen: [V(1.8, 1.5, .4), .12 * p.air], seed: [V(0, -1.1, .28), p.grown < .2 ? .14 : 0], soil: [V(-.75, -.95, .3), .1] }),
  };
}
