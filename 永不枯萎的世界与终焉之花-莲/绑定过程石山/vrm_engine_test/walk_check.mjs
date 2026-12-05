import fs from 'node:fs';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { VRMLoaderPlugin, VRMSpringBoneLoaderPlugin } from '@pixiv/three-vrm';
import * as THREE from 'three';
const GLB = process.argv[2];
const FLIP = process.argv[3] === '1';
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

// ---- 如果 FLIP:翻转 walk 里 8 根 skirt_01 的 quaternion 关键帧符号 ----
if (FLIP) {
  const walk = gltf.animations.find((a) => a.name === 'walk_cycle');
  const clips = walk?.clips ?? [walk];
  for (const clip of clips) {
    const flipNames = new Set();
    
    const flipNames2 = new Set();
    
    let flipped = 0;
    for (const tr of clip.tracks) {
      if (!tr.name.includes('rotation')) continue;
      const boneName = tr.name.replace('.rotation','');
      if (/^DEF-skirt_01\d$/.test(boneName)) {
        const q = tr.values; // 4*n floats
        // 翻转四元数:q -> (1-q.x, 1-q.y, 1-q.z, 1-q.w)? 不对
        // 旋转 X 轴 ±θ 镜像:把 X 分量的符号翻 (x->-x, w 不变对共轭是 θ->-θ)
        for (let i = 0; i < q.length; i += 4) {
          q[i] = -q[i];
        }
        flipped++;
      }
    }
    console.log(`FLIP: walk 翻转 ${flipped} 条 rotation track`);
  }
  gltf.animations = gltf.animations.map((a) => a === walk ? walk : a);
}

// ---- 驱动 walk:用 AnimationMixer 播 walk_cycle ----
const walk = gltf.animations.find((a) => a.name === 'walk_cycle');
if (!walk) { console.log(JSON.stringify({err:'no walk_cycle', anims: gltf.animations.map(a=>a.name)})); process.exit(0); }
const mixer = new THREE.AnimationMixer(vrm.scene);
const action = mixer.clipAction(walk);
action.play();

// 跟踪对象
const thighL = findBone(vrm.scene, 'DEF-thighL');
const hem = findBone(vrm.scene, 'DEF-skirt_020');
const hemRoot = findBone(vrm.scene, 'DEF-skirt_010');
if (!thighL || !hem || !hemRoot) { console.log(JSON.stringify({err:'bone missing', thigh:!!thighL, hem:!!hem, hemRoot:!!hemRoot})); process.exit(0); }

// 采样 60 帧:thigh 前倾角(绕 X)+ hem 尾端方向的前向分量
const frames = [];
for (let i = 0; i < 60; i++) {
  mixer.update(1/60);
  if (springMgr) springMgr.update(1/60);
  // thigh X 旋转角
  const tq = thighL.quaternion;
  const thighAng = 2 * Math.atan2(Math.abs(tq.x * tq.w + tq.y * tq.z), Math.abs(tq.x*tq.x + tq.w*tq.w - 0.5)) * 180 / Math.PI;
  // hem 方向:skirt_02.0 world pos - skirt_01.0 world pos
  const h1 = new THREE.Vector3(); hemRoot.getWorldPosition(h1);
  const h2 = new THREE.Vector3(); hem.getWorldPosition(h2);
  const dir = h2.sub(h1).normalize();
  frames.push({ f: i, thighDeg: +thighAng.toFixed(2), hemX: +dir.x.toFixed(3), hemY: +dir.y.toFixed(3), hemZ: +dir.z.toFixed(3) });
}
console.log(JSON.stringify({ walk: walk.name, hemSample: frames.filter((o) => o.f % 6 === 0).slice(0, 10), full: frames }));
