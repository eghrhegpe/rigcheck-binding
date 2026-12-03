"""从立绘前视轮廓搭体素丛雨：mask → (x,z) 占用 → y 厚度挤出 → 顶点色采样 → GLB"""
from PIL import Image
import numpy as np
import json, struct, os

IMG = r"D:\GameDev\assets-3d-model\千恋万花-丛雨\常服-三视图\原图\congyu.png"
OUT = r"D:\GameDev\assets-3d-model\千恋万花-丛雨\.work\voxel\congyu_handvoxel.glb"
TARGET_H = 0.9995  # 世界身高（m），对齐丛雨交付

# ---------- 1 立绘 mask ----------
img = Image.open(IMG).convert("RGB")
arr = np.array(img).astype(np.int16)
H, W = arr.shape[:2]
bg = (arr[:,:,0]>235)&(arr[:,:,1]>235)&(arr[:,:,2]>235)
mask = ~bg
# 清噪：逐行去掉宽度<8px 的碎段（头发飘带/水印）
clean = np.zeros_like(mask)
for y in range(H):
    xs = np.where(mask[y])[0]
    if len(xs)==0: continue
    breaks = np.where(np.diff(xs)>1)[0]
    segs = np.split(xs, breaks+1)
    for seg in segs:
        if len(seg)>=8: clean[y, seg] = True
mask = clean
rows = np.where(mask.any(1))[0]
cols = np.where(mask.any(0))[0]
y0,y1,x0,x1 = rows.min(),rows.max(),cols.min(),cols.max()
img_h = y1-y0+1; img_w = x1-x0+1
print(f"MASK bbox x=[{x0},{x1}] y=[{y0},{y1}] {img_w}x{img_h}")

# ---------- 2 体素网格 ----------
VOX = 0.025
NX = int(round(img_w * VOX / TARGET_H))
NZ = int(round(img_h * VOX / TARGET_H))
scale = NX / img_w
print(f"VOX {VOX}m  grid {NX}x{NZ}  scale {scale:.4f} px->vox")

# 厚度带（按 z 占身高比例，参考丛雨 mesh 切片）: (z_start_frac, z_end_frac, y_voxels)
BANDS = [
    (0.000, 0.030, 2),   # 脚
    (0.030, 0.250, 2),   # 小腿
    (0.250, 0.480, 2),   # 大腿/裙内
    (0.480, 0.560, 3),   # 裙摆
    (0.560, 0.620, 5),   # 腰/腰带
    (0.620, 0.700, 4),   # 胸/腹
    (0.700, 0.760, 4),   # 肩
    (0.760, 0.840, 3),   # 颈/发际
    (0.840, 1.000, 4),   # 头
]
def depth_at(nz_from_top):
    frac = 1.0 - nz_from_top / NZ  # 0=脚,1=头
    for zs, ze, d in BANDS:
        if zs <= frac < ze: return d
    return 2

# ---------- 3 逐体素采样 ----------
occupied = {}  # (ix,iy,iz) -> rgb(0-1)
for iz in range(NZ):
    # 体素中心对应立绘 y
    img_y = int(y0 + (iz + 0.5) * img_h / NZ)
    if img_y >= H: img_y = H-1
    depth = depth_at(iz)
    y_start = -(depth // 2); y_end = y_start + depth
    # 立绘这一行的 x 范围（去噪后）
    xs = np.where(mask[img_y])[0]
    if len(xs)==0: continue
    xmin, xmax = xs.min(), xs.max()
    for ix in range(NX):
        img_x = int(x0 + (ix + 0.5) * img_w / NX)
        if img_x < xmin or img_x > xmax: continue
        # mask 采样：取 3x3 邻域多数
        y_lo=max(0,img_y-2); y_hi=min(H,img_y+3)
        x_lo=max(0,img_x-2); x_hi=min(W,img_x+3)
        patch = mask[y_lo:y_hi, x_lo:x_hi]
        if patch.sum() < patch.size*0.3: continue
        # 腿部分离（裙摆以下 z<0.48）
        frac = 1.0 - (iz+0.5)/NZ
        if frac < 0.48:
            # 丛雨双腿在立绘 x=[约420,720]/1120；中线 ~570
            img_center = (xmin+xmax)//2
            cx = (ix+0.5)*img_w/NX + x0
            if abs(cx - img_center) < img_w*0.03 and img_y>1300:
                continue  # 双腿缝隙
        rgb = arr[img_y, img_x] / 255.0
        for iy in range(y_start, y_end):
            occupied[(ix,iy,iz)] = tuple(rgb)

print(f"OCCUPIED {len(occupied)} voxels")
# ---------- 4 出 mesh（surface culling）----------
verts=[]; colors=[]; faces=[]; vidx={}
DIRS=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]
CORNERS=[(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)]
FQ=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(3,7,6,2),(0,4,7,3),(1,2,6,5)]
def vid(p):
    k=vidx.get(p)
    if k is None:
        k=len(verts); vidx[p]=k
        verts.append(p); colors.append(occupied[p[:3] if False else (p[0],p[1],p[2])] if False else (0,0,0))
    return k
# 重写：颜色按体素
verts=[]; colors=[]; faces=[]; vidx={}
def addv(p, col):
    k=vidx.get(p)
    if k is None:
        k=len(verts); vidx[p]=k
        verts.append(p); colors.append(col)
    return k
for (ix,iy,iz), col in occupied.items():
    for d,fq in zip(DIRS,FQ):
        nb=(ix+d[0],iy+d[1],iz+d[2])
        if nb in occupied: continue
        ids=[addv((ix+C[0],iy+C[1],iz+C[2]), col) for C in [CORNERS[i] for i in fq]]
        faces.append(ids)
print(f"MESH {len(verts)} verts / {len(faces)} faces")
# ---------- 5 导 GLB ----------
def to_world(p):
    # 体素 (ix, iy=深度, iz=高) -> glTF Y-up (x, y=高, z=深度)
    wx = (p[0] - NX/2) * VOX
    wy = p[2] * VOX              # 高 -> glTF Y
    wz = p[1] * VOX              # 深度 -> glTF Z
    return (wx, wy, wz)
wverts = np.array([to_world(p) for p in verts], dtype=np.float32)
wcolors = np.array(colors, dtype=np.float32)
# 每个四边形面拆成 2 三角（0,1,2 + 0,2,3）
tri_indices = []
for f in faces:
    tri_indices += [f[0],f[1],f[2], f[0],f[2],f[3]]
indices = np.array(tri_indices, dtype=np.uint32)
# 简单法线：每面算
fnormals=[]
for f in faces:
    a,b,c = [np.array(wverts[i]) for i in f[:3]]
    n = np.cross(b-a, c-a); ln=np.linalg.norm(n)
    fnormals.append(n/ln if ln>0 else np.array([0,0,1],np.float32))
# 顶点法线=相邻面平均
vnorm = np.zeros_like(wverts)
for f,n in zip(faces, fnormals):
    for i in f: vnorm[i]+=n
ln=np.linalg.norm(vnorm,axis=1,keepdims=True); ln[ln==0]=1; vnorm/=ln
wverts=wverts.astype(np.float32); vnorm=vnorm.astype(np.float32); wcolors=wcolors.astype(np.float32)
json_data={"asset":{"version":"2.0","generator":"congyu-handvoxel from illustration"},"scene":0,"scenes":[{"nodes":[0]}],
  "nodes":[{"name":"congyu_handvoxel","mesh":0}],
  "meshes":[{"name":"congyu_handvoxel","primitives":[{"attributes":{"POSITION":0,"NORMAL":1,"COLOR_0":2},"indices":3,"material":0}]}],
  "materials":[{"name":"Voxel_VertexPalette","pbrMetallicRoughness":{"baseColorFactor":[1,1,1,1],"roughnessFactor":1,"metallicFactor":0}}],
  "buffers":[{"byteLength":0}],"bufferViews":[],"accessors":[]}
chunks=[]; off=0
def align4():
    global off
    padlen=(-off)%4
    if padlen:
        chunks.append(b"\x00"*padlen); off+=padlen
def add(arr, comp_type, acc_type, target):
    global off
    align4()
    raw=arr.tobytes()
    view=len(json_data["bufferViews"])
    json_data["bufferViews"].append({"buffer":0,"byteOffset":off,"byteLength":len(raw),"target":target})
    chunks.append(raw); off+=len(raw)
    size={"VEC3":3,"SCALAR":1}[acc_type]
    # wverts 是 (N,3)：count=N（顶点数）。indices 是 1D：count=len
    count = len(arr) if arr.ndim==2 else len(arr)
    acc={"bufferView":view,"componentType":comp_type,"count":count,"type":acc_type}
    if acc_type=="VEC3":
        acc["min"]=[float(arr[:,i].min()) for i in range(3)]
        acc["max"]=[float(arr[:,i].max()) for i in range(3)]
    json_data["accessors"].append(acc)
    return len(json_data["accessors"])-1
add(wverts,5126,"VEC3",34962); add(vnorm,5126,"VEC3",34962); add(wcolors,5126,"VEC3",34962)
add(indices,5125,"SCALAR",34963)
json_data["buffers"][0]["byteLength"]=off
jbuf=json.dumps(json_data,separators=(',',':')).encode(); jpad=b" "*((-len(jbuf))%4)
binbuf=b"".join(chunks)
total=12+8+len(jbuf)+len(jpad)+8+len(binbuf)
import io
out=io.BytesIO()
out.write(struct.pack("<III",0x46546C67,2,total))
out.write(struct.pack("<II",len(jbuf)+len(jpad),0x4E4F534A)); out.write(jbuf); out.write(jpad)
out.write(struct.pack("<II",len(binbuf),0x004E4942)); out.write(binbuf)
with open(OUT,"wb") as f: f.write(out.getvalue())
print(f"WROTE {OUT} {os.path.getsize(OUT)//1024} KB")
