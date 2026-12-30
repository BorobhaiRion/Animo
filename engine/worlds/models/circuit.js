// A battery, a switch, a lamp and the wire that joins them.
import { THREE, V, group, put, rod, ball, block, tube, curve, ring, paint, metal, glass, Stream, soft } from './kit.js';
export const hue = '#ffc53d';
export function build(scene) {
  const g = group(scene, [0, -.05, 0]); put(g, block(5.4, .2, 2.7, .1), paint('wood', { rough: .65 }), [0, -1.55, 0]);
  const bat = group(g, [-1.55, -1.02, .55]); put(bat, rod(.36, 1.45).rotateZ(Math.PI / 2), paint('#2d3c5a', { rough: .35, coat: .8 })); put(bat, new THREE.CylinderGeometry(.365, .365, .5, 40).rotateZ(Math.PI / 2), metal('copper', .3), [.48, 0, 0]); put(bat, rod(.13, .14).rotateZ(Math.PI / 2), metal('steel'), [.79, 0, 0]);
  const sign = (x, plus) => { put(bat, block(.22, .06, .03, .01), paint('white', { glow: .5 }), [x, 0, .37]); if (plus) put(bat, block(.06, .22, .03, .01), paint('white', { glow: .5 }), [x, 0, .37]); }; sign(.48, true); sign(-.5, false);
  const lamp = group(g, [1.35, -.15, -.35]); put(lamp, new THREE.LatheGeometry([[.0, -.62], [.2, -.62], [.24, -.5], [.3, -.32], [.62, .15], [.66, .45], [.56, .75], [.32, .98], [0, 1.06]].map(p => new THREE.Vector2(...p)), 60), glass('glass', .24)); put(lamp, rod(.24, .42), metal('steel', .3), [0, -.78, 0]); for (let i = 0; i < 4; i++) put(lamp, ring(.245, .03), metal('steel', .25), [0, -.92 + i * .1, 0], [Math.PI / 2, 0, 0]); put(lamp, rod(.4, .28, .34), paint('dark'), [0, -1.14, 0]);
  const coil = []; for (let k = 0; k <= 120; k++) coil.push(V(-.26 + .52 * k / 120, .32 + .045 * Math.sin(k * .95) + .1 * Math.sin(Math.PI * k / 120), .045 * Math.cos(k * .95))); const thread = put(lamp, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(coil), 300, .014, 8), paint('#ffb347', { glow: 0 })); for (const s of [-1, 1]) put(lamp, tube(curve([s * .06, -.6, 0], [s * .1, -.1, 0], [s * .26, .32, 0]), .014), metal('steel'));
  const halo = put(lamp, ball(.5), paint('#ffd98a', { opacity: .0, glow: 1.4, coat: 0 }), [0, .38, 0]); halo.castShadow = false; const light = new THREE.PointLight('#ffd08a', 0, 9); light.position.set(0, .4, .2); lamp.add(light);
  const sw = group(g, [-.1, -1.38, -.72]); put(sw, block(1.15, .12, .42, .04), paint('dark')); for (const s of [-1, 1]) put(sw, rod(.075, .22), metal('brass'), [s * .42, .14, 0]); const arm = group(sw, [-.42, .24, 0]); put(arm, block(.92, .06, .14, .02), metal('copper', .25), [.42, 0, 0]); put(arm, ball(.1), paint('red'), [.9, .06, 0]);
  const wires = [curve([-.75, -1.02, .55], [-.2, -1.1, .75], [.8, -1.32, .7], [1.35, -1.3, .25], [1.35, -1.2, -.05]), curve([1.35, -1.2, -.62], [1.1, -1.32, -.95], [.6, -1.3, -.85], [.32, -1.24, -.72]), curve([-.52, -1.24, -.72], [-1.3, -1.28, -.85], [-2.5, -1.25, -.4], [-2.6, -1.1, .3], [-2.28, -1.02, .55])]; wires.forEach((w, i) => put(g, tube(w, .05), paint(i === 1 ? '#3d6bd8' : '#d83d4a', { rough: .4, coat: .8 })));
  const whole = new THREE.CurvePath(); [wires[0], new THREE.LineCurve3(V(1.35, -1.2, -.05), V(1.35, -.6, -.3)), new THREE.LineCurve3(V(1.35, -.6, -.3), V(1.1, .18, -.3)), new THREE.LineCurve3(V(1.1, .18, -.3), V(1.6, .18, -.3)), new THREE.LineCurve3(V(1.6, .18, -.3), V(1.4, -.6, -.38)), new THREE.LineCurve3(V(1.4, -.6, -.38), V(1.35, -1.2, -.62)), wires[1], new THREE.LineCurve3(V(.32, -1.24, -.72), V(-.52, -1.24, -.72)), wires[2]].forEach(c => whole.add(c));
  const run = new Stream(g, new THREE.CatmullRomCurve3(whole.getSpacedPoints(120)), 46, .075, paint('yellow', { glow: 2.4 })); run.mesh.material.depthTest = false; run.mesh.renderOrder = 4;
  let flow = 0;
  return {
    update(dt, t, p) {
      arm.rotation.z = .6 * (1 - soft(p.closed)); const on = p.closed > .9 ? 1 : 0; flow += (on - flow) * Math.min(1, dt * 7); run.move(dt, -.075 * flow * p.push, p.electrons);
      const b = flow * p.push * (1 + .02 * Math.sin(t * 31)); thread.material.emissive.set('#ffb347'); thread.material.emissiveIntensity = 7 * b; halo.material.opacity = Math.min(.8, .75 * b); halo.scale.setScalar(.7 + .45 * b); halo.material.emissiveIntensity = 1.6 * b; light.intensity = 34 * b; g.rotation.y = -.12 + .1 * Math.sin(t * .4);
    },
    spots: p => ({ battery: [V(-1.55, -1.07, .55), .45], switch: [V(-.1, -1.15, -.72), .3], lamp: [V(1.35, .15, -.35), .7], wire: [V(-2.55, -1.2, 0), .1], electrons: [V(.75, -1.33, .72), p.electrons > .4 ? .1 : 0], filament: [V(1.35, .28, -.3), .2] }),
  };
}
