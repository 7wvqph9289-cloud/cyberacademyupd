import * as THREE from "https://unpkg.com/three@0.160.0/build/three.module.js";

const canvas = document.getElementById("cyber3d");
if (!canvas) throw new Error("Canvas #cyber3d not found");

const scene = new THREE.Scene();
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(2, window.devicePixelRatio));

const camera = new THREE.PerspectiveCamera(55, 1, 0.1, 220);
const CAM_DEFAULT = { x: 0, y: 1.6, z: 9 };
camera.position.set(CAM_DEFAULT.x, CAM_DEFAULT.y, CAM_DEFAULT.z);

// Lights
scene.add(new THREE.AmbientLight(0xffffff, 0.42));
const key = new THREE.DirectionalLight(0xffffff, 1.05);
key.position.set(6, 8, 5);
scene.add(key);

// ---------- Helpers ----------
const lerp = THREE.MathUtils.lerp;
const clamp = THREE.MathUtils.clamp;

// ---------- Starfield ----------
(function makeStars() {
  const count = 2600;
  const positions = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) {
    const r = 75 * Math.random();
    const theta = Math.random() * Math.PI * 2;
    const phi = Math.acos(2 * Math.random() - 1);
    positions[i * 3 + 0] = r * Math.sin(phi) * Math.cos(theta);
    positions[i * 3 + 1] = r * Math.cos(phi) * 0.65;
    positions[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  const m = new THREE.PointsMaterial({ color: 0x93c5fd, size: 0.042, transparent: true, opacity: 0.85 });
  const stars = new THREE.Points(g, m);
  scene.add(stars);
})();

// ---------- Sun ----------
const sun = new THREE.Mesh(
  new THREE.SphereGeometry(1.0, 56, 56),
  new THREE.MeshStandardMaterial({
    color: 0xffd166,
    emissive: 0xff9f1c,
    emissiveIntensity: 2.3,
    roughness: 0.35,
    metalness: 0.08,
  })
);
scene.add(sun);

// Sun glow sprite
const glow = new THREE.Sprite(
  new THREE.SpriteMaterial({ color: 0xffb703, transparent: true, opacity: 0.20 })
);
glow.scale.set(9, 9, 1);
sun.add(glow);

// Sun light
const sunLight = new THREE.PointLight(0xffe1a3, 2.4, 80, 2);
scene.add(sunLight);

// ---------- Orbit rings ----------
function makeOrbitRing(radius) {
  const curve = new THREE.EllipseCurve(0, 0, radius, radius, 0, Math.PI * 2, false, 0);
  const points = curve.getPoints(256);
  const geo = new THREE.BufferGeometry().setFromPoints(points.map(p => new THREE.Vector3(p.x, 0, p.y)));
  const mat = new THREE.LineBasicMaterial({ color: 0x334155, transparent: true, opacity: 0.55 });
  const ring = new THREE.LineLoop(geo, mat);
  ring.rotation.x = Math.PI * 0.5;
  scene.add(ring);
  return ring;
}

// ---------- Atmosphere (shader-like rim) ----------
function makeAtmosphere(size, colorHex) {
  // Rim effect: back-side + additive blending
  const mat = new THREE.MeshBasicMaterial({
    color: colorHex,
    transparent: true,
    opacity: 0.18,
    side: THREE.BackSide,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(size * 1.22, 32, 32), mat);
  return mesh;
}

// ---------- Planet factory ----------
function makePlanet({ name, radius, size, color, speed, tilt = 0.0, y = 0.0, atmosphere = true }) {
  const group = new THREE.Group();
  group.rotation.z = tilt;

  const mesh = new THREE.Mesh(
    new THREE.SphereGeometry(size, 40, 40),
    new THREE.MeshStandardMaterial({
      color,
      roughness: 0.55,
      metalness: 0.18,
    })
  );
  mesh.position.set(radius, y, 0);
  mesh.userData = { isPlanet: true, name };

  group.add(mesh);

  // Atmosphere rim
  if (atmosphere) {
    const atmo = makeAtmosphere(size, color);
    atmo.position.copy(mesh.position);
    group.add(atmo);
  }

  // Orbit ring
  const ring = makeOrbitRing(radius);

  scene.add(group);
  return { name, group, mesh, ring, radius, speed, y, baseColor: color };
}

const planets = [
  makePlanet({ name: "Aqua",   radius: 2.0, size: 0.22, color: 0x8ecae6, speed: 1.55, tilt: 0.08 }),
  makePlanet({ name: "Violet", radius: 2.8, size: 0.28, color: 0xa78bfa, speed: 1.12, tilt: 0.12 }),
  makePlanet({ name: "Cyan",   radius: 3.8, size: 0.34, color: 0x22d3ee, speed: 0.90, tilt: 0.06 }),
  makePlanet({ name: "Green",  radius: 5.0, size: 0.44, color: 0x34d399, speed: 0.62, tilt: 0.15 }),
  makePlanet({ name: "Pink",   radius: 6.4, size: 0.52, color: 0xf472b6, speed: 0.46, tilt: 0.10 }),
];

// Ringed planet (дерзко)
(function addRingedPlanet() {
  const p = makePlanet({ name: "SaturnX", radius: 7.8, size: 0.46, color: 0xf59e0b, speed: 0.38, tilt: 0.18 });

  const ringGeo = new THREE.RingGeometry(0.62, 0.98, 72);
  const ringMat = new THREE.MeshStandardMaterial({
    color: 0xfbbf24,
    transparent: true,
    opacity: 0.28,
    roughness: 0.95,
    metalness: 0.0,
    side: THREE.DoubleSide,
  });
  const ring = new THREE.Mesh(ringGeo, ringMat);
  ring.position.copy(p.mesh.position);
  ring.rotation.x = Math.PI * 0.35;
  ring.rotation.z = Math.PI * 0.2;
  p.group.add(ring);

  planets.push(p);
})();

// ---------- Mouse parallax ----------
let mouseX = 0;
let mouseY = 0;

window.addEventListener("mousemove", (e) => {
  const r = canvas.getBoundingClientRect();
  const nx = ((e.clientX - r.left) / r.width) * 2 - 1;
  const ny = ((e.clientY - r.top) / r.height) * 2 - 1;
  mouseX = nx;
  mouseY = ny;
});

// ---------- Boost ----------
let boost = 1;
const btnBoost = document.getElementById("btnBoost");
if (btnBoost) {
  btnBoost.addEventListener("click", () => {
    boost = boost === 1 ? 2.25 : 1;
    btnBoost.textContent = boost === 1 ? "Boost эффект" : "Boost: ON";
  });
}

// ---------- Camera focus (click planet) ----------
const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();

let focusTarget = null; // { worldPos: THREE.Vector3, planet: ... }
let camGoal = new THREE.Vector3(CAM_DEFAULT.x, CAM_DEFAULT.y, CAM_DEFAULT.z);
let lookGoal = new THREE.Vector3(0, 0, 0);

function setFocusOnPlanet(planetObj) {
  const wp = new THREE.Vector3();
  planetObj.mesh.getWorldPosition(wp);

  focusTarget = { planet: planetObj, worldPos: wp };

  // camera goal: come closer from current direction
  const dir = new THREE.Vector3().subVectors(camera.position, wp).normalize();
  camGoal = wp.clone().add(dir.multiplyScalar(3.2)); // distance
  camGoal.y = wp.y + 1.15;

  lookGoal = wp.clone();

  // highlight orbit ring
  planetObj.ring.material.opacity = 0.95;
  planetObj.ring.material.color.setHex(0x22d3ee);
}

function clearFocus() {
  focusTarget = null;
  camGoal = new THREE.Vector3(CAM_DEFAULT.x, CAM_DEFAULT.y, CAM_DEFAULT.z);
  lookGoal = new THREE.Vector3(0, 0, 0);

  // reset ring styles
  for (const p of planets) {
    p.ring.material.opacity = 0.55;
    p.ring.material.color.setHex(0x334155);
  }
}

canvas.addEventListener("click", (e) => {
  const r = canvas.getBoundingClientRect();
  pointer.x = ((e.clientX - r.left) / r.width) * 2 - 1;
  pointer.y = -(((e.clientY - r.top) / r.height) * 2 - 1);

  raycaster.setFromCamera(pointer, camera);

  const planetMeshes = planets.map(p => p.mesh);
  const hits = raycaster.intersectObjects(planetMeshes, false);

  if (hits.length) {
    const hitMesh = hits[0].object;
    const p = planets.find(x => x.mesh === hitMesh);
    if (p) setFocusOnPlanet(p);
  } else {
    clearFocus();
  }
});

const btnResetCam = document.getElementById("btnResetCam");
if (btnResetCam) btnResetCam.addEventListener("click", clearFocus);

// ---------- Comet with trail ----------
const cometGroup = new THREE.Group();
scene.add(cometGroup);

const comet = new THREE.Mesh(
  new THREE.SphereGeometry(0.07, 18, 18),
  new THREE.MeshBasicMaterial({ color: 0xffffff })
);
cometGroup.add(comet);

const trailCount = 60;
const trailPositions = new Float32Array(trailCount * 3);
const trailGeo = new THREE.BufferGeometry();
trailGeo.setAttribute("position", new THREE.BufferAttribute(trailPositions, 3));
const trailMat = new THREE.LineBasicMaterial({ color: 0x93c5fd, transparent: true, opacity: 0.55 });
const trail = new THREE.Line(trailGeo, trailMat);
cometGroup.add(trail);

let trailIndex = 0;
function pushTrail(pos) {
  trailPositions[trailIndex * 3 + 0] = pos.x;
  trailPositions[trailIndex * 3 + 1] = pos.y;
  trailPositions[trailIndex * 3 + 2] = pos.z;
  trailIndex = (trailIndex + 1) % trailCount;
  trailGeo.attributes.position.needsUpdate = true;
}

// ---------- Resize ----------
function resize() {
  const w = canvas.clientWidth;
  const h = canvas.clientHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
window.addEventListener("resize", resize);
resize();

// ---------- Animate ----------
let t = 0;
function tick() {
  t += 0.01 * boost;

  // Sun pulse
  sun.rotation.y += 0.004 * boost;
  const pulse = 1.0 + Math.sin(t * 2.0) * 0.03;
  sun.scale.setScalar(pulse);
  glow.material.opacity = 0.18 + Math.sin(t * 2.0) * 0.05;

  // Planets orbit + self rotation
  for (const p of planets) {
    p.group.rotation.y = t * p.speed;
    p.mesh.rotation.y += 0.012 * boost;
  }

  // Comet path (ellipse), sits slightly above orbit plane
  const cometR = 10.5;
  const cx = Math.cos(t * 0.55) * cometR;
  const cz = Math.sin(t * 0.55) * cometR * 0.68;
  const cy = Math.sin(t * 1.1) * 0.55 + 0.25;

  comet.position.set(cx, cy, cz);
  pushTrail(comet.getWorldPosition(new THREE.Vector3()));

  // Camera behavior:
  // - If focusing: smooth to target
  // - Else: parallax orbit around center
  const baseX = mouseX * 1.1;
  const baseY = 1.6 + (-mouseY * 0.55);

  if (!focusTarget) {
    camera.position.x = lerp(camera.position.x, baseX, 0.06);
    camera.position.y = lerp(camera.position.y, baseY, 0.06);
    camera.position.z = lerp(camera.position.z, CAM_DEFAULT.z, 0.06);
    camera.lookAt(0, 0, 0);
  } else {
    // keep refreshing worldPos because planet moves
    focusTarget.worldPos = focusTarget.planet.mesh.getWorldPosition(new THREE.Vector3());

    // move camera goal relative to planet movement
    const wp = focusTarget.worldPos.clone();
    const dir = new THREE.Vector3().subVectors(camera.position, wp).normalize();
    const dynamicGoal = wp.clone().add(dir.multiplyScalar(3.1));
    dynamicGoal.y = wp.y + 1.15;

    camera.position.x = lerp(camera.position.x, dynamicGoal.x, 0.055);
    camera.position.y = lerp(camera.position.y, dynamicGoal.y, 0.055);
    camera.position.z = lerp(camera.position.z, dynamicGoal.z, 0.055);

    const lg = wp.clone();
    camera.lookAt(
      lerp(camera.getWorldDirection(new THREE.Vector3()).x, lg.x, 0.02),
      lg.y,
      lerp(camera.getWorldDirection(new THREE.Vector3()).z, lg.z, 0.02),
    );
    camera.lookAt(wp);
  }

  renderer.render(scene, camera);
  requestAnimationFrame(tick);
}
tick();
