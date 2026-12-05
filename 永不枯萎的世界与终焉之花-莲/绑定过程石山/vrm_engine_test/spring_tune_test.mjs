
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
// 静止重力下垂
const q0 = sb.quaternion.clone();
for (let i = 0; i < 60; i++) { springMgr.update(1/60); vrm.update(1/60); }
const sag = 2 * Math.acos(Math.min(1, Math.abs(q0.dot(sb.quaternion)))) * 180 / Math.PI;
// 40° 脉冲
const q1 = sb.quaternion.clone();
rootBone.rotation.x = 40 * Math.PI / 180;
let maxA = 0;
for (let i = 0; i < 120; i++) {
  springMgr.update(1/60); vrm.update(1/60);
  const a = 2 * Math.acos(Math.min(1, Math.abs(q1.dot(sb.quaternion)))) * 180 / Math.PI;
  if (a > maxA) maxA = a;
}
console.log(JSON.stringify({sag: +sag.toFixed(1), pulse: +maxA.toFixed(1)}));
