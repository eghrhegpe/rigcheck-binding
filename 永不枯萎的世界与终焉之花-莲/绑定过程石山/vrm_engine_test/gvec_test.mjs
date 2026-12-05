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
const vrm = gltf.userData.vrm;
const springMgr = gltf.userData.vrmSpringBoneManager;

function findBone(root, name) {
  let found = null;
  root.traverse((o) => { if (o.name === name) found = o; });
  return found;
}

// 静止 120 帧后量每根 skirt_01 的方向
const names = [];
vrm.scene.traverse((o) => {
  const m = o.name.match(/^DEF-skirt_01\d?$/);
  if (m) names.push(o.name);
});
names.sort();
const bones = names.map((n) => findBone(vrm.scene, n)).filter(Boolean);
const q0 = bones.map((b) => b.quaternion.clone());
const restDir = bones.map((b) => {
  // 骨静止方向 = 世界空间 tail-head 方向
  const head = new THREE.Vector3(); b.getWorldPosition(head);
  const child = b.children.find((c) => c.name.startsWith('DEF-skirt_02'));
  const tail = new THREE.Vector3();
  if (child) child.getWorldPosition(tail); else tail.copy(head).add(new THREE.Vector3(0, -0.1, 0));
  return tail.sub(head).normalize();
});
for (let i = 0; i < 120; i++) { springMgr.update(1/60); }  // 只调 spring,不调 vrm.update(避免双更)
const out = [];
for (let k = 0; k < bones.length; k++) {
  const b = bones[k];
  const head = new THREE.Vector3(); b.getWorldPosition(head);
  const child = b.children.find((c) => c.name.startsWith('DEF-skirt_02'));
  const tail = new THREE.Vector3();
  if (child) child.getWorldPosition(tail); else tail.copy(head).add(new THREE.Vector3(0, -0.1, 0));
  const dir = tail.sub(head).normalize();
  const ang = 2 * Math.acos(Math.min(1, Math.abs(q0[k].dot(b.quaternion)))) * 180 / Math.PI;
  const dotRest = +dir.dot(restDir[k]).toFixed(3);
  out.push({ bone: names[k], angle: +ang.toFixed(1), dirXYZ: dir.toArray().map(v=>+v.toFixed(2)), dotRest });
}
// 汇总:平均转角 + 平均偏移方向
const avgAng = +(out.reduce((s, o) => s + o.angle, 0) / out.length).toFixed(1);
const avgDir = new THREE.Vector3();
out.forEach((o) => avgDir.add(new THREE.Vector3(...o.dirXYZ)));
avgDir.divideScalar(out.length).normalize();
console.log(JSON.stringify({ avgAng, avgDir: avgDir.toArray().map(v=>+v.toFixed(2)), per: out }));
