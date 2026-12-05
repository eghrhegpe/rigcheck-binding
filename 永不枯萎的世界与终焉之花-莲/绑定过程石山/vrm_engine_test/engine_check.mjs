// engine_check.mjs — 拿 three-vrm（真 VRM 引擎实现，VRM 1.0 原生）验 lian_tri_atlas_vrm.glb
// 目的不是渲染，是回答 docs/731 §五 的问题：注入的 VRMC_vrm 映射，引擎认不认。
// 判据：
//   E1 解析成功（GLTFLoader + VRMLoaderPlugin 不抛）
//   E2 15 必需骨在引擎侧全部 getBoneNode 命中（不是我们自己的 JSON 自查）
//   E3 vrm.update() 跑通（引擎自己的 humanoid/lookAt/spring 管线，抛错=映射不可用）
//   E4 转 hips → 语义骨世界坐标真的跟着动（retarget 通道活的，不是空壳映射）
//   E5 meta / expressions / blendshape 计数（说明「表情未做」在引擎侧长什么样）
//   E6 自带动作 clip 仍在（注入没洗掉动画）
import fs from 'node:fs';
import path from 'node:path';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { VRMLoaderPlugin, VRMUtils } from '@pixiv/three-vrm';

const GLB = process.argv[2];
if (!GLB) { console.error('usage: node engine_check.mjs <vrm.glb>'); process.exit(2); }

const REQUIRED = ['hips','spine','chest','upperChest','neck','head',
  'leftUpperArm','leftLowerArm','leftHand','rightUpperArm','rightLowerArm','rightHand',
  'leftUpperLeg','leftLowerLeg','leftFoot','rightUpperLeg','rightLowerLeg','rightFoot'];

// three-vrm 在 Node 里没有 DOM；GLTFLoader 只需要 URL.createObjectURL 之外的东西，
// 但 parse() 吃 ArrayBuffer 不碰 DOM。给几个可能被触碰的全局兜底，避免误判成「文件坏」。
globalThis.self ??= globalThis;

const loader = new GLTFLoader();
loader.register((parser) => new VRMLoaderPlugin(parser));

const buf = fs.readFileSync(GLB);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);

const out = { file: path.basename(GLB), size_bytes: buf.length };

const gltf = await new Promise((res, rej) =>
  loader.parse(ab, '', res, (e) => rej(e?.message || e)));

out.E1_parse = 'OK';
const vrm = gltf.userData?.vrm;
if (!vrm) { console.error('解析成功但无 VRM 扩展（userData.vrm 缺失）'); process.exit(1); }

// ── E2 必需骨 ──
const bones = {};
for (const b of REQUIRED) {
  const n = vrm.humanoid?.getNormalizedBoneNode(b) ?? vrm.humanoid?.getRawBoneNode?.(b);
  bones[b] = n ? (vrm.humanoid.getRawBoneNode(b)?.name ?? 'normalized') : null;
}
const missing = REQUIRED.filter((b) => !bones[b]);
out.E2_required_bones = { total: REQUIRED.length, resolved: REQUIRED.length - missing.length, missing };

// ── E3 引擎管线 ──
try { vrm.update(0.016); out.E3_update = 'OK'; }
catch (e) { out.E3_update = 'THROW: ' + e.message; }

// ── E4 retarget 通道活性：走引擎正门 `setNormalizedPose` + `update()`，
//    **逐骨各自转 28.6°**、看对应 raw 骨自身旋转是否跟随。
//    为什么不是「转 hips 看手脚」：本仓交付件 raw 层级平铺（腿臂直接挂 armature 根，
//    vrm_inject.py 文档头定案：重挂会改形变数字），平铺下转 hips 手不动是层级使然，
//    不算映射判据。真实 retarget 应用是逐骨喂姿态（Animator 出全骨架），逐骨跟随才是活性。
const { Euler, Quaternion } = await import('three');
const probeSet = ['hips','spine','chest','neck','head',
  'leftUpperArm','leftLowerArm','leftHand','rightUpperArm','rightLowerArm','rightHand',
  'leftUpperLeg','leftLowerLeg','leftFoot','rightUpperLeg','rightLowerLeg','rightFoot'];
const q_rot = new Quaternion().setFromEuler(new Euler(0, 0, 0.5)); // 绕 Z ~28.6°
const raw0 = {};
for (const b of probeSet) raw0[b] = vrm.humanoid.getRawBoneNode(b).quaternion.clone();
const follow = {};
for (const b of probeSet) {
  vrm.humanoid.setNormalizedPose({ [b]: { rotation: [q_rot.x, q_rot.y, q_rot.z, q_rot.w] } });
  vrm.humanoid.update();
  const q1 = vrm.humanoid.getRawBoneNode(b).quaternion;
  follow[b] = +(2 * Math.acos(Math.min(1, Math.abs(raw0[b].dot(q1)))) * 180 / Math.PI).toFixed(1);
  vrm.humanoid.resetNormalizedPose();
  vrm.humanoid.update();
}
const nFollow = Object.values(follow).filter((d) => d > 20).length;
out.E4_retarget_via_normalized_pose = {
  note: '逐骨 setNormalizedPose(Z28.6°)+update 后 raw 骨自身跟随角(°)；≈28.6=通道活，≈0=映射空壳',
  follow_deg: follow, followed: `${nFollow}/${probeSet.length}`,
};

// ── E5 meta / expressions / blendshape ──
out.E5_meta = {
  name: vrm.meta?.name ?? vrm.meta?.meta?.name,
  specVersion: vrm.meta?.specVersion,
  authors: (vrm.meta?.authors ?? []).map((a) => a?.name ?? a),
};
const expr = vrm.expressionManager;
out.E5_expressions = {
  manager_present: !!expr,
  registered: expr ? expr.expressions.map((e) => e.name) : [],
  preset_names_in_spec: ['happy','angry','sad','relaxed','surprised','aa','ih','ou','ee','oh','blink','lookUp','lookDown','lookLeft','lookRight','neutral'],
};
let meshes = 0, prims = 0, blendshapes = 0;
gltf.scene.traverse((o) => {
  if (o.isMesh) {
    meshes++;
    const p = o.geometry?.attributes?.morphAttributes ? Object.keys(o.geometry.attributes.morphAttributes) : [];
    prims += (o.geometry?.morphTargetsRelative !== undefined && p.length) ? 1 : 0;
    if (o.morphTargetDictionary) blendshapes += Object.keys(o.morphTargetDictionary).length;
  }
});
out.E5_geometry = { meshes, blendshape_targets: blendshapes };

// ── E6 动画 ──
out.E6_animations = { clips: (gltf.animations ?? []).map((c) => ({ name: c.name, tracks: c.tracks.length, duration_s: +c.duration.toFixed(2) })) };

// ── 引擎侧清理（VRMUtils 是引擎自己的合规修正：去冗余骨 / 反转朝向）──
try {
  VRMUtils.removeUnnecessaryJoints(gltf.scene);
  out.E7_removeUnnecessaryJoints = 'OK';
} catch (e) { out.E7_removeUnnecessaryJoints = 'THROW: ' + e.message; }

console.log(JSON.stringify(out, null, 1));
