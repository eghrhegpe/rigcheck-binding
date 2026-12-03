import json, struct, os
p=r"D:\GameDev\assets-3d-model\永不枯萎的世界与终焉之花-莲\三角面原始模型\莲-水手服三角面_贴图.glb"
data=open(p,'rb').read(); off=12; chunks={}
while off<len(data):
    clen,ctype=struct.unpack('<II',data[off:off+8]); chunks[ctype]=data[off+8:off+8+clen]
    off+=8+clen+((4-(clen%4))%4 if clen%4 else 0)
j=json.loads(chunks[0x4E4F534A].decode('utf-8'))
print("IMAGES[0]",json.dumps(j['images'][0]))
print("IMAGES[1]",json.dumps(j['images'][1]))
print("TEXTURES[0]",json.dumps(j['textures'][0]))
print("MATERIALS[0]",json.dumps(j['materials'][0]))
print("BUFFERVIEWS[0]",json.dumps(j['bufferViews'][0]))
