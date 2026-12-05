// 坐姿穿模专项(three-vrm #1464 盲区):摆坐姿 -> CPU 蒙皮采样裙摆带顶点 -> 量腿 capsule 穿入
import fs from 'node:fs';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { VRMLoaderPlugin, VRMSpringBoneLoaderPlugin } from '@pixiv/three-vrm';
import * as THREE from 'three';
const GLB = process.argv[2];
globalThis.self ??= globalThis;
const loader = new GLTFLoader();
loader.register((parser) => new VRMLoaderPlugin(parser));
loader.register((parser) => new VRMSpringBoneLoaderPlugin(parser));
const buf = fs.readFileSync(GLB);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteLength);
const gltf = await loader.parseAsync(ab, '');
const scene = gltf.scene;
const springMgr = gltf.userData.vrmSpringBoneManager;

function findBone(root, name) { let f = null; root.traverse((o) => { if (o.name === name) f = o; }); return f; }

// skinned mesh + 蒙皮数据
let skinned = null;
scene.traverse((o) => { if (o.isSkinnedMesh && !skinned) skinned = o; });
if (!skinned) { console.log(JSON.stringify({ err: 'no skinned mesh' })); process.exit(0); }
skinned.updateMatrixWorld(true);
const geo = skinned.geometry;
const restPos = geo.attributes.position;
const joint = geo.attributes.skinIndex;   // 4 个 bone index
const weight = geo.attributes.skinWeight; // 4 个权重
const skel = skinned.skeleton;

// 裙摆带顶点(rest Y 0.30-0.56,身高 1.167)
const hemIdx = [];
for (let i = 0; i < restPos.count; i++) {
  const y = restPos.getY(i);
  if (y > 0.30 && y < 0.56) hemIdx.push(i);
}

// 腿 capsule 段:thigh 头 -> calf 头(上段)/calf 头 -> foot 头(下段),半径 0.06
function legCapsules() {
  const caps = [];
  for (const s of ['L', 'R']) {
    const th = findBone(scene, 'DEF-thigh' + s);
    const ca = findBone(scene, 'DEF-shin' + s);
    const ft = findBone(scene, 'DEF-foot' + s);
    if (th && ca) caps.push({ a: th.getWorldPosition(new THREE.Vector3()), b: ca.getWorldPosition(new THREE.Vector3()), r: 0.06, tag: 'thigh' + s });
    if (ca && ft) caps.push({ a: ca.getWorldPosition(new THREE.Vector3()), b: ft.getWorldPosition(new THREE.Vector3()), r: 0.055, tag: 'calf' + s });
  }
  return caps;
}

function pointSegDist(p, a, b) {
  const ab = b.clone().sub(a);
  const len2 = ab.lengthSq();
  let t = len2 ? p.clone().sub(a).dot(ab) / len2 : 0;
  t = Math.max(0, Math.min(1, t));
  return p.distanceTo(a.clone().add(ab.multiplyScalar(t)));
}

// CPU 蒙皮:pos = Σ w_i * boneWorld_i * inverseBind_i * rest
const _vb = new THREE.Vector3(), _m = new THREE.Matrix4(), _w = new THREE.Vector3();
let diagDone = false;
function skinnedWorld(i, out) {
  const px = restPos.getX(i), py = restPos.getY(i), pz = restPos.getZ(i);
  const jA = joint.getX(i), jB = joint.getY(i), jC = joint.getZ(i), jD = joint.getW(i);
  const wA = weight.getX(i), wB = weight.getY(i), wC = weight.getZ(i), wD = weight.getW(i);
  out.set(0, 0, 0);
  if (!diagDone) {
    diagDone = true;
    console.error('diag: first hem vi=' + i + ' skinIndex=[' + jA + ',' + jB + ',' + jC + ',' + jD + '] skinWeight=[' + wA + ',' + wB + ',' + wC + ',' + wD + '] skeleton bones=' + skel.bones.length + ' boneInverses=' + skel.boneInverses.length + ' skinIndex type=' + (joint.array ? joint.array.constructor.name : 'n/a'));
  }
  const slots = [[jA, wA], [jB, wB], [jC, wC], [jD, wD]];
  for (const [ji, wi] of slots) {
    if (ji < 0 || wi <= 0.001 || !skel.boneInverses || !skel.boneInverses[ji]) continue;
    _vb.set(px, py, pz).applyMatrix4(skel.boneInverses[ji]).applyMatrix4(skel.bones[ji].matrixWorld);
    _w.copy(_vb).multiplyScalar(wi);
    out.add(_w);
  }
  out.applyMatrix4(skinned.matrixWorld);
  return out;
}

function measure() {
  scene.updateMatrixWorld(true);
  skinned.updateMatrixWorld(true);
  const caps = legCapsules();
  let penCount = 0, maxDepth = 0, worst = null;
  const p = new THREE.Vector3();
  for (const i of hemIdx) {
    skinnedWorld(i, p);
    for (const c of caps) {
      const d = pointSegDist(p, c.a, c.b);
      const depth = c.r - d;
      if (depth > 0.005) { // 0.5cm 容差
        if (depth > maxDepth) { maxDepth = depth; worst = { i, cap: c.tag, depth: +depth.toFixed(4) }; }
        penCount++;
        break;
      }
    }
  }
  // 裙尾端骨世界高度(参考)
  const hem0 = findBone(scene, 'DEF-skirt_020');
  return {
    penCount, maxDepth: +maxDepth.toFixed(4), worst,
    hem0_y: hem0 ? +hem0.getWorldPosition(new THREE.Vector3()).y.toFixed(3) : null,
    hemSample: [0, 1, 2].map((k) => { const v = skinnedWorld(hemIdx[hemIdx.length * (k + 1) / 4], new THREE.Vector3()); return [v.x, v.y, v.z].map((x) => +x.toFixed(3)); }),
  };
}

// ---- 站姿基线 ----
let base;
if (springMgr) for (let i = 0; i < 120; i++) springMgr.update(1 / 60);
base = measure();

// ---- 坐姿:thigh 绕本地 X 前抬 90°、calf 相对弯 90°、spine 前倾 10° ----
function poseSit() {
  const e = THREE.MathUtils.degToRad;
  for (const s of ['L', 'R']) {
    const th = findBone(scene, 'DEF-thigh' + s);
    const ca = findBone(scene, 'DEF-shin' + s);
    const qTh = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), e(-90));
    const qCa = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), e(90));
    th.quaternion.copy(qTh).multiply(th.userData._rest ?? th.quaternion);
    ca.quaternion.copy(qCa).multiply(ca.userData._rest ?? ca.quaternion);
  }
  const sp = findBone(scene, 'DEF-spine');
  const qSp = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), e(-10));
  if (sp) sp.quaternion.copy(qSp).multiply(sp.userData._rest ?? sp.quaternion);
}
// 存 rest 姿态(当前静止=rest)
for (const s of ['L', 'R']) {
  for (const b of ['DEF-thigh' + s, 'DEF-shin' + s]) {
    const o = findBone(scene, b);
    if (o) o.userData._rest = o.quaternion.clone();
  }
}
const spRest = findBone(scene, 'DEF-spine');
if (spRest) spRest.userData._rest = spRest.quaternion.clone();

poseSit();
if (springMgr) for (let i = 0; i < 180; i++) springMgr.update(1 / 60);
const sit = measure();

console.log(JSON.stringify({ standing: base, sitting: sit, hemBand: hemIdx.length }, null, 1));
