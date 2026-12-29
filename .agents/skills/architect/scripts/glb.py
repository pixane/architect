"""Write named boxes in millimetres, Z up, as binary glTF in metres, Y up."""
import json
import struct
import math


def encode(boxes):
    data = bytearray()
    doc = dict(asset={"version":"2.0"}, scene=0, scenes=[{"nodes":[]}],
               nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[])

    def vectors(values, bounds=False):
        start = len(data)
        for v in values:
            data.extend(struct.pack('<3f', *v))
        i = len(doc['accessors'])
        doc['bufferViews'].append(dict(buffer=0, target=34962, byteOffset=start, byteLength=len(data)-start))
        a = dict(bufferView=i, componentType=5126, count=len(values), type='VEC3')
        if bounds:
            a.update(min=list(map(min, zip(*values))), max=list(map(max, zip(*values))))
        doc['accessors'].append(a)
        return i

    for color in ([.85,.80,.71,1],[.23,.42,.49,1],[.48,.33,.2,1]):
        doc['materials'].append(dict(pbrMetallicRoughness=dict(
            baseColorFactor=color, metallicFactor=0, roughnessFactor=.85)))
    for name, center, size, material, angle in boxes:
        if not all(math.isfinite(v) for v in [*center,*size,angle]) or min(size)<=0:
            raise ValueError('invalid geometry '+name)
        x,y,z=center
        w,d,h=size
        half=[w/2000,h/2000,d/2000]
        verts, normals=[],[]
        for axis in range(3):
            for sign in (-1,1):
                n=[0]*3
                n[axis]=sign
                for a,b in [(-1,-1),(1,-1),(1,1),(-1,-1),(1,1),(-1,1)]:
                    p=n.copy()
                    p[(axis+1)%3]=a
                    p[(axis+2)%3]=sign*b
                    verts.append([u*v for u,v in zip(p,half)])
                    normals.append(n)
        attributes=dict(POSITION=vectors(verts,True), NORMAL=vectors(normals))
        i=len(doc['nodes'])
        doc['meshes'].append(dict(name=name,primitives=[dict(attributes=attributes,material=material)]))
        doc['nodes'].append(dict(name=name,mesh=i,translation=[x/1000,z/1000,-y/1000],
                                 rotation=[0,math.sin(angle/2),0,math.cos(angle/2)]))
        doc['scenes'][0]['nodes'].append(i)
    doc['buffers']=[dict(byteLength=len(data))]
    meta=json.dumps(doc,allow_nan=False).encode()
    meta+=b' '*(-len(meta)%4)
    return (struct.pack('<4sII I4s',b'glTF',2,28+len(meta)+len(data),len(meta),b'JSON')
            +meta+struct.pack('<I4s',len(data),b'BIN\0')+data)
