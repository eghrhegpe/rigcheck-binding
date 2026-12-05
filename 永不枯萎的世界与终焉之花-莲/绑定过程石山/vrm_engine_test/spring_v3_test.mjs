// spring_v3_test.mjs — 行业口径参数（grav 1.5/capsule/inside）物理实测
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
if (!springMgr) { console.log('no spring mgr'); process.exit(1); }
function findBone(root, name) {
  let found = null;
  root.traverse((o) => { if (o.name === name) found = o; });
  return found;
}
const rootBone = findBone(vrm.scene, 'Koharu_Tripo_Refit_Rig');
const sb = findBone(vrm.scene, 'DEF-skirt_010');
console.log('root:', !!rootBone, 'skirt_010:', !!sb);
if (!rootBone || !sb) process.exit(0);
const q0 = sb.quaternion.clone();
// 测试1：重力下垂（静止，只跑 spring，看裙骨有没有被重力拉偏）
for (let i = 0; i < 60; i++) { springMgr.update(1/60); vrm.update(1/60); }
const sagAng = 2 * Math.acos(Math.min(1, Math.abs(q0.dot(sb.quaternion)))) * 180 / Math.PI;
console.log('静止 60 帧重力下垂=%.1f°（grav 1.5 应明显）', sagAng.toFixed(1));
// 测试2：armature 根 40° 脉冲，看动态响应
const q1 = sb.quaternion.clone();
rootBone.rotation.x = 40 * Math.PI / 180;
let maxA = 0;
const traj = [];
for (let i = 0; i < 120; i++) {
  springMgr.update(1/60); vrm.update(1/60);
  const a = 2 * Math.acos(Math.min(1, Math.abs(q1.dot(sb.quaternion)))) * 180 / Math.PI;
  traj.push(a);
  if (a > maxA) maxA = a;
}
const endA = traj.slice(-10).reduce((a,b)=>a+b)/10;
console.log('40° 脉冲：max=%.1f° 稳定=%.1f°', maxA.toFixed(1), endA.toFixed(1));
console.log('轨迹(每10帧):', traj.filter((_,i)=>i%10===0).map(x=>x.toFixed(0)).join(','));
