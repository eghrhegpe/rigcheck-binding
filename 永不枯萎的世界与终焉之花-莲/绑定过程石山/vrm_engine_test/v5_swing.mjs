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
function findBone(root, name) { let f=null; root.traverse((o)=>{if(o.name===name)f=o;}); return f; }
const hem0 = findBone(vrm.scene,'DEF-skirt_020');
const hem1 = findBone(vrm.scene,'DEF-skirt_021');
const hem7 = findBone(vrm.scene,'DEF-skirt_027');
function hemDir(b){
  const root = findBone(vrm.scene,'Koharu_Tripo_Refit_Rig');
  const head = new THREE.Vector3(); b.parent.getWorldPosition(head);
  const tail = new THREE.Vector3(); b.getWorldPosition(tail);
  return tail.sub(head).normalize();
}
const walk = gltf.animations.find((a)=>a.name==='walk_cycle');
if (!walk) { console.log(JSON.stringify({err:'no walk', anims: gltf.animations.map(a=>a.name)})); process.exit(0); }
const mixer = new THREE.AnimationMixer(vrm.scene);
mixer.clipAction(walk).play();
// 记录 010 根骨相对 rest 的横向偏摆(X/Z,高精度)
const roots = ['DEF-skirt_010','DEF-skirt_014'].map(n=>findBone(vrm.scene,n));
const rest = roots.map(hemDir);
const swings = [];
for (let i=0;i<60;i++){
  mixer.update(1/60);
  if (springMgr) springMgr.update(1/60);
  const row = {};
  roots.forEach((b,k)=>{ const d=hemDir(b); row['skirt01'+k+'_x']=+d.x.toFixed(3); row['skirt01'+k+'_z']=+d.z.toFixed(3); });
  // 裙尾端 020 世界高度
  row['hem0_y'] = hem0.getWorldPosition(new THREE.Vector3()).y;
  swings.push(row);
}
// 统计横向偏摆极差(甩动幅度)
function range(k){ const vs=swings.map(s=>s[k]); return +(Math.max(...vs)-Math.min(...vs)).toFixed(3); }
console.log(JSON.stringify({
  skirt01_x_range: range('skirt010_x'),
  skirt01_z_range: range('skirt010_z'),
  skirt014_x_range: range('skirt014_x'),
  skirt014_z_range: range('skirt014_z'),
  hem0_y_min: +Math.min(...swings.map(s=>s['hem0_y'])).toFixed(4),
  hem0_y_max: +Math.max(...swings.map(s=>s['hem0_y'])).toFixed(4),
  sample: [swings[0], swings[15], swings[30], swings[45]],
}));
