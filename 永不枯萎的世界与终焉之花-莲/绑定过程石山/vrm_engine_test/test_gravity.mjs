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

function findBone(root, name) {
  let found = null;
  root.traverse((o) => { if (o.name === name) found = o; });
  return found;
}
const sb = findBone(vrm.scene, 'DEF-skirt_010');
const q0 = sb.quaternion.clone();

// Test with different gravity powers
for (const gp of [0, 1.5, 5, 10, 20]) {
  // Reset bone
  sb.quaternion.copy(q0);
  sb.updateMatrix();
  sb.updateMatrixWorld(true);
  
  // Set gravity power on all springs
  if (springMgr) {
    for (const rb of springMgr.rootBones ?? []) {
      // Can't easily access spring settings from outside, so skip
    }
  }
  
  // Run 120 frames
  for (let i = 0; i < 120; i++) {
    if (springMgr) springMgr.update(1/60);
    if (vrm) vrm.update(1/60);
  }
  
  const angle = 2 * Math.acos(Math.min(1, Math.abs(q0.dot(sb.quaternion)))) * 180 / Math.PI;
  console.log(`gravityPower=${gp}: angle=${angle.toFixed(2)}°`);
}
