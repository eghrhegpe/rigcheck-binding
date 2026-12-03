"""看 DEF-thigh.L 的 rotation 轨道是否逐帧变化（真动画 vs 恒定偏移）"""
import json, struct, sys, math
P = sys.argv[sys.argv.index("--") + 1]
data = open(P,"rb").read()
jl = struct.unpack_from("<I",data,12)[0]
g = json.loads(data[20:20+jl]); bin_off = 20+8+jl
def acc(idx):
    a=g["accessors"][idx]; bv=g["bufferViews"][a["bufferView"]]
    st=bin_off+bv.get("byteOffset",0)+a.get("byteOffset",0)
    fmt={5126:"f",5125:"I",5123:"H",5121:"B"}[a["componentType"]]
    nc={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}[a["type"]]
    v=struct.unpack_from(f"<{a['count']*nc}{fmt}",data,st)
    return [list(v[i*nc:(i+1)*nc]) for i in range(a["count"])]
def ang(q): return math.degrees(2*math.acos(min(1.0,abs(q[3]))))
for an in g["animations"]:
    if an["name"]!="walk_cycle": continue
    for ch in an["channels"]:
        if ch["target"]["path"]!="rotation": continue
        node=g["nodes"][ch["target"]["node"]]["name"]
        if node!="DEF-thigh.L": continue
        out=acc(an["samplers"][ch["sampler"]]["output"])
        angs=[ang(q) for q in out]
        print(f"  {node}: min={min(angs):.1f} max={max(angs):.1f} span={max(angs)-min(angs):.1f}deg")
        print(f"  first5 angles={[round(a,1) for a in angs[:5]]}")
        print("  ANIMATED" if max(angs)-min(angs)>5 else "  CONSTANT(broken)")
