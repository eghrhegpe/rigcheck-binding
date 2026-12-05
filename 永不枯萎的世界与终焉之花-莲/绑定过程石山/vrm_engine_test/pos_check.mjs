import fs from 'node:fs';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { VRMLoaderPlugin } from '@pixiv/three-vrm';
const GLB = process.argv[2];
globalThis.self ??= globalThis;
const loader = new GLTFLoader();
loader.register((parser) => new VRMLoaderPlugin(parser));
const buf = fs.readFileSync(GLB);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteLength);
const gltf = await loader.parseAsync(ab, '');
// 找 mesh
let mesh = null;
gltf.scene.traverse((o) => { if (o.isMesh && !mesh) mesh = o; });
const pos = mesh.geometry.attributes.position;
console.log('count:', pos.count);
for (let i = 0; i < 5; i++) {
  console.log(`v${i}: (${pos.getX(i).toFixed(4)}, ${pos.getY(i).toFixed(4)}, ${pos.getZ(i).toFixed(4)})`);
}
// 找 Y 最大最小
let minY = 1e9, maxY = -1e9;
for (let i = 0; i < pos.count; i++) {
  const y = pos.getY(i);
  if (y < minY) minY = y;
  if (y > maxY) maxY = y;
}
console.log(`Y range: [${minY.toFixed(4)}, ${maxY.toFixed(4)}]`);
