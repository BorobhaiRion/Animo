// Draws one world picture by picture and hands each one to the program. It never uses the clock, so the same job always gives the same video.
const canvas = document.getElementById('c'), send = (where, body) => fetch(location.pathname.replace(/page$/, '') + where, { method: 'POST', body });
const get = async name => (await fetch(name)).text();
const mix = (a, b, k) => a + (b - a) * k, ease = x => { x = Math.min(1, Math.max(0, x)); return x * x * x * (x * (6 * x - 15) + 10); };

function program(g, vertex, fragment) {
  const p = g.createProgram();
  for (const [kind, source] of [[g.VERTEX_SHADER, vertex], [g.FRAGMENT_SHADER, fragment]]) {
    const s = g.createShader(kind); g.shaderSource(s, source); g.compileShader(s);
    if (!g.getShaderParameter(s, g.COMPILE_STATUS)) throw new Error(g.getShaderInfoLog(s));
    g.attachShader(p, s);
  }
  g.linkProgram(p);
  if (!g.getProgramParameter(p, g.LINK_STATUS)) throw new Error(g.getProgramInfoLog(p));
  return p;
}

const FULL = `#version 300 es
in vec2 q;void main(){gl_Position=vec4(q,0,1);}`;

(async () => {
  try {
    const job = JSON.parse(await get('job')), { world, moments, width: W, height: H, fps, frames } = job;
    canvas.width = W; canvas.height = H;
    const g = canvas.getContext('webgl2', { alpha: false, antialias: world.shader === 'model', preserveDrawingBuffer: true, powerPreference: 'high-performance' });
    if (!g) throw new Error('This PC cannot draw 3D.');
    const about = g.getExtension('WEBGL_debug_renderer_info');
    await send('log', about ? g.getParameter(about.UNMASKED_RENDERER_WEBGL) : '');
    const names = Object.keys(world.base), bodies = world.bodies || [];
    const state = look => { const l = world.looks[look] || {}, b = l.bodies || {}; return { n: names.map(k => (l.set || {})[k] ?? world.base[k]), b: bodies.map(k => b[k] || null) }; };
    const seen = moments.map(m => state(m[1])), near = [1, .8, 1.12, .9], aside = [0, .32, -.3, .16];
    // The same look for several sentences: the camera comes closer or goes around it, so there is something new to see.
    let again = 0; const [D, Y] = ['dist', 'yaw'].map(k => names.indexOf(k));
    moments.forEach((m, i) => { again = i && m[1] === moments[i - 1][1] ? again + 1 : 0; seen[i].n[D] *= near[again % 4]; seen[i].n[Y] += aside[again % 4]; });
    const sums = Object.entries(world.sums || {});
    // A thing that is not in a look shrinks away where it is, and does not fly through the middle.
    for (const i of bodies.keys()) seen.forEach((s, k) => { if (!s.b[i]) { const other = [...seen.slice(0, k).reverse(), ...seen.slice(k)].find(o => o.b[i] && o.b[i][3]); s.b[i] = other ? [...other.b[i].slice(0, 3), 0] : [0, 0, 0, 0]; } });
    const total = Object.fromEntries(sums.map(([k]) => [k, 0]));
    const turned = { turn: 0, moonturn: 0 };
    const at = t => {
      let n = [...seen[0].n], b = seen[0].b.map(x => [...x]);
      for (let k = 1; k < seen.length; k++) { const e = ease((t - moments[k][0]) / 1.9); if (e > 0) { n = n.map((v, i) => mix(v, seen[k].n[i], e)); b = b.map((v, i) => v.map((x, j) => mix(x, seen[k].b[i][j], e))); } }
      const p = Object.fromEntries(names.map((k, i) => [k, n[i]]));
      for (const [k, from] of sums) { total[k] += (p[from] ?? 0) / fps; }
      const values = { ...p, ...total };
      if (bodies.length) { // the planets go around the Sun, and the Moon around the Earth
        const home = (a, v) => v > .02 ? a + v / fps : Math.atan2(Math.sin(a), Math.cos(a)) * Math.exp(-4 / fps); // a close-up begins where the planet belongs
        turned.turn = home(turned.turn, p.turn); turned.moonturn = home(turned.moonturn, p.moonturn);
        const [sun, earth] = [b[0], b[1]], spin = (v, c, a) => { const x = v[0] - c[0], z = v[2] - c[2]; return [c[0] + x * Math.cos(a) + z * Math.sin(a), v[1], c[2] - x * Math.sin(a) + z * Math.cos(a), v[3]]; };
        const moon = [b[2][0] - earth[0], b[2][1] - earth[1], b[2][2] - earth[2]], rate = [0, 1, 0, .62, .3, .2, 1.45, 2.1];
        for (const i of [1, 3, 4, 5, 6, 7]) b[i] = spin(b[i], sun, turned.turn * rate[i]);
        b[2] = spin([b[1][0] + moon[0], b[1][1] + moon[1], b[1][2] + moon[2], b[2][3]], b[1], turned.moonturn);
      }
      const drift = 1 + .035 * Math.sin(t * .21);  // the camera never stands quite still
      values.yaw += .05 * Math.sin(t * .17); values.dist *= drift;
      return [values, b];
    };
    const draw = world.shader === 'grains' ? await grains(g, W, H) : world.shader === 'model' ? await model(g, W, H, world.model) : await shader(g, W, H, world, names, sums);
    let last = Promise.resolve();
    const spots = [], bytes = new Uint8Array(W * H * 4);
    for (let i = 0; i < frames; i++) {
      const t = i / fps, [p, b] = at(t);
      const more = draw(t, p, b);
      g.readPixels(0, 0, W, H, g.RGBA, g.UNSIGNED_BYTE, bytes);
      await last; last = send("picture/" + i, bytes.slice()); // the next one is drawn while this one is saved
      spots.push(Object.fromEntries(Object.entries(SPOTS[world.shader](t, p, b, more)).map(([k, s]) => [k, project(s, p, W, H)]).filter(([, s]) => s)));
    }
    await last; await send("done", JSON.stringify(spots));
  } catch (e) { await send('failed', String(e && e.message || e).slice(0, 900)); }
})();

async function shader(g, W, H, world, names, sums) {
  const all = [...new Set([...names, ...sums.map(s => s[0])])];
  const source = await get('common.glsl') + all.map((k, i) => `#define ${k} P[${i}]\n`).join('') + await get(world.shader + '.glsl') + '\n' + await get('end.glsl');
  const p = program(g, FULL, source); g.useProgram(p);
  g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW);
  const q = g.getAttribLocation(p, 'q'); g.enableVertexAttribArray(q); g.vertexAttribPointer(q, 2, g.FLOAT, false, 0, 0);
  // Drawn a little smaller and then scaled up. Nobody sees it behind the characters, and it takes almost half the time.
  const w = Math.round(W * .75), h = Math.round(H * .75), frame = g.createFramebuffer(), sheet = g.createRenderbuffer();
  g.bindRenderbuffer(g.RENDERBUFFER, sheet); g.renderbufferStorage(g.RENDERBUFFER, g.RGBA8, w, h);
  g.bindFramebuffer(g.FRAMEBUFFER, frame); g.framebufferRenderbuffer(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.RENDERBUFFER, sheet);
  g.uniform2f(g.getUniformLocation(p, 'R'), w, h);
  const [T, P, B] = ['T', 'P', 'B'].map(k => g.getUniformLocation(p, k)), numbers = new Float32Array(64), places = new Float32Array(48);
  return (t, v, b) => {
    all.forEach((k, i) => { numbers[i] = v[k]; }); b.forEach((x, i) => places.set(x, 4 * i));
    g.uniform1f(T, t); g.uniform1fv(P, numbers); if (B) g.uniform4fv(B, places);
    // In strips, so Windows never thinks that the graphics chip hangs.
    g.bindFramebuffer(g.FRAMEBUFFER, frame); g.viewport(0, 0, w, h); g.enable(g.SCISSOR_TEST);
    for (let i = 0; i < 6; i++) { const y = Math.floor(h * i / 6); g.scissor(0, y, w, Math.floor(h * (i + 1) / 6) - y); g.drawArrays(g.TRIANGLES, 0, 3); g.flush(); }
    g.disable(g.SCISSOR_TEST); g.bindFramebuffer(g.READ_FRAMEBUFFER, frame); g.bindFramebuffer(g.DRAW_FRAMEBUFFER, null);
    g.blitFramebuffer(0, 0, w, h, 0, 0, W, H, g.COLOR_BUFFER_BIT, g.LINEAR); g.bindFramebuffer(g.FRAMEBUFFER, null);
  };
}

// Thousands of balls in a glass box: solid, liquid and gas, hot and cold, one kind or two.
async function grains(g, W, H) {
  const back = program(g, FULL, `#version 300 es
precision highp float;uniform vec2 R;uniform float heat;out vec4 o;void main(){vec2 u=(2.*gl_FragCoord.xy-R)/R.y;vec3 c=mix(vec3(.03,.05,.13),vec3(.09,.16,.32),smoothstep(1.7,.1,length(u-vec2(0.,.1))));c=mix(c,mix(vec3(.12,.03,.04),vec3(.38,.15,.08),smoothstep(1.7,.1,length(u-vec2(0.,-.3)))),heat*.75);
float y=gl_FragCoord.y/R.y;c*=1.-.5*smoothstep(.27,.06,y);c*=1.-.4*smoothstep(.8,.97,y);o=vec4(pow(c,vec3(.9)),1.);gl_FragDepth=1.;}`);
  const ball = program(g, `#version 300 es
in vec2 q;in vec4 ball;in vec3 tint;uniform mat3 view;uniform vec3 eye;uniform vec2 lens;out vec2 v;out vec3 c;out float near;
void main(){vec3 p=view*(ball.xyz-eye);v=q;c=tint;near=-p.z;vec2 s=(p.xy+q*ball.w)*lens;gl_Position=vec4(s+vec2(0.,.03*-p.z),(-p.z-.5)*(-p.z)/40.*2.-(-p.z),-p.z);}`, `#version 300 es
precision highp float;in vec2 v;in vec3 c;in float near;out vec4 o;void main(){float r=dot(v,v);if(r>1.)discard;vec3 n=vec3(v,sqrt(1.-r));vec3 L=normalize(vec3(-.5,.75,.6));float d=max(dot(n,L),0.);vec3 k=c*(.26+.85*d)+c*.5*pow(1.-n.z,2.)+vec3(1.)*pow(max(dot(reflect(-L,n),vec3(0,0,1)),0.),32.)*.55;
k*=mix(1.,.5,smoothstep(6.,14.,near));k*=smoothstep(1.,.9,r);o=vec4(pow(k,vec3(.88)),1.);}`);
  const line = program(g, `#version 300 es
in vec3 e;uniform mat3 view;uniform vec3 eye;uniform vec2 lens;void main(){vec3 p=view*(e-eye);gl_Position=vec4(p.xy*lens+vec2(0.,.03*-p.z),-p.z*.2,-p.z);}`, `#version 300 es
precision highp float;uniform vec4 k;out vec4 o;void main(){o=k;}`);
  const N = 420, E = 60, most = 3 * N + E, data = new Float32Array(most * 7), rnd = n => { const s = Math.sin(n * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };
  const buffer = (d, how) => { const b = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, b); g.bufferData(g.ARRAY_BUFFER, d, how); return b; };
  const quad = buffer(new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), g.STATIC_DRAW), full = buffer(new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW), inst = buffer(data.byteLength, g.DYNAMIC_DRAW), edge = buffer(new Float32Array(400), g.DYNAMIC_DRAW);
  const use = (p, name, b, n, step = 0, stride = 0, from = 0) => { const a = g.getAttribLocation(p, name); g.bindBuffer(g.ARRAY_BUFFER, b); g.enableVertexAttribArray(a); g.vertexAttribPointer(a, n, g.FLOAT, false, stride, from); g.vertexAttribDivisor(a, step); };
  const off = () => { for (let i = 0; i < 4; i++) { g.disableVertexAttribArray(i); g.vertexAttribDivisor(i, 0); } };
  const tri = (x, a) => { const m = ((x % (4 * a)) + 4 * a) % (4 * a); return m < 2 * a ? m - a : 3 * a - m; };
  g.viewport(0, 0, W, H); g.enable(g.DEPTH_TEST); g.depthFunc(g.LEQUAL);
  const COLD = [.25, .6, 1], WARM = [1, .8, .5], HOT = [1, .32, .12], OTHER = [1, .78, .2];
  return (t, p) => {
    const count = Math.round(Math.min(N, p.count)), X = 2.5, Z = 1.25, top = p.lid, low = -1.6, high = top - low, r0 = .165 * (p.size || 1), first = {};
    const across = 12, deep = 5; let n = 0;
    const put = (x, y, z, r, c) => { data.set([x, y, z, r, c[0], c[1], c[2]], 7 * n++); };
    for (let i = 0; i < count; i++) {
      const second = rnd(i + 900) < p.second, layer = across * deep, ix = i % across, iz = Math.floor(i / across) % deep, iy = Math.floor(i / layer), a = rnd(i), b = rnd(i + 300), d = rnd(i + 600);
      const shake = .012 + .075 * p.heat, j = k => shake * Math.sin(t * (17 + 6 * rnd(i + k)) + 40 * rnd(i + k + 50));
      const s = [(ix - (across - 1) / 2) * .345 + j(1), low + .18 + iy * .335 + j(2), (iz - (deep - 1) / 2) * .4 + j(3)];
      const w = .22 + .3 * p.heat, m = p.travel, q = [Math.min(X - r0, Math.max(r0 - X, s[0] * 1.17 + w * Math.sin(m * (.7 + .5 * a) + 40 * b))), low + r0 + (iy * .33 + .16 * Math.sin(m * (.9 + .4 * b) + 30 * d) + .16) * .93, Math.min(Z, Math.max(-Z, s[2] * 1.2 + w * Math.cos(m * (.6 + .5 * d) + 40 * a)))];
      const half = p.apart, xr = X - r0, side = second ? 1 : -1, gx = tri((a * 4 - 2) * X + m * (1.1 + 1.5 * b) * (d > .5 ? 1 : -1), xr), gasx = mix(gx, side * (.12 + r0) + side * Math.abs(gx) * (xr - .3) / xr, half);
      const gas = [gasx, low + r0 + (high / 2 - r0) * (1 + tri((b * 4 - 2) + m * (.5 + .8 * d) * (a > .5 ? 1 : -1), 1)), tri((d * 4 - 2) * Z + m * (.7 + a) * (b > .5 ? 1 : -1), Z)];
      const sum = Math.max(1e-6, p.solid + p.liquid + p.gas), at = [0, 1, 2].map(k => (p.solid * s[k] + p.liquid * q[k] + p.gas * gas[k]) / sum), h = Math.min(1, p.heat) * 2, warm = COLD.map((c, k) => h < 1 ? mix(c, WARM[k], h * h) : mix(WARM[k], HOT[k], h - 1)), colour = second ? OTHER : p.molecule > .5 ? [.95, .22, .22] : warm;
      at[1] = Math.min(at[1], top - r0);
      put(...at, r0, colour);
      if (!first[second ? 'b' : 'a'] || at[2] > .7 && first[second ? 'b' : 'a'][2] < .7) first[second ? 'b' : 'a'] = [...at, r0];
      if (p.molecule > .01) for (const k of [-1, 1]) { const an = 1.9 * p.travel * (.3 + a) + 9 * b + k * .91, ti = d * 6; put(at[0] + r0 * 1.02 * Math.cos(an), at[1] + r0 * 1.02 * Math.sin(an) * Math.cos(ti), at[2] + r0 * 1.02 * Math.sin(an) * Math.sin(ti), r0 * .58 * p.molecule, [.95, .96, 1]); }
    }
    if (p.electrons > .01) for (let i = 0; i < E; i++) { const x = ((rnd(i + 70) * 5 + p.drift * (.8 + .5 * rnd(i + 80))) % 5) - 2.5, y = low + .35 + rnd(i + 90) * .95 + .09 * Math.sin(t * 9 + i), z = (rnd(i + 95) - .5) * 2 + .09 * Math.cos(t * 8 + i); put(x, y, z, .07 * p.electrons, [1, .95, .3]); if (i === 7) first.e = [x, y, z, .07]; }
    const cp = Math.cos(p.pitch), eye = [p.tx + p.dist * Math.sin(p.yaw) * cp, p.ty + p.dist * Math.sin(p.pitch), p.tz + p.dist * Math.cos(p.yaw) * cp], f = [p.tx - eye[0], p.ty - eye[1], p.tz - eye[2]].map(v => v / p.dist), l = Math.hypot(f[0], f[2]), rt = [-f[2] / l, 0, f[0] / l], up = [rt[1] * f[2] - rt[2] * f[1], rt[2] * f[0] - rt[0] * f[2], rt[0] * f[1] - rt[1] * f[0]];
    const view = [rt[0], up[0], -f[0], rt[1], up[1], -f[1], rt[2], up[2], -f[2]], s = Math.min(W / 1.55, H), lens = [p.lens * s / W, p.lens * s / H];
    g.clear(g.DEPTH_BUFFER_BIT); off(); g.useProgram(back); use(back, 'q', full, 2); g.uniform2f(g.getUniformLocation(back, 'R'), W, H); g.uniform1f(g.getUniformLocation(back, 'heat'), Math.min(1, p.heat)); g.drawArrays(g.TRIANGLES, 0, 3);
    const see = q => { g.useProgram(q); g.uniformMatrix3fv(g.getUniformLocation(q, 'view'), false, view); g.uniform3fv(g.getUniformLocation(q, 'eye'), eye); g.uniform2fv(g.getUniformLocation(q, 'lens'), lens); };
    off(); see(ball); use(ball, 'q', quad, 2); g.bindBuffer(g.ARRAY_BUFFER, inst); g.bufferSubData(g.ARRAY_BUFFER, 0, data.subarray(0, 7 * n)); use(ball, 'ball', inst, 4, 1, 28, 0); use(ball, 'tint', inst, 3, 1, 28, 16); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, n);
    if (p.box > .01) { // the glass box and its lid
      const c = [], v = (x, y, z) => [x * (X + .03), y ? top + .02 : low - .02, z * (Z + .17)], seg = (a, b) => c.push(...a, ...b);
      for (const y of [0, 1]) for (const [a, b] of [[[-1, -1], [1, -1]], [[1, -1], [1, 1]], [[1, 1], [-1, 1]], [[-1, 1], [-1, -1]]]) seg(v(a[0], y, a[1]), v(b[0], y, b[1]));
      for (const x of [-1, 1]) for (const z of [-1, 1]) seg(v(x, 0, z), v(x, 1, z));
      if (p.apart > .5) { const w = (x, y, z) => [x, y ? top : low, z * (Z + .17)]; seg(w(0, 0, -1), w(0, 1, -1)); seg(w(0, 0, 1), w(0, 1, 1)); seg(w(0, 1, -1), w(0, 1, 1)); seg(w(0, 0, -1), w(0, 0, 1)); }
      off(); see(line); g.bindBuffer(g.ARRAY_BUFFER, edge); g.bufferSubData(g.ARRAY_BUFFER, 0, new Float32Array(c)); use(line, 'e', edge, 3); g.uniform4f(g.getUniformLocation(line, 'k'), .75 * p.box, .87 * p.box, p.box, 1); g.drawArrays(g.LINES, 0, c.length / 3);
      // the lid is a plate one can see through
      const plate = [v(-1, 1, -1), v(1, 1, -1), v(-1, 1, 1), v(1, 1, 1)].flat(); g.bufferSubData(g.ARRAY_BUFFER, 0, new Float32Array(plate)); g.enable(g.BLEND); g.blendFunc(g.SRC_ALPHA, g.ONE_MINUS_SRC_ALPHA); g.uniform4f(g.getUniformLocation(line, 'k'), .6, .75, .9, .22 * p.box); g.drawArrays(g.TRIANGLE_STRIP, 0, 4); g.disable(g.BLEND);
    }
    return first;
  };
}

// Things with real light and shadows, built with three.js. Each one is a module in models/.
async function model(g, W, H, name) {
  const { THREE, studio } = await import('./kit.js'), { build, hue } = await import(`./${name}.js`);
  const renderer = new THREE.WebGLRenderer({ canvas, context: g, antialias: true }), scene = new THREE.Scene(), s = Math.min(W / 1.55, H);
  renderer.setSize(W, H, false); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05; renderer.autoClear = false;
  const stage = studio(renderer, scene, hue), thing = build(scene, stage), camera = new THREE.PerspectiveCamera(50, W / H, .1, 60), place = new THREE.Vector3();
  // Darker edges above and below, so white words can always be read.
  const paper = document.createElement('canvas'); paper.width = 4; paper.height = 256; const x = paper.getContext('2d'), fade = x.createLinearGradient(0, 0, 0, 256);
  [[0, .5], [.2, 0], [.73, 0], [.94, .62], [1, .62]].forEach(([a, b]) => fade.addColorStop(a, `rgba(4,6,14,${b})`)); x.fillStyle = fade; x.fillRect(0, 0, 4, 256);
  const front = new THREE.Scene(), flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); front.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(paper), transparent: true, depthTest: false, toneMapped: false })));
  let last = null;
  return (t, p) => {
    thing.update(last === null ? 0 : t - last, t, p); last = t;
    const c = Math.cos(p.pitch); camera.position.set(p.tx + p.dist * Math.sin(p.yaw) * c, p.ty + p.dist * Math.sin(p.pitch), p.tz + p.dist * Math.cos(p.yaw) * c); camera.lookAt(p.tx, p.ty, p.tz);
    camera.fov = 2 * Math.atan(H / s / p.lens) * 180 / Math.PI; camera.setViewOffset(W, H, 0, .015 * s, W, H); camera.updateProjectionMatrix();
    renderer.clear(); renderer.render(scene, camera); renderer.render(front, flat);
    return Object.fromEntries(Object.entries(thing.spots(p)).map(([k, [o, size]]) => { o.isObject3D ? o.getWorldPosition(place) : place.copy(o); return [k, [place.x, place.y, place.z, size]]; }));
  };
}
