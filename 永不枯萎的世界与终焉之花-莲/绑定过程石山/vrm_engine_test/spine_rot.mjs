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
if (!walk) { console.log(JSON.stringify({err:'no walk'})); process.exit(0); }
const mixer = new THREE.AnimationMixer(scene);
mixer.clipAction(walk).play();
const bones = ['DEF-spine','DEF-spine001','DEF-spine003','DEF-spine005','DEF-thighL','DEF-thighR']
  .map((n)=>findBone(scene,n)).filter(Boolean);
console.error('found:', bones.map(b=>b.name));
const angles = {};
for (let i=0;i<60;i++){
  mixer.update(1/60);
  scene.updateMatrixWorld(true);
  bones.forEach((b)=>{
    // 局部四元数转欧拉
    const e = new THREE.Euler().setFromQuaternion(b.quaternion, 'XYZ');
    const key = b.name;
    if (!angles[key]) angles[key] = {x:[],y:[],z:[]};
    angles[key].x.push(THREE.MathUtils.radToDeg(e.x));
    angles[key].y.push(THREE.MathUtils.radToDeg(e.y));
    angles[key].z.push(THREE.MathUtils.radToDeg(e.z));
  });
}
const out = {};
for (const k in angles){
  const a = angles[k];
  const r = (v)=> +(Math.max(...v)-Math.min(...v)).toFixed(2);
  out[k] = { x: r(a.x), y: r(a.y), z: r(a.z) };
}
console.log(JSON.stringify(out));
