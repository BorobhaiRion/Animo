// A petrol engine with one cylinder, cut open.
import { THREE, V, group, put, block, rod, ball, ring, tube, curve, paint, metal, glass, Stream, clamp, soft } from './kit.js';
export const hue = '#ff7a3d';
export function build(scene) {
  const g = group(scene, [0, .1, 0]), R = .62, crank = .42, long = 1.25, T = Math.PI * 4;
  const housing = new THREE.CylinderGeometry(R + .09, R + .09, 1.75, 64, 1, true, Math.PI * .62, Math.PI * 1.26), wall = paint('steel', { metal: .85, rough: .35, both: true, coat: 0 });
  put(g, housing, wall, [0, .55, 0]); put(g, new THREE.CylinderGeometry(R + .02, R + .02, 1.75, 64, 1, true, Math.PI * .62, Math.PI * 1.26), paint('#8b95a5', { metal: .9, rough: .25, both: true, coat: 0 }), [0, .55, 0]);
  for (let i = 0; i < 6; i++) put(g, new THREE.TorusGeometry(R + .12, .035, 10, 60, Math.PI * 1.26), metal('steel', .4), [0, -.15 + i * .26, 0], [Math.PI / 2, 0, -Math.PI * .88]);
  const head = put(g, rod(R + .12, .3), metal('#9aa5b5', .35), [0, 1.58, 0]);
  const plug = group(g, [0, 1.75, 0]); put(plug, rod(.09, .42), paint('white'), [0, .18, 0]); put(plug, rod(.12, .14, .12, 6), metal('brass'), [0, 0, 0]); put(plug, rod(.03, .35), metal('steel'), [0, -.27, 0]);
  const valves = [-1, 1].map(s => { const v = group(g, [s * .32, 1.42, 0]); put(v, rod(.19, .05, .1), metal('steel', .2), [0, 0, 0]); put(v, rod(.03, .8), metal('steel', .2), [0, .42, 0]); put(v, new THREE.TorusGeometry(.08, .016, 8, 24), metal('brass'), [0, .62, 0], [Math.PI / 2, 0, 0]); return v; });
  const ways = [-1, 1].map(s => curve([s * 1.75, 2.05, 0], [s * 1.2, 2.0, 0], [s * .62, 1.86, 0], [s * .32, 1.5, .05])), pipes = ways.map((w, i) => put(g, tube(w, .16), glass(i ? 'orange' : 'blue', .38)));
  const piston = group(g), steel = metal('#dfe5ee', .22); put(piston, rod(R - .02, .52), steel); for (const y of [.12, .2]) put(piston, ring(R - .02, .016), metal('dark', .4), [0, y, 0], [Math.PI / 2, 0, 0]); put(piston, rod(.1, R * 1.7), metal('brass'), [0, -.05, 0], [Math.PI / 2, 0, 0]);
  const con = group(g); put(con, block(.16, long, .16, .05), metal('copper', .3)); put(con, ring(.15, .055), metal('copper', .3), [0, -long / 2, 0]); put(con, ring(.12, .05), metal('copper', .3), [0, long / 2, 0]);
  const shaft = group(g, [0, -1.0, 0]); put(shaft, rod(.13, 1.5), metal('steel'), [0, 0, 0], [Math.PI / 2, 0, 0]);
  for (const z of [-.2, .2]) { put(shaft, block(.26, .72, .1, .05), metal('dark', .35), [0, .16, z]); put(shaft, rod(.36, .1), metal('dark', .35), [0, -.22, z], [Math.PI / 2, 0, 0]); } put(shaft, rod(.09, .5), metal('steel'), [0, crank, 0], [Math.PI / 2, 0, 0]);
  const wheel = put(shaft, new THREE.TorusGeometry(.62, .1, 18, 60), metal('#7d8798', .35), [0, 0, -.72]);
  const gas = put(g, rod(R - .04, 1), paint('blue', { opacity: .4, glow: .3, coat: 0 }), [0, 1, 0]); gas.castShadow = false;
  const fire = put(g, ball(.5), paint('orange', { opacity: .85, glow: 3.2, coat: 0 }), [0, 1.2, 0]); fire.castShadow = false; const lamp = new THREE.PointLight('#ff9a3d', 0, 5); lamp.position.set(0, 1.15, .5); g.add(lamp);
  const air = new Stream(g, ways[0], 12, .055, paint('blue', { glow: 1.2 })), smoke = new Stream(g, new THREE.CatmullRomCurve3([...ways[1].points].reverse()), 12, .06, paint('#b9a79a', { glow: .35 }));
  let angle = 0; const top = () => piston.position.y + .26;
  return {
    update(dt, t, p) {
      if (p.speed > .02) angle += dt * p.speed * 5; else { const goal = p.to * Math.PI, left = (((goal - angle) % T) + T) % T; angle += Math.min(left, Math.max(.25, left) * dt * 1.5); }
      const a = angle, c = ((a % T) + T) % T, x = Math.sin(a) * crank, y = -1.0 + Math.cos(a) * crank, h = y + Math.sqrt(long * long - x * x);
      piston.position.set(0, h, 0); con.position.set(x / 2, (y + h) / 2, 0); con.rotation.z = Math.asin(x / long); shaft.rotation.z = -a;
      const s = Math.PI, inn = c < s ? Math.sin(c) : 0, out = c > 3 * s ? Math.sin(c - 3 * s) : 0, squeeze = c > s && c < 2 * s ? (c - s) / s : 0, burn = c >= 2 * s && c < 3 * s ? 1 - (c - 2 * s) / s : 0;
      valves[0].position.y = 1.42 - .16 * Math.max(0, inn); valves[1].position.y = 1.42 - .16 * Math.max(0, out);
      const room = Math.max(.03, 1.42 - top()); gas.scale.y = room; gas.position.y = top() + room / 2; gas.material.color.set(burn ? '#ff7a2a' : out > 0 || c > 3 * s ? '#8d8078' : '#3d8bff').lerp(new THREE.Color('#ffd23d'), squeeze * .45); gas.material.emissive.copy(gas.material.color); gas.material.opacity = burn ? .55 : .32 + .3 * squeeze; gas.material.emissiveIntensity = burn ? 1.2 * burn : .25 + .3 * squeeze;
      fire.visible = burn > .25; fire.scale.set(1.05, clamp(room * .9, .1, 1.1), 1.05).multiplyScalar(.7 + .3 * burn + .05 * Math.sin(t * 40)); fire.position.y = 1.42 - room * .45; fire.material.opacity = burn * .85; lamp.intensity = burn * 26;
      air.move(dt, .9, c < s ? soft(inn * 1.6) : 0); smoke.move(dt, .9, c > 3 * s ? soft(out * 1.6) : 0);
    },
    spots: () => ({ piston: [piston, .16], cylinder: [V(-.72, .5, 0).add(g.position), .15], 'spark plug': [plug, .2], crankshaft: [shaft, .3], 'air and fuel': [V(-1.35, 2.1, 0), .2], smoke: [V(1.35, 2.1, 0), .2], fire: [fire, fire.visible ? .3 : 0], valves: [valves[0], .2] }),
  };
}
