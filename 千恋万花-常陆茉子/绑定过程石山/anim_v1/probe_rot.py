"""查 walk_cycle 里肢体/躯干 rotation 轨道是否真的转了（非 identity）"""
import json, struct, sys
P = sys.argv[sys.argv.index("--") + 1]
data = open(P, "rb").read()
jl = struct.unpack_from("<I", data, 12)[0]
g = json.loads(data[20:20+jl])
bin_off = 20 + 8 + jl
def acc(idx):
    a = g["accessors"][idx]
    bv = g["bufferViews"][a["bufferView"]]
    st = bin_off + bv.get("byteOffset",0) + a.get("byteOffset",0)
    fmt = {5126:"f",5125:"I",5123:"H",5121:"B"}[a["componentType"]]
    nc = {"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}[a["type"]]
    vals = struct.unpack_from(f"<{a['count']*nc}{fmt}", data, st)
    return [list(vals[i*nc:(i+1)*nc]) for i in range(a["count"])]
for an in g["animations"]:
    if an["name"] != "walk_cycle":
        continue
    seen = 0
    for ch in an["channels"]:
        if ch["target"]["path"] != "rotation":
            continue
        node = g["nodes"][ch["target"]["node"]]["name"]
        if not any(k in node for k in ("thigh","upper_arm","spine","shin")):
            continue
        out = acc(an["samplers"][ch["sampler"]]["output"])
        maxang = max(2*__import__("math").acos(min(1.0, abs(v[3]))) for v in out)
        print(f"  {node:24s} keys={len(out)} maxrot={__import__('math').degrees(maxang):6.1f}deg")
        seen += 1
        if seen >= 10:
            break
