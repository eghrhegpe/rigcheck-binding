import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';

const dep = p => import(pathToFileURL(path.join(process.env.RIGCHECK_SPRING_NODE_MODULES, p)));
const { Vector3, Quaternion, Line3 } = await dep('three/build/three.module.js');
const { GLTFLoader } = await dep('three/examples/jsm/loaders/GLTFLoader.js');
const { VRMLoaderPlugin } = await dep('@pixiv/three-vrm/lib/three-vrm.module.js');
globalThis.self ??= globalThis;
const pos = node => node.getWorldPosition(new Vector3());

async function sample(file, count, motion, radius) {
  // Keep binary offsets intact. Only geometry and skinning are needed.
  const data = fs.readFileSync(file);
  const chunk = data.subarray(20, 20 + data.readUInt32LE(12));
  const doc = JSON.parse(chunk);
  assert.equal(doc.extensions.VRMC_springBone.colliders?.length ?? 0, count);
  for (const c of doc.extensions.VRMC_springBone.colliders ?? []) {
    assert.equal(c.shape.capsule.radius, 0.039);
    c.shape.capsule.radius = radius / 1000;
  }
  for (const key of ['images','textures','samplers','materials']) delete doc[key];
  for (const mesh of doc.meshes) for (const p of mesh.primitives) delete p.material;
  const json = Buffer.from(JSON.stringify(doc));
  assert(json.length <= chunk.length);
  chunk.fill(32).set(json);
  const loader = new GLTFLoader().register(p => new VRMLoaderPlugin(p));
  const { scene, userData: { vrm } } = await loader.parseAsync(Uint8Array.from(data).buffer, '');
  scene.updateMatrixWorld(true);
  const meshes = [];
  scene.traverse(o => { if (o.isSkinnedMesh) meshes.push(o); });
  assert.equal(meshes.length, 1);
  const [mesh] = meshes;
  const { skinIndex, skinWeight } = mesh.geometry.attributes;
  const skirt = [];
  for (let i = 0; i < skinIndex.count; i++) {
    let w = 0;
    for (let j = 0; j < 4; j++) {
      const bone = mesh.skeleton.bones[skinIndex.getComponent(i,j)];
      if (/^SKIRT-\d/.test(bone.name)) w += skinWeight.getComponent(i,j);
    }
    if (w > 0.5) skirt.push(i);
  }
  assert(skirt.length);
  const legs = ['left','right'].map(side => {
    const bone = key => vrm.humanoid.getRawBoneNode(side + key);
    const hip = bone('UpperLeg'), knee = bone('LowerLeg');
    const forward = pos(bone('Toes')).sub(pos(bone('Foot'))).setY(0).normalize();
    assert(forward.length() > 0.99);
    const axis = new Vector3(0,-1,0).cross(forward);
    function drive(node) {
      const rest = node.quaternion.clone();
      const local = axis.clone().applyQuaternion(node.getWorldQuaternion(new Quaternion()).invert());
      return deg => node.quaternion.copy(rest).multiply(new Quaternion().setFromAxisAngle(local, deg*Math.PI/180));
    }
    return { hip, knee, lift: drive(hip), bend: drive(knee), forward };
  });
  const v = new Vector3(), closest = new Vector3();
  let hits = 0, peak = 0, worst = 0, frame = -1;
  for (let t = -60; t < 120; t++) {
    legs.forEach(({lift,bend}, i) => {
      const phase = t < 0 ? 0 : Math.sin(t*Math.PI/30)*(i ? -1 : 1);
      const ramp = Math.min(1, Math.max(0,t/60));
      const angle = motion === 'walk' ? 30*phase : motion === 'sit' ? 90*ramp :
        motion === ['left','right'][i] ? 60*ramp : 0;
      lift(angle);
      bend(motion === 'sit' ? -angle : motion === 'walk' ? -Math.max(0,angle) : 0);
    });
    scene.updateMatrixWorld(true);
    vrm.springBoneManager.update(1/60);
    scene.updateMatrixWorld(true);
    if (t < 0) continue;
    const segments = legs.map(({hip,knee,forward}) => {
      const line = new Line3(pos(hip),pos(knee));
      if (motion === 'sit' && t === 119) assert(line.delta(new Vector3()).normalize().dot(forward) > 0.95);
      return line;
    });
    if (process.env.LIAN_FRAME_DIR && motion === 'sit' && (t === 0 || t === 57)) {
      const vertices = Array.from({length: skinIndex.count}, (_, i) => {
        const weights = {};
        for (let k = 0; k < 4; k++) {
          const w = skinWeight.getComponent(i,k);
          if (w) weights[mesh.skeleton.bones[skinIndex.getComponent(i,k)].name] = w;
        }
        return [mesh.localToWorld(mesh.getVertexPosition(i,v)).toArray(), weights];
      });
      const joints = [...vrm.springBoneManager.joints].filter(j => j.bone.name.startsWith('SKIRT')).map(j => ({
        bone: j.bone.name, child: j.child.name, head: pos(j.bone).toArray(), tail: pos(j.child).toArray(),
        hit: j.settings.hitRadius, gaps: j.colliderGroups.flatMap(g => g.colliders.map(c =>
          c.shape.calculateCollision(c.colliderMatrix, pos(j.child), j.settings.hitRadius, new Vector3())))
      }));
      assert.equal(joints.length,16);
      assert(joints.every(j => j.gaps.length === count));
      // Isolate the two bone contributions at the v24 60 mm worst proxy vertex.
      const witness = 47429;
      const rigid = {};
      for (let k = 0; k < 4; k++) {
        if (!skinWeight.getComponent(witness,k)) continue;
        const idx = skinIndex.getComponent(witness,k);
        const bone = mesh.skeleton.bones[idx];
        rigid[bone.name] = new Vector3().fromBufferAttribute(mesh.geometry.attributes.position,witness)
          .applyMatrix4(mesh.bindMatrix).applyMatrix4(mesh.skeleton.boneInverses[idx])
          .applyMatrix4(bone.matrixWorld).applyMatrix4(mesh.bindMatrixInverse).applyMatrix4(mesh.matrixWorld).toArray();
      }
      fs.writeFileSync(path.join(process.env.LIAN_FRAME_DIR, 'sit-' + radius + '-' + t + '.json'),
        JSON.stringify({vertices, joints, witness, rigid, indices: Array.from(mesh.geometry.index.array), segments}));
    }
    let inside = 0;
    for (const i of skirt) {
      mesh.localToWorld(mesh.getVertexPosition(i,v));
      const depth = 39 - 1000*Math.min(...segments.map(s => v.distanceTo(s.closestPointToPoint(v,true,closest))));
      assert(Number.isFinite(depth));
      if (depth > 0) inside++;
      if (depth > worst) { worst = depth; frame = t; }
    }
    hits += inside;
    peak = Math.max(peak,inside);
  }
  return { motion, count, radius, vertices: skirt.length, hits, peak, worstMm: +worst.toFixed(2), frame };
}

const radii = process.argv.slice(4).map(Number);
if (!radii.length) radii.push(39);
assert(radii.every(r => Number.isFinite(r) && r > 0));
for (const motion of process.env.LIAN_FRAME_DIR ? ['sit'] : ['rest','walk','left','right','sit']) {
  const control = await sample(process.argv[2], 0, motion, 0);
  console.log(JSON.stringify(control));
  for (const radius of radii) {
    const result = await sample(process.argv[3], 2, motion, radius);
    assert.equal(result.vertices, control.vertices);
    console.log(JSON.stringify(result));
  }
}
