import fs from 'node:fs';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { VRMLoaderPlugin } from '@pixiv/three-vrm';
import * as THREE from 'three';
const GLB = process.argv[2];
globalThis.self ??= globalThis;
const loader = new GLTFLoader();
loader.register((parser) => new VRMLoaderPlugin(parser));
const buf = fs.readFileSync(GLB);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteLength);
const gltf = await loader.parseAsync(ab, '');
const scene = gltf.scene;
function findBone(root, name) { let f=null; root.traverse((o)=>{if(o.name===name)f=o;}); return f; }
const walk = gltf.animations.find((a)=>a.name==='walk_cycle');
if (!walk) { console.log(JSON.stringify({err:'no walk', anims: gltf.animations.map(a=>a.name)})); process.exit(0); }
const mixer = new THREE.AnimationMixer(scene);
mixer.clipAction(walk).play();
// 量 spine/hips 的世界位置+X/Z 偏摆
const spine = findBone(scene,'DEF-spine');
const hips = null;
const targets = { spine, hips };

// rest
const rest = {};
for (const k in targets) if (targets[k]) rest[k] = targets[k].getWorldPosition(new THREE.Vector3()).clone();
const pos = {};
for (const k in targets) pos[k] = [];
for (let i=0;i<60;i++){
  mixer.update(1/60);
  scene.updateMatrixWorld(true);
  for (const k in targets){
    if (!targets[k]) continue;
    const p = targets[k].getWorldPosition(new THREE.Vector3());
    pos[k].push({ dx:+(p.x-rest[k].x).toFixed(4), dy:+(p.y-rest[k].y).toFixed(4), dz:+(p.z-rest[k].z).toFixed(4) });
  }
}
function range(k, axis){ const vs = pos[k].map(o=>o[axis]); return +(Math.max(...vs)-Math.min(...vs)).toFixed(4); }
// spine 局部 X 旋转(前后摆)
const spineQ0 = spine.quaternion.clone();
const spineAngs = [];
for (const k in targets) pos[k].length;
console.log(JSON.stringify({
  spine_dx: range('spine','dx'), spine_dy: range('spine','dy'), spine_dz: range('spine','dz'),
  spine_rest: rest['spine'].toArray().map(v=>+v.toFixed(3)),
}));
// ---- 补:spine 局部 X/Y 旋转摆幅 ----
import fs2 from 'node:fs';
const buf2 = fs2.readFileSync(GLB);
// 重新加载太啰嗦,直接在现有 mixer 上补采样
