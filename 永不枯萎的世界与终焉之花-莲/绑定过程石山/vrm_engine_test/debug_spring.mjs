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

// List all spring bone nodes
console.log('=== Spring bone nodes ===');
if (springMgr) {
  // three-vrm spring bone manager has rootBones
  console.log('rootBones count:', springMgr.rootBones?.length ?? 'unknown');
  if (springMgr.rootBones) {
    for (const rb of springMgr.rootBones) {
      console.log('  root:', rb.name, 'parent:', rb.parent?.name ?? 'none');
    }
  }
}

// Find a skirt bone and check its state
function findBone(root, name) {
  let found = null;
  root.traverse((o) => { if (o.name === name) found = o; });
  return found;
}
const sb = findBone(vrm.scene, 'DEF-skirt_010');
if (sb) {
  console.log('\n=== DEF-skirt_010 ===');
  console.log('position:', sb.position.toArray().map(v=>v.toFixed(4)));
  console.log('quaternion:', sb.quaternion.toArray().map(v=>v.toFixed(4)));
  console.log('parent:', sb.parent?.name ?? 'none');
  console.log('scale:', sb.scale.toArray());
  
  // Check if it's a spring bone
  const isSpring = springMgr?.rootBones?.some(rb => {
    let cur = sb;
    while (cur) { if (cur === rb) return true; cur = cur.parent; }
    return false;
  });
  console.log('is spring bone (descendant of rootBone):', isSpring);
}

// Run 120 frames and check if anything moves
const q0 = sb?.quaternion.clone();
console.log('\n=== After 120 frames (gravity test) ===');
for (let i = 0; i < 120; i++) {
  if (springMgr) springMgr.update(1/60);
  if (vrm) vrm.update(1/60);
}
if (sb && q0) {
  const angle = 2 * Math.acos(Math.min(1, Math.abs(q0.dot(sb.quaternion)))) * 180 / Math.PI;
  console.log('DEF-skirt_010 angle change:', angle.toFixed(2), '°');
  console.log('quaternion after:', sb.quaternion.toArray().map(v=>v.toFixed(4)));
}

// Check all DEF-skirt bones
console.log('\n=== All DEF-skirt bones ===');
vrm.scene.traverse((o) => {
  if (o.name.startsWith('DEF-skirt')) {
    const q = o.quaternion;
    const angle = 2 * Math.acos(Math.min(1, Math.abs(q0?.dot(q) ?? 1))) * 180 / Math.PI;
    console.log(o.name, 'angle from rest:', angle.toFixed(2), '°', 'parent:', o.parent?.name ?? 'none');
  }
});
