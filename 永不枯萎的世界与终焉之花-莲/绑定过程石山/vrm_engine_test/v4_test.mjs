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
if (!springMgr) { console.log(JSON.stringify({err:'no spring'})); process.exit(0); }

// 收集 skirt_01 骨(链根)
const bones = [];
vrm.scene.traverse((o) => { if (/^DEF-skirt_01\d?$/.test(o.name)) bones.push(o); });
bones.sort((a, b) => a.name.localeCompare(b.name));
console.log('skirt_01 bones:', bones.length);

// 记录静止方向(world space tail-head)
function boneDir(b) {
  const head = new THREE.Vector3(); b.getWorldPosition(head);
  const child = b.children.find((c) => /^DEF-skirt_02/.test(c.name));
  const tail = new THREE.Vector3();
  if (child) child.getWorldPosition(tail);
  else tail.copy(head).add(new THREE.Vector3(0, -0.1, 0));
  return tail.sub(head).normalize();
}
const restDirs = bones.map(boneDir);
const q0 = bones.map((b) => b.quaternion.clone());

// C. 重力下垂:静止 120 帧(只调 springMgr,避免双更)
for (let i = 0; i < 120; i++) springMgr.update(1/60);
const sagAngles = bones.map((b, k) => {
  const d = boneDir(b);
  return +(2 * Math.acos(Math.min(1, Math.abs(d.dot(restDirs[k])))) * 180 / Math.PI).toFixed(1);
});
const avgSag = +(sagAngles.reduce((s, a) => s + a, 0) / sagAngles.length).toFixed(1);

// B. 滞后:父骨(armature 根)匀速转 +1°/帧 ×30
const root = vrm.scene.getObjectByName('Koharu_Tripo_Refit_Rig');
root.rotation.x = 0;
for (let i = 0; i < 30; i++) {
  root.rotation.x = (i + 1) * Math.PI / 180;
  springMgr.update(1/60);
}
const lagAngles = bones.map((b, k) => {
  const d = boneDir(b);
  return +(2 * Math.acos(Math.min(1, Math.abs(d.dot(restDirs[k])))) * 180 / Math.PI).toFixed(1);
});
const avgLag = +(lagAngles.reduce((s, a) => s + a, 0) / lagAngles.length).toFixed(1);

// A. 过冲:父骨停 30° 后 60 帧,量最大偏离
const qStop = bones.map((b) => b.quaternion.clone());
let maxOver = 0;
for (let i = 0; i < 60; i++) {
  springMgr.update(1/60);
  bones.forEach((b, k) => {
    const a = 2 * Math.acos(Math.min(1, Math.abs(qStop[k].dot(b.quaternion)))) * 180 / Math.PI;
    if (a > maxOver) maxOver = a;
  });
}
console.log(JSON.stringify({
  avgSag, sagAngles,
  avgLag,
  overshoot: +maxOver.toFixed(1),
  restDirSample: restDirs[0].toArray().map(v=>+v.toFixed(2)),
}));
