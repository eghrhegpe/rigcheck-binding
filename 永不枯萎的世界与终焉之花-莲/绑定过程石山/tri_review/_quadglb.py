import json, struct, os, sys
p=r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\四边面原始模型\2-智能拓扑重生成-前一个与后一个哪个好\莲-水手服2.glb"
data=open(p,'rb').read(); off=12; chunks={}
while off<len(data):
    clen,ctype=struct.unpack('<II',data[off:off+8]); chunks[ctype]=data[off+8:off+8+clen]
    off+=8+clen+((4-(clen%4))%4 if clen%4 else 0)
j=json.loads(chunks[0x4E4F534A].decode('utf-8'))
print('meshes',len(j['meshes']),'nodes',len(j['nodes']),'materials',len(j.get('materials',[])),'images',len(j.get('images',[])))
print('samplers',json.dumps(j.get('samplers',[]),ensure_ascii=False))
name_of={}
for n in j['nodes']:
    if 'mesh' in n: name_of[n['mesh']]=n['name']
for mi,m in enumerate(j['meshes']):
    pr=m['primitives'][0]; at=pr['attributes']
    nt=j['accessors'][pr['indices']]['count']//3
    acc=j['accessors'][at['POSITION']]
    print('  %-20s tris=%-6d attrs=%s bbox=(%.3f,%.3f,%.3f)->(%.3f,%.3f,%.3f)' % (name_of.get(mi,'?'),nt,sorted(at.keys()),acc['min'][0],acc['min'][1],acc['min'][2],acc['max'][0],acc['max'][1],acc['max'][2]))
for i,im in enumerate(j.get('images',[])):
    print('  image',i,im.get('mimeType'),im.get('name'))
for i,mt in enumerate(j.get('materials',[])):
    pbr=mt.get('pbrMetallicRoughness',{}); bt=pbr.get('baseColorTexture')
    print('  mat',i,mt.get('name'),'doubleSided=',mt.get('doubleSided'),'baseColorTex=',bt)
