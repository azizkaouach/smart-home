// The 3D house, drawn with Three.js.
// It never decides anything: update(state) receives the state from Python and
// the objects move smoothly towards it.
//
// Axes: x = left to right, y = up, z = towards the viewer. 1 unit = 1 metre.

import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const WALL_HEIGHT = 2.8;

export function createHouse(container, tooltip, onDeviceClick) {
  // ---------- scene, camera, renderer ----------
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#33475b");

  const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 100);
  const lookAt = new THREE.Vector3(0, 0.7, -0.4);
  camera.position.copy(lookAt).add(new THREE.Vector3(0.24, 0.46, 1)); // first viewing angle
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  container.append(renderer.domElement);

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.target.copy(lookAt);
  controls.enablePan = false;
  controls.minDistance = 7;
  controls.maxDistance = 26;
  controls.maxPolarAngle = Math.PI / 2.1; // never go under the floor

  // ---------- small building helpers ----------
  const material = (color, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.8, ...extra });

  function box(parent, [w, h, d], [x, y, z], mat) {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    mesh.position.set(x, y, z);
    mesh.castShadow = mesh.receiveShadow = true;
    parent.add(mesh);
    return mesh;
  }

  function cylinder(parent, [top, bottom, h], [x, y, z], mat) {
    const mesh = new THREE.Mesh(new THREE.CylinderGeometry(top, bottom, h, 32), mat);
    mesh.position.set(x, y, z);
    mesh.castShadow = mesh.receiveShadow = true;
    parent.add(mesh);
    return mesh;
  }

  function group(x, y, z) {
    const g = new THREE.Group();
    g.position.set(x, y, z);
    scene.add(g);
    return g;
  }

  // A clickable device is a group labelled with its name and room.
  const devices = [];
  function makeDevice(g, device, label, room) {
    g.userData = { device, label, room };
    devices.push(g);
    return g;
  }

  // ---------- materials ----------
  const wall = material("#e7e3d8");
  const wood = material("#a8754a");
  const darkWood = material("#6d4a33");
  const white = material("#f4f4f0");
  const steel = material("#87949b", { metalness: 0.5, roughness: 0.4 });
  const teal = material("#1f6f68");
  const glass = material("#a9d3e6", { transparent: true, opacity: 0.35, roughness: 0.1 });

  // ---------- floor and walls ----------
  const ground = new THREE.Mesh(new THREE.CircleGeometry(13, 64), material("#5b7a62"));
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = -0.21;
  ground.receiveShadow = true;
  scene.add(ground);

  box(scene, [10.3, 0.2, 6.3], [0, -0.1, 0], darkWood);
  box(scene, [5.4, 0.02, 6], [-2.3, 0.01, 0], wood);
  box(scene, [4.6, 0.02, 6], [2.7, 0.01, 0], material("#c9d0cd"));

  // Back wall, in four pieces around the window opening
  // (opening: x from -3.4 to -1.4, y from 0.9 to 2.2).
  box(scene, [1.75, WALL_HEIGHT, 0.15], [-4.275, WALL_HEIGHT / 2, -3.075], wall);
  box(scene, [6.55, WALL_HEIGHT, 0.15], [1.875, WALL_HEIGHT / 2, -3.075], wall);
  box(scene, [2, 0.9, 0.15], [-2.4, 0.45, -3.075], wall);
  box(scene, [2, 0.6, 0.15], [-2.4, 2.5, -3.075], wall);

  // Left wall, in three pieces around the door opening (z from 0.4 to 1.5).
  box(scene, [0.15, WALL_HEIGHT, 3.4], [-5.075, WALL_HEIGHT / 2, -1.3], wall);
  box(scene, [0.15, WALL_HEIGHT, 1.5], [-5.075, WALL_HEIGHT / 2, 2.25], wall);
  box(scene, [0.15, 0.6, 1.1], [-5.075, 2.5, 0.95], wall);

  // Short wall between the rooms. The front and right are left open to see in.
  box(scene, [0.12, WALL_HEIGHT, 1.3], [0.4, WALL_HEIGHT / 2, -2.35], wall);

  // ---------- living room furniture ----------
  box(scene, [3, 0.03, 2.2], [-2.4, 0.03, 0.5], material("#d8b46a"));
  const sofa = group(-2.4, 0, -1.5);
  box(sofa, [2.4, 0.4, 0.9], [0, 0.35, 0], teal);
  box(sofa, [2.4, 0.5, 0.25], [0, 0.7, -0.35], teal);
  box(sofa, [0.25, 0.65, 0.9], [-1.2, 0.45, 0], teal);
  box(sofa, [0.25, 0.65, 0.9], [1.2, 0.45, 0], teal);
  cylinder(scene, [0.55, 0.55, 0.06], [-2.4, 0.42, 0.5], darkWood);
  cylinder(scene, [0.06, 0.2, 0.4], [-2.4, 0.2, 0.5], darkWood);
  cylinder(scene, [0.2, 0.15, 0.4], [-4.5, 0.2, -2.5], material("#c4694a"));
  for (const [x, y, z, size] of [[-4.5, 0.8, -2.5, 0.38], [-4.35, 1.15, -2.45, 0.28], [-4.65, 1.2, -2.55, 0.25]]) {
    const leaves = new THREE.Mesh(new THREE.IcosahedronGeometry(size, 1), material("#4c8055"));
    leaves.position.set(x, y, z);
    leaves.castShadow = true;
    scene.add(leaves);
  }

  // ---------- kitchen furniture ----------
  box(scene, [0.9, 2, 0.8], [1.05, 1, -2.55], white);
  box(scene, [0.04, 0.6, 0.04], [1.38, 1.2, -2.12], steel);
  box(scene, [0.9, 0.9, 0.8], [2, 0.45, -2.55], white);
  box(scene, [1.4, 0.9, 0.8], [4.2, 0.45, -2.55], white);
  box(scene, [0.94, 0.06, 0.86], [2, 0.93, -2.55], darkWood);
  box(scene, [1.44, 0.06, 0.86], [4.2, 0.93, -2.55], darkWood);
  box(scene, [1.6, 0.07, 0.9], [2.9, 0.78, 0.8], wood);
  for (const x of [2.2, 3.6]) for (const z of [0.45, 1.15]) box(scene, [0.07, 0.75, 0.07], [x, 0.38, z], wood);
  for (const x of [1.8, 4]) cylinder(scene, [0.25, 0.22, 0.45], [x, 0.23, 0.8], teal);

  // ---------- window: two panes, each turning around its outer edge ----------
  const windowGroup = makeDevice(group(-2.4, 1.55, -3), "window", "Window");
  function windowPane(side) { // side: -1 = left, +1 = right
    const hinge = new THREE.Group();
    hinge.position.x = side;
    windowGroup.add(hinge);
    const middle = -side * 0.5;
    box(hinge, [0.9, 1.2, 0.03], [middle, 0, 0], glass).castShadow = false;
    for (const y of [-0.61, 0.61]) box(hinge, [0.98, 0.08, 0.07], [middle, y, 0], white);
    for (const x of [-0.45, 0.45]) box(hinge, [0.08, 1.3, 0.07], [middle + x, 0, 0], white);
    return hinge;
  }
  const leftPane = windowPane(-1);
  const rightPane = windowPane(1);

  // ---------- door ----------
  const doorHinge = makeDevice(group(-5.05, 0, 0.4), "door", "Door");
  box(doorHinge, [0.08, 2.18, 1.08], [0, 1.1, 0.55], material("#b5533c"));
  const knob = new THREE.Mesh(new THREE.SphereGeometry(0.06, 16, 16), steel);
  knob.position.set(0.09, 1.05, 0.95);
  doorHinge.add(knob);

  // ---------- oven ----------
  const oven = makeDevice(group(2.98, 0, -2.55), "oven", "Oven");
  box(oven, [0.98, 0.95, 0.82], [0, 0.48, 0], steel);
  const ovenGlass = material("#1c2226", { emissive: "#ff6a1f", emissiveIntensity: 0 });
  box(oven, [0.74, 0.42, 0.03], [0, 0.42, 0.42], ovenGlass);
  box(oven, [0.74, 0.04, 0.06], [0, 0.7, 0.45], white);
  for (const x of [-0.3, -0.1, 0.1, 0.3]) {
    const dial = cylinder(oven, [0.04, 0.04, 0.04], [x, 0.84, 0.42], darkWood);
    dial.rotation.x = Math.PI / 2;
  }
  const ovenLight = new THREE.PointLight("#ff6a1f", 0, 4);
  ovenLight.position.set(0, 0.45, 0.9);
  oven.add(ovenLight);

  // ---------- thermostat: the number is drawn on a small canvas ----------
  const thermostat = makeDevice(group(-0.75, 1.6, -2.97), "thermostat", "Thermostat (+2°)");
  const screen = document.createElement("canvas");
  screen.width = 256;
  screen.height = 160;
  const screenTexture = new THREE.CanvasTexture(screen);
  screenTexture.colorSpace = THREE.SRGBColorSpace;
  box(thermostat, [0.9, 0.6, 0.06], [0, 0, 0], white);
  const display = new THREE.Mesh(new THREE.PlaneGeometry(0.8, 0.5), new THREE.MeshBasicMaterial({ map: screenTexture }));
  display.position.z = 0.035;
  thermostat.add(display);

  function drawTemperature(value) {
    const pen = screen.getContext("2d");
    pen.fillStyle = "#1d2b36";
    pen.fillRect(0, 0, 256, 160);
    pen.fillStyle = value >= 24 ? "#ffab73" : value <= 16 ? "#9ed4f5" : "#ffffff";
    pen.font = "600 92px 'Segoe UI', sans-serif";
    pen.textAlign = "center";
    pen.textBaseline = "middle";
    pen.fillText(`${value}°`, 138, 86);
    screenTexture.needsUpdate = true;
  }

  // ---------- lights ----------
  const skyLight = new THREE.HemisphereLight("#b9d2ee", "#50604f", 1.1);
  scene.add(skyLight);
  const moon = new THREE.DirectionalLight("#c6d8f2", 0.9);
  moon.position.set(5, 9, 7);
  moon.castShadow = true;
  moon.shadow.mapSize.set(2048, 2048);
  moon.shadow.normalBias = 0.03;
  Object.assign(moon.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9 });
  scene.add(moon);

  function ceilingLamp(x, z, room, label) {
    const g = makeDevice(group(x, 2.35, z), "lights", label, room);
    cylinder(g, [0.012, 0.012, 0.9], [0, 0.55, 0], darkWood);
    cylinder(g, [0.12, 0.38, 0.28], [0, 0, 0], darkWood);
    const bulbMaterial = material("#fff4dc", { emissive: "#ffca70", emissiveIntensity: 0 });
    const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.15, 24, 16), bulbMaterial);
    bulb.position.y = -0.14;
    g.add(bulb);
    const light = new THREE.PointLight("#ffc879", 0, 9, 1.6);
    light.position.y = -0.4;
    g.add(light);
    return { bulbMaterial, light };
  }
  const lamps = {
    "living room": ceilingLamp(-2.4, 0.5, "living room", "Living room light"),
    kitchen: ceilingLamp(2.9, 0.8, "kitchen", "Kitchen light"),
  };

  // ---------- smooth movement ----------
  // Each entry holds where a value is, where it should go, and how to show it.
  const animated = {
    window: { now: 0, goal: 0, show: (v) => { leftPane.rotation.y = -1.45 * v; rightPane.rotation.y = 1.45 * v; } },
    door: { now: 0, goal: 0, show: (v) => { doorHinge.rotation.y = 1.35 * v; } },
    oven: { now: 0, goal: 0, show: (v) => { ovenGlass.emissiveIntensity = 1.6 * v; ovenLight.intensity = 5 * v; } },
  };
  for (const [room, lamp] of Object.entries(lamps)) {
    animated[room] = { now: 0, goal: 0, show: (v) => {
      lamp.bulbMaterial.emissiveIntensity = 2 * v;
      lamp.light.intensity = 16 * v;
    } };
  }

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const clock = new THREE.Clock();
  renderer.setAnimationLoop(() => {
    const seconds = Math.min(clock.getDelta(), 0.1);
    for (const item of Object.values(animated)) {
      const step = reducedMotion.matches ? 1 : 1 - Math.exp(-4 * seconds);
      item.now += (item.goal - item.now) * step;
      item.show(item.now);
    }
    controls.update();
    renderer.render(scene, camera);
  });

  // ---------- mouse and touch ----------
  const raycaster = new THREE.Raycaster();

  function deviceAt(event) {
    const area = renderer.domElement.getBoundingClientRect();
    const point = new THREE.Vector2(
      ((event.clientX - area.left) / area.width) * 2 - 1,
      -((event.clientY - area.top) / area.height) * 2 + 1,
    );
    raycaster.setFromCamera(point, camera);
    // Test the whole scene, so a device hidden behind a wall can't be clicked.
    let object = raycaster.intersectObjects(scene.children)[0]?.object;
    while (object && !devices.includes(object)) object = object.parent;
    return object?.userData;
  }

  let pressedAt = null;
  const canvas = renderer.domElement;
  canvas.addEventListener("pointerdown", (event) => { pressedAt = [event.clientX, event.clientY]; });
  canvas.addEventListener("pointerup", (event) => {
    if (!pressedAt) return;
    const moved = Math.hypot(event.clientX - pressedAt[0], event.clientY - pressedAt[1]);
    pressedAt = null;
    if (moved > 6) return; // it was a drag, not a click
    const hit = deviceAt(event);
    if (hit) onDeviceClick(hit.device, hit.room);
  });
  canvas.addEventListener("pointermove", (event) => {
    const hit = event.buttons ? null : deviceAt(event);
    canvas.style.cursor = hit ? "pointer" : "grab";
    tooltip.hidden = !hit;
    if (hit) {
      const area = container.getBoundingClientRect();
      tooltip.textContent = hit.label;
      tooltip.style.left = `${event.clientX - area.left}px`;
      tooltip.style.top = `${event.clientY - area.top}px`;
    }
  });
  canvas.addEventListener("pointerleave", () => { tooltip.hidden = true; });

  // ---------- fit the available space ----------
  new ResizeObserver(() => {
    const { clientWidth: width, clientHeight: height } = container;
    if (!width || !height) return;
    renderer.setSize(width, height);
    camera.aspect = width / height;
    // Narrow screens need the camera further back to fit the whole house.
    const distance = Math.min(25, Math.max(13, 18 / camera.aspect));
    const direction = camera.position.clone().sub(controls.target).normalize();
    camera.position.copy(controls.target).addScaledVector(direction, distance);
    camera.updateProjectionMatrix();
  }).observe(container);

  return {
    update(state) {
      for (const name of ["window", "door"]) animated[name].goal = state[name] === "open" ? 1 : 0;
      animated.oven.goal = state.oven === "on" ? 1 : 0;
      for (const room of Object.keys(lamps)) animated[room].goal = state.lights[room] === "on" ? 1 : 0;
      drawTemperature(state.thermostat);
    },
  };
}
