// What all models share: materials, shapes, light and a floor. Uses three.js (MIT licence, see ../three/LICENSE).
import * as THREE from './three/three.module.js';
export { THREE };
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, k) => a + (b - a) * k, soft = x => { x = clamp(x); return x * x * (3 - 2 * x); };
export const COLOR = { red: '#e5383b', blue: '#3d8bff', deep: '#2447a8', yellow: '#ffc53d', orange: '#ff8a3d', green: '#4cb944', leaf: '#3fa34d', steel: '#c3ccd8', dark: '#2c3444', brass: '#e0a93b', copper: '#d9824b', white: '#f4f6fb', wood: '#a06a3b', soil: '#5a3b28', skin: '#f1c9a8', pink: '#f48fb1', purple: '#8e6bd8', glass: '#bfe3ff' };

export function paint(color, o = {}) {
  const see = (o.opacity ?? 1) < 1, m = new THREE.MeshPhysicalMaterial({ color: COLOR[color] || color, roughness: o.rough ?? .42, metalness: o.metal ?? 0, clearcoat: o.coat ?? .35, clearcoatRoughness: .3, transparent: see, opacity: o.opacity ?? 1, side: o.both ? THREE.DoubleSide : THREE.FrontSide, depthWrite: !see });
  if (o.glow) { m.emissive = new THREE.Color(COLOR[o.glowColor || color] || o.glowColor || color); m.emissiveIntensity = o.glow * .42; }
  return m;
}
export const metal = (color = 'steel', rough = .28) => paint(color, { metal: .92, rough, coat: 0 });
export const glass = (color = 'glass', opacity = .22) => paint(color, { opacity, rough: .08, coat: 1, both: true });

export function put(parent, shape, material, at = [0, 0, 0], turn = [0, 0, 0], size = 1) {
  const m = new THREE.Mesh(shape, material);
  m.position.set(...at); m.rotation.set(...turn); Array.isArray(size) ? m.scale.set(...size) : m.scale.setScalar(size);
  m.castShadow = !(material.transparent && material.opacity < .6); m.receiveShadow = true;
  parent.add(m); return m;
}
export const group = (parent, at = [0, 0, 0]) => { const g = new THREE.Group(); g.position.set(...at); parent.add(g); return g; };
export const ball = (r = 1, n = 40) => new THREE.SphereGeometry(r, n, Math.round(n * .7));
export const rod = (r, h, top = r, n = 40) => new THREE.CylinderGeometry(top, r, h, n);
export const ring = (r, thick) => new THREE.TorusGeometry(r, thick, 20, 64);
export function block(w, h, d, r = .06) { // with soft edges, which catch the light
  r = Math.min(r, w / 2.2, h / 2.2, d / 2.2);
  const s = new THREE.Shape(), x = w / 2 - r, y = h / 2 - r, q = r * .5;
  s.moveTo(-x, -y - q); s.lineTo(x, -y - q); s.quadraticCurveTo(x + q, -y - q, x + q, -y); s.lineTo(x + q, y); s.quadraticCurveTo(x + q, y + q, x, y + q); s.lineTo(-x, y + q); s.quadraticCurveTo(-x - q, y + q, -x - q, y); s.lineTo(-x - q, -y); s.quadraticCurveTo(-x - q, -y - q, -x, -y - q);
  const g = new THREE.ExtrudeGeometry(s, { depth: d - r, bevelEnabled: true, bevelSize: r * .5, bevelThickness: r * .5, bevelSegments: 4, curveSegments: 6 });
  return g.translate(0, 0, -(d - r) / 2);
}
export const curve = (...p) => new THREE.CatmullRomCurve3(p.map(q => V(...q)), false, 'centripetal');
export const tube = (path, r, n = 80) => new THREE.TubeGeometry(path, n, r, 18, false);
export function cog(teeth, r, thick, hole = .25) {
  const s = new THREE.Shape(), step = Math.PI * 2 / teeth, h = Math.PI * r / teeth * .95;
  for (let i = 0; i < teeth; i++) for (const [a, d] of [[-.27, -.5], [-.15, .5], [.15, .5], [.27, -.5]]) { const t = (i + a) * step, q = r + d * h * 1.05; (i || a !== -.27 ? s.lineTo : s.moveTo).call(s, q * Math.cos(t), q * Math.sin(t)); }
  s.closePath();
  if (hole) { const p = new THREE.Path(); p.absarc(0, 0, r * hole * .5, 0, Math.PI * 2, true); s.holes.push(p); for (let i = 0; i < 5; i++) { const q = new THREE.Path(), a = i * Math.PI * .4; q.absarc(r * .56 * Math.cos(a), r * .56 * Math.sin(a), r * .17, 0, Math.PI * 2, true); s.holes.push(q); } }
  return new THREE.ExtrudeGeometry(s, { depth: thick, bevelEnabled: true, bevelSize: .02, bevelThickness: .02, bevelSegments: 2, curveSegments: 24 }).translate(0, 0, -thick / 2);
}

// Small balls that travel along a line, one after the other.
export class Stream {
  constructor(parent, path, count, r, material) { this.path = path; this.count = count; this.mesh = new THREE.InstancedMesh(ball(r, 14), material, count); this.mesh.frustumCulled = false; parent.add(this.mesh); this.at = 0; this.m = new THREE.Matrix4(); }
  move(dt, speed, seen) { // seen: from 0, none, to 1
    this.at += dt * speed; this.mesh.visible = seen > .02;
    for (let i = 0; i < this.count; i++) { const u = (((i / this.count + this.at) % 1) + 1) % 1, p = this.path.getPointAt(u), s = seen * soft(Math.min(u, 1 - u) * 14); this.m.makeScale(s, s, s).setPosition(p); this.mesh.setMatrixAt(i, this.m); }
    this.mesh.instanceMatrix.needsUpdate = true;
  }
}

export function studio(renderer, scene, hue) {
  const c = new THREE.Color(hue), room = new THREE.Scene(), lamp = (x, y, z, w, h, b, k = '#ffffff') => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(k).multiplyScalar(b), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); room.add(m); };
  room.add(new THREE.Mesh(new THREE.SphereGeometry(20, 24, 16), new THREE.MeshBasicMaterial({ color: c.clone().multiplyScalar(.12), side: THREE.BackSide })));
  lamp(0, 9, 2, 9, 6, 7); lamp(-9, 3, 4, 3, 8, 4.5); lamp(9, 2, 2, 2, 8, 3, hue); lamp(0, 2, 10, 10, 2, 1.6);
  const maker = new THREE.PMREMGenerator(renderer); scene.environment = maker.fromScene(room, .03).texture; scene.environmentIntensity = .75;
  // The wall is one picture, so it costs nothing.
  const paper = document.createElement('canvas'); paper.width = 1024; paper.height = 640; const x = paper.getContext('2d'), css = (k, a = 1) => { const q = c.clone().multiplyScalar(k); return `rgba(${q.r * 255 | 0},${q.g * 255 | 0},${q.b * 255 | 0},${a})`; };
  x.fillStyle = '#070b18'; x.fillRect(0, 0, 1024, 640); let g = x.createRadialGradient(512, 300, 10, 512, 300, 560); g.addColorStop(0, css(.55)); g.addColorStop(.45, css(.25)); g.addColorStop(1, 'rgba(7,11,24,0)'); x.fillStyle = g; x.fillRect(0, 0, 1024, 640);
  for (let i = 0; i < 26; i++) { const f = n => { const s = Math.sin(i * 91.7 + n * 17.3) * 43758.5; return s - Math.floor(s); }; const X = f(1) * 1024, Y = f(2) * 520, r = 12 + 46 * f(3); g = x.createRadialGradient(X, Y, r * .5, X, Y, r); g.addColorStop(0, css(1, .05)); g.addColorStop(.85, css(1.2, .11)); g.addColorStop(1, css(1, 0)); x.fillStyle = g; x.beginPath(); x.arc(X, Y, r, 0, 7); x.fill(); }
  const wall = new THREE.CanvasTexture(paper); wall.colorSpace = THREE.SRGBColorSpace; scene.background = wall;
  const key = new THREE.DirectionalLight('#fff4e6', 2.6); key.position.set(-3.5, 6, 4.5); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 6; key.shadow.bias = -.0004; key.shadow.normalBias = .02;
  Object.assign(key.shadow.camera, { left: -5, right: 5, top: 5, bottom: -5, near: 1, far: 18 }); scene.add(key, key.target);
  const rim = new THREE.DirectionalLight(hue, 1.5); rim.position.set(4, 3, -4); scene.add(rim, new THREE.HemisphereLight('#cfe0ff', '#1a2038', .55));
  // The floor gets lost in the dark, so there is no edge.
  const round = document.createElement('canvas'); round.width = round.height = 256; const y = round.getContext('2d'), out = y.createRadialGradient(128, 128, 14, 128, 128, 128); out.addColorStop(0, '#fff'); out.addColorStop(.35, '#999'); out.addColorStop(1, '#000'); y.fillStyle = out; y.fillRect(0, 0, 256, 256);
  const floor = new THREE.Mesh(new THREE.CircleGeometry(6.5, 64), new THREE.MeshPhysicalMaterial({ color: c.clone().multiplyScalar(.22), roughness: .55, metalness: 0, envMapIntensity: .25, transparent: true, alphaMap: new THREE.CanvasTexture(round) })); floor.rotation.x = -Math.PI / 2; floor.position.y = -1.75; floor.receiveShadow = true; scene.add(floor);
  return { key, rim, floor };
}
