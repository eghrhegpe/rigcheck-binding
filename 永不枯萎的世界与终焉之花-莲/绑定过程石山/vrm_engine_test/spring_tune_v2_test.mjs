
import fs from 'node:fs';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { VRMLoaderPlugin, VRMSpringBoneLoaderPlugin } from '@pixiv/three-vrm';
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
function findBone(root, name) {
  let found = null;
  root.traverse((o) => { if (o.name === name) found = o; });
  return found;
}
const rootBone = findBone(vrm.scene, 'Koharu_Tripo_Refit_Rig');
const sb = findBone(vrm.scene, 'DEF-skirt_010');
if (!rootBone || !sb) { console.log(JSON.stringify({err:'bone missing'})); process.exit(0); }
const q0 = sb.quaternion.clone();
const out = {};

// C. 重力下垂：父骨不动，跑 120 帧
for (let i = 0; i < 120; i++) { springMgr.update(1/60); vrm.update(1/60); }
out.sag = +(2 * Math.acos(Math.min(1, Math.abs(q0.dot(sb.quaternion)))) * 180 / Math.PI).toFixed(1);

// B. 滞后测试：父骨匀速转（每帧 +1°，共 30 帧到 30°），量裙骨滞后角
rootBone.rotation.x = 0;
for (let i = 0; i < 30; i++) {
  rootBone.rotation.x = (i + 1) * Math.PI / 180;  // 每帧 +1°
  springMgr.update(1/60); vrm.update(1/60);
}
// 滞后 = 父骨 30° - 裙骨实际角
const sbAng = 2 * Math.acos(Math.min(1, Math.abs(q0.dot(sb.quaternion)))) * 180 / Math.PI;
out.lag = +(30 - sbAng).toFixed(1);  // 父 30°，裙骨 <30° = 滞后

// A. 过冲测试：父骨突然停（从 30° 停住），裙骨因惯性过冲
// 记录父骨停后裙骨继续转的角度
const qStop = sb.quaternion.clone();
let maxOver = 0;
for (let i = 0; i < 60; i++) {
  springMgr.update(1/60); vrm.update(1/60);
  const a = 2 * Math.acos(Math.min(1, Math.abs(qStop.dot(sb.quaternion)))) * 180 / Math.PI;
  if (a > maxOver) maxOver = a;
}
out.overshoot = +maxOver.toFixed(1);

console.log(JSON.stringify(out));
