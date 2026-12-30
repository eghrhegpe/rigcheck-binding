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

async function sample(file, count, motion, radius, power = 1) {
  // Keep binary offsets intact. Only geometry and skinning are needed.
  let data = fs.readFileSync(file);
  const chunk = data.subarray(20, 20 + data.readUInt32LE(12));
  const doc = JSON.parse(chunk);
  assert.equal(doc.extensions.VRMC_springBone.colliders?.length ?? 0, count);
  for (const c of doc.extensions.VRMC_springBone.colliders ?? []) {
    assert.equal(c.shape.capsule.radius, 0.039);
    c.shape.capsule.radius = radius / 1000;
  }
  for (const key of ['images','textures','samplers','materials']) delete doc[key];
  for (const mesh of doc.meshes) for (const p of mesh.primitives) delete p.material;
  const mid = power === 'bare' || power === 'bound';
  if (mid) {
    const root = doc.nodes.find(n => n.name === 'SKIRT-ROOT');
    const springs = doc.extensions.VRMC_springBone.springs;
    const source = springs.find(s => s.name === 'skirt_SKIRT-0-0');
    for (const [id,sign] of [[8,1],[9,-1]]) {
      const turn = new Quaternion().setFromAxisAngle(new Vector3(0,1,0),sign*Math.PI/8);
      const spring = structuredClone(source);
      spring.name = 'skirt_SKIRT-'+id+'-0';
      let parent = root;
      spring.joints.forEach((j,k) => {
        const n = structuredClone(doc.nodes[j.node]);
        delete n.children;
        n.name = 'SKIRT-'+id+'-'+k;
        if (!k) {
          n.translation = new Vector3(...n.translation).applyQuaternion(turn).toArray();
          n.rotation = turn.clone().multiply(new Quaternion(...n.rotation)).toArray();
        }
        j.node = doc.nodes.push(n)-1;
        (parent.children ??= []).push(j.node);
        parent = n;
      });
      springs.push(spring);
    }
  }
  const json = Buffer.from(JSON.stringify(doc));
  const padded = Buffer.alloc(Math.ceil(json.length/4)*4,32);
  padded.set(json);
  data = Buffer.concat([data.subarray(0,20), padded, data.subarray(20+chunk.length)]);
  data.writeUInt32LE(data.length,8);
  data.writeUInt32LE(padded.length,12);
  const loader = new GLTFLoader().register(p => new VRMLoaderPlugin(p));
  const { scene, userData: { vrm } } = await loader.parseAsync(Uint8Array.from(data).buffer, '');
  scene.updateMatrixWorld(true);
  const meshes = [];
  scene.traverse(o => { if (o.isSkinnedMesh) meshes.push(o); });
  assert.equal(meshes.length, 1);
  const [mesh] = meshes;
  const { skinIndex, skinWeight } = mesh.geometry.attributes;
  const extra = new Map();
  if (mid) {
    const joints = [...vrm.springBoneManager.joints].filter(j => /^SKIRT-[89]-/.test(j.bone.name));
    assert.equal(joints.length,4);
    assert(joints.every(j => j.colliderGroups.length === 2));
    for (const id of [8,9]) for (let k=0;k<3;k++) {
      const name = 'SKIRT-'+id+'-'+k;
      const bone = scene.getObjectByName(name);
      assert(bone);
      extra.set(name,mesh.skeleton.bones.push(bone)-1);
      mesh.skeleton.boneInverses.push(bone.matrixWorld.clone().invert());
    }
  }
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
  const trial = process.env.LIAN_TRIAL_DIR;
  let ids, output, changed = 0;
  if (trial) {
    const groups = [new Set(skirt), new Set(), new Set()];
    for (let i = 0; i < skinIndex.count; i++) {
      const names = Array.from({length:4}, (_,k) => mesh.skeleton.bones[skinIndex.getComponent(i,k)].name);
      const weights = names.map((_,k) => skinWeight.getComponent(i,k));
      for (const [j,side] of ['L','R'].entries()) {
        if (weights.reduce((a,w,k) => a + (names[k].startsWith('DEF-thigh'+side) ? w : 0),0) > .8)
          groups[j+1].add(i);
      }
      if (!groups[0].has(i)) continue;
      const sums = new Map();
      names.forEach((name,k) => {
        const chain = name.match(/^SKIRT-([0-9]+)-/)?.[1];
        if (chain && weights[k]) sums.set(chain,(sums.get(chain) ?? 0)+weights[k]);
      });
      if (sums.size !== 2 || !sums.has('0') || !(sums.has('1') || sums.has('7'))) continue;
      changed++;
      if (power === 1 || power === 'bare') continue;
      if (power === 'bound') {
        // Preserve the weight sum at each longitudinal level and use at most four slots.
        const side = sums.has('1') ? 1 : 7;
        const before = mesh.getVertexPosition(i,new Vector3());
        for (let k=0;k<3;k++) {
          const pair = [0,side].map(id => names.indexOf('SKIRT-'+id+'-'+k));
          if (!pair.every(j => j >= 0 && weights[j] > 0)) continue;
          const [a,b] = pair.sort((u,v) => weights[v]-weights[u]);
          const idx = extra.get('SKIRT-'+(side === 1 ? 8 : 9)+'-'+k);
          skinIndex.setComponent(i,b,idx);
          assert.equal(skinIndex.getComponent(i,b),idx);
          skinWeight.setComponent(i,a,weights[a]-weights[b]);
          skinWeight.setComponent(i,b,2*weights[b]);
        }
        assert(before.distanceTo(mesh.getVertexPosition(i,new Vector3())) < 1e-5);
      } else {
        const total = [...sums.values()].reduce((a,b)=>a+b);
        const norm = [...sums.values()].reduce((a,b)=>a+b**power,0);
        names.forEach((name,k) => {
          const sum = sums.get(name.match(/^SKIRT-([0-9]+)-/)?.[1]);
          if (sum) skinWeight.setComponent(i,k,weights[k]*sum**(power-1)*total/norm);
        });
      }
      assert(Math.abs(weights.reduce((a,w,k)=>a+w-skinWeight.getComponent(i,k),0)) < 1e-6);
    }
    assert(changed && groups.every(g => g.size));
    ids = [...new Set(groups.flatMap(g => [...g]))];
    const index = new Map(ids.map((id,i) => [id,i]));
    const faces = groups.map(g => {
      const result = [], a = mesh.geometry.index.array;
      for (let i=0;i<a.length;i+=3)
        if (g.has(a[i]) && g.has(a[i+1]) && g.has(a[i+2]))
          result.push([index.get(a[i]),index.get(a[i+1]),index.get(a[i+2])]);
      return result;
    });
    fs.mkdirSync(trial,{recursive:true});
    const meta = JSON.stringify({ids,faces,changed});
    const manifest = path.join(trial,'faces.json');
    if (fs.existsSync(manifest)) assert.equal(fs.readFileSync(manifest,'utf8'),meta);
    else fs.writeFileSync(manifest,meta);
    output = fs.openSync(path.join(trial,motion+'-'+power+'.bin'),'w');
  }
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
    if (trial) {
      const xyz = new Float32Array(ids.length*3);
      ids.forEach((id,i) => mesh.localToWorld(mesh.getVertexPosition(id,v)).toArray(xyz,3*i));
      fs.writeSync(output,xyz);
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
  if (trial) fs.closeSync(output);
  return { motion, ...(trial ? {power} : {}), count, radius, vertices: skirt.length, hits, peak, worstMm: +worst.toFixed(2), frame };
}

const radii = process.argv.slice(4).map(Number);
if (!radii.length) radii.push(39);
assert(radii.every(r => Number.isFinite(r) && r > 0));
for (const motion of process.env.LIAN_FRAME_DIR ? ['sit'] : ['rest','walk','left','right','sit']) {
  if (process.env.LIAN_TRIAL_DIR) {
    assert(!process.env.LIAN_FRAME_DIR && radii.length === 1 && radii[0] === 60);
    for (const power of process.env.LIAN_MID ? [1,'bare','bound'] : [1,2,0.5])
      console.log(JSON.stringify(await sample(process.argv[3],2,motion,60,power)));
    continue;
  }
  const control = await sample(process.argv[2], 0, motion, 0);
  console.log(JSON.stringify(control));
  for (const radius of radii) {
    const result = await sample(process.argv[3], 2, motion, radius);
    assert.equal(result.vertices, control.vertices);
    console.log(JSON.stringify(result));
  }
}
