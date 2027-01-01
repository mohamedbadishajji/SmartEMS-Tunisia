// Maquette 3D de Tunis : chaque trait est une vraie rue. Unités : kilomètres, x vers l’est, z vers le sud.
const THREE_URL = CDN + "three@0.185.1/build/three.module.min.js";

const LINE_VERTEX = `
attribute vec2 a; attribute vec2 b; attribute vec2 t;
uniform vec2 uRes; uniform float uMin, uWorld, uFocal, uLift, uCap;
varying vec2 vPos; varying float vT; varying float vW;
void main() {
  vec4 A = projectionMatrix * viewMatrix * vec4(a.x, uLift, a.y, 1.0);
  vec4 B = projectionMatrix * viewMatrix * vec4(b.x, uLift, b.y, 1.0);
  vec2 pa = a, pb = b; float ta = t.x, tb = t.y; const float n = 0.02;
  if (A.w < n && B.w < n) { gl_Position = vec4(0.0, 0.0, 9.0, 1.0); return; }
  if (A.w < n) { float k = (n - A.w) / (B.w - A.w); A = mix(A, B, k); pa = mix(a, b, k); ta = mix(ta, tb, k); }
  else if (B.w < n) { float k = (n - B.w) / (A.w - B.w); B = mix(B, A, k); pb = mix(b, a, k); tb = mix(tb, ta, k); }
  vec2 d = B.xy / B.w * uRes - A.xy / A.w * uRes; float len = length(d);
  d = len > 0.0001 ? d / len : vec2(1.0, 0.0);
  bool first = position.x < 0.5;
  vec4 P = first ? A : B; vPos = first ? pa : pb; vT = first ? ta : tb; vW = P.w;
  float px = max(uMin, uWorld * uFocal / P.w);
  vec2 off = vec2(-d.y, d.x) * position.y + d * (first ? -uCap : uCap);
  P.xy += off * px / uRes * P.w;
  gl_Position = P;
}`;
const LINE_FRAGMENT = `
uniform vec3 uColor, uBg, uWaveColor; uniform vec2 uWaveAt, uCenter;
uniform float uAlpha, uFogA, uFogB, uReveal, uWaveR, uWave, uFrom, uTo;
varying vec2 vPos; varying float vT; varying float vW;
void main() {
  if (distance(vPos, uCenter) > uReveal || vT < uFrom || vT > uTo) discard;
  float r = distance(vPos, uWaveAt);
  float ring = uWave * smoothstep(uWaveR - 1.8, uWaveR, r) * step(r, uWaveR);
  float fog = smoothstep(uFogA, uFogB, vW);
  gl_FragColor = vec4(mix(uColor, uWaveColor, ring), mix(uAlpha, 1.0, ring) * (1.0 - fog));
  #include <colorspace_fragment>
}`;

async function buildCity(canvas, app, story) {
  const [THREE, bytes] = await Promise.all([import(THREE_URL), fetch(asset("city.bin")).then((r) => r.arrayBuffer())]);
  await Promise.allSettled([document.fonts.load("800 90px Archivo"), document.fonts.load("600 90px 'Noto Kufi Arabic'", "إسعاف")]);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  const scene = new THREE.Scene(), models = new THREE.Scene(), camera = new THREE.PerspectiveCamera(36, 1, 0.02, 80);
  const common = { uRes: { value: new THREE.Vector2() }, uFocal: { value: 1 }, uBg: { value: new THREE.Color() },
    uFogA: { value: 20 }, uFogB: { value: 34 }, uReveal: { value: 0 }, uCenter: { value: new THREE.Vector2(1.5, 0) },
    uWaveAt: { value: new THREE.Vector2() }, uWaveR: { value: 0 }, uWave: { value: 0 }, uWaveColor: { value: new THREE.Color() } };
  const trash = [];

  // Un seul dessin par lot de segments, avec une épaisseur en pixels ou en mètres.
  function lines(ab, times, { min, world, alpha, lift = 0, cap = 0, order = 0 }) {
    const g = new THREE.InstancedBufferGeometry(), count = ab.length / 4;
    g.setAttribute("position", new THREE.Float32BufferAttribute([0, -1, 0, 0, 1, 0, 1, -1, 0, 1, 1, 0], 3));
    g.setIndex([0, 2, 1, 1, 2, 3]);
    const pair = new THREE.InstancedInterleavedBuffer(ab, 4);
    g.setAttribute("a", new THREE.InterleavedBufferAttribute(pair, 2, 0));
    g.setAttribute("b", new THREE.InterleavedBufferAttribute(pair, 2, 2));
    g.setAttribute("t", new THREE.InstancedBufferAttribute(times || new Float32Array(count * 2), 2));
    g.instanceCount = count;
    const m = new THREE.ShaderMaterial({ vertexShader: LINE_VERTEX, fragmentShader: LINE_FRAGMENT, transparent: true,
      depthTest: false, depthWrite: false, side: THREE.DoubleSide,
      uniforms: { ...common, uColor: { value: new THREE.Color() }, uAlpha: { value: alpha }, uMin: { value: min },
        uWorld: { value: world }, uLift: { value: lift }, uCap: { value: cap }, uFrom: { value: -1 }, uTo: { value: 1e9 } } });
    const mesh = new THREE.Mesh(g, m);
    mesh.frustumCulled = false; mesh.renderOrder = order;
    scene.add(mesh); trash.push(g, m);
    return mesh;
  }

  const raw = new Int16Array(bytes), km = new Float32Array(raw.length);
  for (let i = 0; i < raw.length; i += 2) { km[i] = raw[i] / 1000; km[i + 1] = -raw[i + 1] / 1000; }
  const minor = lines(km.subarray(story.major).slice(), null, { min: 0.8, world: 0.005, alpha: 0.34 });
  const major = lines(km.subarray(0, story.major).slice(), null, { min: 1.4, world: 0.01, alpha: 1, cap: 0.35, order: 1 });

  const toKm = (route) => route.map(([x, y, t]) => [x / 1000, -y / 1000, t ?? 0]);
  function ribbon(points, options) {
    const n = points.length - 1, ab = new Float32Array(n * 4), times = new Float32Array(n * 2);
    for (let i = 0; i < n; i++) {
      ab.set([points[i][0], points[i][1], points[i + 1][0], points[i + 1][1]], i * 4);
      times.set([points[i][2], points[i + 1][2]], i * 2);
    }
    const mesh = lines(ab, times, { min: 5, world: 0.009, alpha: 1, lift: 0.001, cap: 0.5, order: 3, ...options });
    mesh.visible = false;
    return Object.assign(mesh, { points, total: points[n][2], u: mesh.material.uniforms });
  }

  // ---- Ambulance, dimensions réelles en mètres ----
  function side() {
    const c = document.createElement("canvas"); c.width = 1024; c.height = 400;
    const x = c.getContext("2d");
    x.fillStyle = "#0b4db8"; x.fillRect(0, 250, 1024, 70);
    x.fillStyle = "#e70013"; x.fillRect(0, 330, 1024, 22);
    x.textBaseline = "alphabetic"; x.fillStyle = "#0b4db8";
    x.font = "800 118px Archivo"; x.fillText("AMBULANCE", 40, 205);
    x.font = "600 104px 'Noto Kufi Arabic'"; x.direction = "rtl"; x.fillText("إسعاف", 990, 190);
    const texture = new THREE.CanvasTexture(c);
    texture.colorSpace = THREE.SRGBColorSpace; texture.anisotropy = 8;
    return texture;
  }
  const mat = (color, more) => { const m = new THREE.MeshStandardMaterial({ color, roughness: 0.55, ...more }); trash.push(m); return m; };
  const livery = side(), white = mat("#ffffff"), glass = mat("#152a4d", { roughness: 0.15 }), rubber = mat("#1a2233");
  const marks = mat("#ffffff", { map: livery, transparent: true });
  trash.push(livery);
  function halo() {  // ombre au sol
    const c = document.createElement("canvas"); c.width = c.height = 128;
    const x = c.getContext("2d"), fade = x.createRadialGradient(64, 64, 8, 64, 64, 64);
    fade.addColorStop(0, "rgba(6,20,48,.55)"); fade.addColorStop(1, "rgba(6,20,48,0)");
    x.fillStyle = fade; x.fillRect(0, 0, 128, 128);
    const texture = new THREE.CanvasTexture(c), m = new THREE.MeshBasicMaterial({ map: texture, transparent: true, depthWrite: false });
    trash.push(texture, m);
    return m;
  }
  const shade = halo();
  function ambulance() {
    const g = new THREE.Group();
    const add = (geometry, material, x, y, z) => { const m = new THREE.Mesh(geometry, material); m.position.set(x, y, z); g.add(m); trash.push(geometry); return m; };
    const box = (...s) => new THREE.BoxGeometry(...s);
    add(box(3.9, 2.05, 2.1), white, -0.85, 1.55, 0);
    add(box(1.1, 1.75, 2.0), white, 1.6, 1.38, 0);
    add(box(0.75, 0.8, 1.95), white, 2.45, 0.92, 0);
    const ground = add(new THREE.PlaneGeometry(9.5, 5), shade, 0.3, 0.02, 0.3); ground.rotation.x = -Math.PI / 2;
    for (const s of [0.5, -0.5]) add(box(0.03, 0.62, 0.72), glass, -2.81, 1.95, s);  // portes arrière
    add(box(0.03, 0.26, 2.02), mat("#0b4db8"), -2.81, 1.25, 0); add(box(0.03, 0.12, 2.02), mat("#e70013"), -2.81, 1.02, 0);
    const shield = add(box(0.1, 0.85, 1.75), glass, 2.2, 1.72, 0); shield.rotation.z = 0.35;
    for (const s of [1, -1]) {
      add(box(0.7, 0.6, 0.03), glass, 1.62, 1.75, s * 1.005);
      const p = add(new THREE.PlaneGeometry(3.8, 1.48), marks, -0.85, 1.68, s * 1.06); if (s < 0) p.rotation.y = Math.PI;
      for (const x of [-1.9, 1.75]) { const w = add(new THREE.CylinderGeometry(0.42, 0.42, 0.3, 20), rubber, x, 0.42, s * 0.92); w.rotation.x = Math.PI / 2; }
    }
    const blue = mat("#2f7bff", { emissive: "#2f7bff" }), red = mat("#ff2238", { emissive: "#ff2238" });
    add(box(0.35, 0.22, 0.75), blue, 1.25, 2.38, 0.45);
    add(box(0.35, 0.22, 0.75), red, 1.25, 2.38, -0.45);
    models.add(g);
    return Object.assign(g, { blink(t) { const on = Math.sin(t * 9) > 0; blue.emissiveIntensity = on ? 3 : 0.1; red.emissiveIntensity = on ? 0.1 : 3; } });
  }
  models.add(new THREE.HemisphereLight(0xffffff, 0xaec4e6, 2.4));
  const sun = new THREE.DirectionalLight(0xffffff, 2.2); sun.position.set(-4, 9, 5); models.add(sun);
  renderer.autoClear = false;

  const pose = { x: 3, z: 0, dist: 30, pitch: 60, heading: 0 };
  let width = 0, height = 0;
  function resize() {
    const w = canvas.clientWidth, hgt = canvas.clientHeight;
    if (!w || (w === width && hgt === height)) return;
    width = w; height = hgt;
    renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));
    renderer.setSize(w, hgt, false);
    camera.aspect = w / hgt;
    // Le texte occupe la gauche (ou le bas sur téléphone) : on décale la ville d’autant.
    if (w > 860) camera.setViewOffset(w, hgt, -w * 0.2, 0, w, hgt); else camera.setViewOffset(w, hgt, 0, hgt * 0.2, w, hgt);
    camera.updateProjectionMatrix();
    renderer.getDrawingBufferSize(common.uRes.value);
    common.uFocal.value = common.uRes.value.y / (2 * Math.tan((camera.fov * Math.PI) / 360));
  }
  const point = new THREE.Vector3();
  return {
    pose, common, major, minor, ambulance, ribbon, toKm,
    recolor() {
      const css = getComputedStyle(app), color = (name) => css.getPropertyValue(name).trim();
      major.material.uniforms.uColor.value.set(color("--volet")); minor.material.uniforms.uColor.value.set(color("--volet"));
      common.uBg.value.set(color("--chaux")); common.uWaveColor.value.set(color("--urgence"));
      return color;
    },
    render() {
      resize();
      // Sur un écran étroit, les vues d’ensemble reculent pour garder toute la ville dans le cadre.
      const dist = pose.dist * (width > 860 ? 1 : 1 + 0.6 * ease(clamp((pose.dist - 2) / 7)));
      const p = (pose.pitch * Math.PI) / 180, a = (pose.heading * Math.PI) / 180, flat = Math.cos(p) * dist;
      camera.position.set(pose.x - Math.sin(a) * flat, Math.sin(p) * dist, pose.z + Math.cos(a) * flat);
      camera.lookAt(pose.x, 0, pose.z);
      common.uFogA.value = dist * 1.1 + 2; common.uFogB.value = dist * 2 + 9;
      renderer.clear();
      renderer.render(scene, camera);
      renderer.clearDepth();
      renderer.render(models, camera);  // les ambulances passent toujours au-dessus des rues
    },
    place(el, x, z, lift = 0) {  // pose une étiquette HTML sur un point de la ville
      point.set(x, lift, z).project(camera);
      const on = point.z < 1 && Math.abs(point.x) < 1.1 && Math.abs(point.y) < 1.1;
      el.style.visibility = on ? "visible" : "hidden";
      if (on) el.style.transform = `translate(${((point.x + 1) / 2) * width}px, ${((1 - point.y) / 2) * height}px)`;
    },
    destroy() { trash.forEach((x) => x.dispose()); renderer.dispose(); },
  };
}
