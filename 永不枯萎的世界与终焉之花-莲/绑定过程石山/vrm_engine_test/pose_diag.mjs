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
function findBone(root, name) { let f=null; root.traverse((o)=>{if(o.name===name)f=o;}); return f; }
const thighL = findBone(scene,'DEF-thighL');
const shinL = findBone(scene,'DEF-shinL');
const spine = findBone(scene,'DEF-spine');
function snap() {
  scene.updateMatrixWorld(true);
  return {
    thighL_y: +thighL.getWorldPosition(new THREE.Vector3()).y.toFixed(3),
    shinL_y: +shinL.getWorldPosition(new THREE.Vector3()).y.toFixed(3),
    spine_y: +spine.getWorldPosition(new THREE.Vector3()).y.toFixed(3),
  };
}
console.log('standing:', JSON.stringify(snap()));
// 摆坐姿
const e = THREE.MathUtils.degToRad;
const qT = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1,0,0), e(-90));
const qS = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1,0,0), e(90));
thighL.quaternion.copy(qT);
shinL.quaternion.copy(qS);
if (springMgr) for (let i=0;i<180;i++) springMgr.update(1/60);
console.log('sitting :', JSON.stringify(snap()));
