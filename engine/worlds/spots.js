// Where each thing is, so that a label can point at it: the middle and the size in the world, and then on the picture.
function project([x, y, z, r], p, W, H) {
  if (!(r > .015)) return null;
  const cp = Math.cos(p.pitch), eye = [p.tx + p.dist * Math.sin(p.yaw) * cp, p.ty + p.dist * Math.sin(p.pitch), p.tz + p.dist * Math.cos(p.yaw) * cp];
  const f = [p.tx - eye[0], p.ty - eye[1], p.tz - eye[2]].map(v => v / p.dist), l = Math.hypot(f[0], f[2]), rt = [-f[2] / l, 0, f[0] / l], up = [rt[1] * f[2] - rt[2] * f[1], rt[2] * f[0] - rt[0] * f[2], rt[0] * f[1] - rt[1] * f[0]];
  const d = [x - eye[0], y - eye[1], z - eye[2]], dot = a => a[0] * d[0] + a[1] * d[1] + a[2] * d[2], far = dot(f);
  if (far < .15) return null;
  const s = Math.min(W / 1.55, H) / 2, k = p.lens * s / far;
  return [+((W / 2 + dot(rt) * k) / W).toFixed(4), +((H / 2 + dot(up) * k + .03 * s) / H).toFixed(4), +(r * k / H).toFixed(4)]; // from the left, from below, and the size compared with the height
}
const wave0 = (x, t, p) => p.tide + p.wave * .3 * Math.sin(x * .5 + t * 1.1);
const sunAt = p => { const c = Math.cos(p.pitch), eye = [p.tx + p.dist * Math.sin(p.yaw) * c, Math.max(p.ty + p.dist * Math.sin(p.pitch), 0), p.tz + p.dist * Math.cos(p.yaw) * c], s = [-.46, Math.sin(p.sun), -.75 * Math.cos(p.sun) - .02], l = Math.hypot(...s); return [...eye.map((v, i) => v + 30 * s[i] / l), 1.3]; };
const SPOTS = {
  studio: () => ({}),
  model: (t, p, b, places) => places,
  space: (t, p, b) => { const s = Object.fromEntries(['Sun', 'Earth', 'Moon', 'Mars', 'Jupiter', 'Saturn', 'Venus', 'Mercury', 'black hole'].map((n, i) => [n, b[i]])); s['black hole'] = [...b[8].slice(0, 3), b[8][3] * 2.6];
    if (p.night > .5 && s.Earth[3]) { const e = s.Earth, S = s.Sun[3] > .02 ? [s.Sun[0] - e[0], s.Sun[1] - e[1], s.Sun[2] - e[2]] : [p.lx, p.ly, p.lz], l = Math.hypot(...S); s.day = [e[0] + S[0] / l * e[3] * .72, e[1] + S[1] / l * e[3] * .72 + .2 * e[3], e[2] + S[2] / l * e[3] * .72, .16 * e[3]]; s.night = [e[0] - S[0] / l * e[3] * .72, e[1] - S[1] / l * e[3] * .72 + .2 * e[3], e[2] - S[2] / l * e[3] * .72, .16 * e[3]]; }
    if (p.axis > .3) s.axis = [s.Earth[0] + Math.sin(p.tilt) * s.Earth[3] * 1.4, Math.cos(p.tilt) * s.Earth[3] * 1.4 + s.Earth[1], s.Earth[2], .06]; return s; },
  blood: (t, p) => ({ 'red blood cell': [p.redx, p.redy, .1, .8 * p.redone], 'white blood cell': [p.whitex, p.whitey, -.1, 1.02 * p.white], [p.bacteria > .5 ? 'bacteria' : 'virus']: [p.foex, p.foey, 0, p.foes > .3 ? .35 + .05 * Math.min(9, p.foes) : 0], 'fat': [0, -1.75, .3, p.fat > .3 ? .3 : 0], 'wound': [2.5, .2, 0, p.wound > .3 && p.clot < .4 ? .7 : 0], 'clot': [2.15, .2, 0, .75 * p.clot], 'vessel wall': [-2.4, 1.1, -1.4, p.wall > .5 ? .25 : 0] }),
  sea: (t, p) => ({ whale: [p.whalex, p.whaley, .2, .75 * p.whale], iceberg: [p.bergx, .55 * p.ice, -1, .62 * p.ice], 'ice under water': [p.bergx, -1.55 * p.ice, -1, p.ty < .8 ? .9 * p.ice : 0], boat: [p.boatx, wave0(p.boatx, t, p) + .35, 0, .8 * p.boat], coral: [.35, p.floorat + .75, .6, p.reef > .3 ? .5 : 0], fish: [.2, -1.9, .3, p.fish > .4 ? .5 : 0], 'sea floor': [-1.6, p.floorat + .25, .2, p.floorseen > .5 ? .2 : 0], 'sea level': [p.pole > .5 ? 1.25 : 2.1, p.tide, .35, p.level > .5 ? .14 : 0] }),
  land: (t, p) => ({ cloud: [p.cloudx, 2.65, -2.2, 1.0 * p.cloud], volcano: [p.volx, 1.0, -3.6, p.volcano > .5 ? .8 : 0], lava: [p.volx + .35, 1.25, -3.3, p.lava > .4 ? .3 : 0], ash: [p.volx + .6, 4.0, -4.2, p.smoke > .4 ? .6 : 0], river: [.1, -.6, .4, p.river > .5 ? .3 : 0], mountain: [-1.6, 2.0, -6.5, p.mountains > .6 && p.volcano < .3 ? .6 : 0],
    Sun: Math.sin(p.sun) > .05 && p.grey < .5 ? sunAt(p) : [0, 0, 0, 0], rain: [.95 * p.cloudx + .5, .9, -1.6, p.rain > .4 ? .35 : 0] }),
  grains: (t, p, b, first) => { const s = { particles: first.a || [0, 0, 0, 0] }; if (first.b && p.second > .05) s['other particles'] = first.b; if (first.e) s.electrons = first.e; if (p.box > .5) s.lid = [1.5, p.lid, 1.2, .12]; return s; },
};
