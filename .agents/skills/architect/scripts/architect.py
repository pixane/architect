"""Architect planning CLI. All plan coordinates in mm."""
import argparse
import json
import math
import csv
import tempfile
from pathlib import Path
from decimal import Decimal
from glb import encode


def require(test, message):
    if not test:
        raise ValueError(message)


def overlap(a,b):
    return all(a[i]<b[i+2] and b[i]<a[i+2] for i in (0,1))


def build(p):
    t,h=p['thickness'],p['height']
    x,y=p['x'],p['y']
    require(t>0 and h>0,'invalid wall dimensions')
    for axis in (x,y):
        require(len(axis)>1 and all(b-a>t for a,b in zip(axis,axis[1:])), 'invalid grid')
    boxes=[]
    rooms={}
    require(len(p['rooms'])==len(y)-1,'wrong row count')
    for j,row in enumerate(p['rooms']):
        require(len(row)==len(x)-1,'wrong column count')
        for i,key in enumerate(row):
            require(key not in rooms,'duplicate room')
            a,b=x[i]+t/2,y[j]+t/2
            w,d=x[i+1]-x[i]-t,y[j+1]-y[j]-t
            rooms[key]=[a,b,w,d]
            boxes.append(('floor-'+key,[a+w/2,b+d/2,-20],[w,d,40],2,0))

    openings={}
    blocked=[]
    for door in p.get('doors',[]):
        k=door['axis']
        require(k in ('x','y'),'bad door axis')
        axis,span=(x,y) if k=='x' else (y,x)
        idx=door['line']
        require(0<=idx<len(axis),'unknown wall')
        a=door['offset']
        w=door['width']
        b=a+w
        require(w>0 and 0<door['height']<h and any(
            l+t/2<=a<b<=r-t/2 for l,r in zip(span,span[1:])), 'invalid door '+door['id'])
        openings.setdefault((k,idx),[]).append((a,b,door['height']))
        c=axis[idx]
        rect=[c-t/2-w,a,c+t/2+w,b]
        blocked.append((door['id'],rect if k=='x' else [a,rect[0],b,rect[2]]))
    for k,axis,span in [('x',x,y),('y',y,x)]:
        for i,c in enumerate(axis):
            def segment(a,b,z,label):
                if b<=a:
                    return
                center=[c,(a+b)/2,(h+z)/2]
                size=[t,b-a,h-z]
                if k=='y':
                    center[:2]=center[1::-1]
                    size[:2]=size[1::-1]
                boxes.append((f'wall-{k}{i}-{label}',center,size,0,0))
            last=span[0]-t/2
            for n,(a,b,z) in enumerate(sorted(openings.get((k,i),[]))):
                require(a>=last,'overlapping doors')
                segment(last,a,0,str(n))
                segment(a,b,z,'header'+str(n))
                last=b
            segment(last,span[-1]+t/2,0,'end')
    seen=set()
    counts={}
    for item in p['items']:
        name,sku=item['id'],item['sku']
        require(name not in seen,'duplicate item '+name)
        seen.add(name)
        counts[sku]=counts.get(sku,0)+1
        w,d,z=p['catalog'][sku]['size']
        angle=item.get('rotation',0)
        require(angle in (0,90,180,270) and min(w,d,z)>0,'bad footprint '+name)
        u,v=(d,w) if angle%180 else (w,d)
        a,b,r,s=rooms[item['room']]
        m,n=item['at']
        require(0<=m<=r-u and 0<=n<=s-v and z<=h,'outside room '+name)
        rect=[a+m,b+n,a+m+u,b+n+v]
        for other,area in blocked:
            require(not overlap(rect,area),name+' conflicts with '+other)
        blocked.append((name,rect))
        boxes.append(('item-'+name,[a+m+u/2,b+n+v/2,z/2],[w,d,z],1,math.radians(angle)))
    return rooms,boxes,counts


def publish(p,out):
    rooms,boxes,counts=build(p)
    blob=encode(boxes)
    rows=[]
    total=Decimal(0)
    missing=[]
    for sku,q in counts.items():
        product=p['catalog'][sku]
        price=product.get('pln')
        if price is None:
            missing.append(sku)
        else:
            amount=Decimal(str(price))
            require(amount.is_finite() and amount>=0,'invalid price')
            total+=q*amount
        rows.append([sku,product['name'],q,price,product['source']])
    out.mkdir(parents=True,exist_ok=True)
    manifest=[dict(id=name,center_mm=c,size_mm=s,rotation_z_deg=math.degrees(r))
              for name,c,s,_,r in boxes]
    (out/'bodies.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    with (out/'shopping.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.writer(f)
        writer.writerow(['sku','name','quantity','unit_pln','source'])
        for row in rows:
            writer.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v for v in row])
    with tempfile.NamedTemporaryFile(dir=out,delete=False) as f:
        f.write(blob)
    Path(f.name).replace(out/'scene.glb')
    return dict(clear_mm={k:v[2:] for k,v in rooms.items()},known_pln=str(total),unpriced=missing)


def scan(p):
    # RoomPlan column-major transforms in ARKit world coordinates.
    boxes=[]
    for wall in p['walls']:
        m=wall['transform']
        if len(m)==4:
            m=sum(m,[])
        require(len(m)==16 and abs(m[1])<.01 and m[5]>.99,'expected vertical wall')
        w,h,d=wall['dimensions']
        boxes.append((str(wall['identifier']),[1000*m[12],-1000*m[14],1000*m[13]],
                      [1000*w,1000*d if d>0 else 100,1000*h],0,math.atan2(-m[2],m[0])))
    require(boxes,'no walls')
    return boxes


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['build','measure','scan'])
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--room')
    parser.add_argument('--axis',choices=['x','y'])
    parser.add_argument('--mm',type=float)
    a=parser.parse_args()
    p=json.loads(a.input.read_text(encoding='utf8'))
    if a.action=='build':
        print(json.dumps(publish(p,a.output),indent=2))
        return
    if a.action=='scan':
        data=encode(scan(p))
    else:
        rooms,_,_=build(p)
        require(a.room in rooms and a.axis and a.mm and math.isfinite(a.mm),'need --room --axis --mm')
        k=int(a.axis=='y')
        coords=p[a.axis]
        j,i=next((j,row.index(a.room)) for j,row in enumerate(p['rooms']) if a.room in row)
        index=(i,j)[k]
        old=rooms[a.room][2+k]
        coords[index+1]+=a.mm-old
        p.setdefault('measurements',[]).append(dict(room=a.room,axis=a.axis,mm=a.mm,previous=old))
        updated,boxes,_=build(p)
        encode(boxes)
        for v in p['measurements']:
            require(abs(updated[v['room']][2+int(v['axis']=='y')]-v['mm'])<.01,'conflicting measurement')
        print({name:r[2:] for name,r in updated.items() if r!=rooms[name]})
        data=json.dumps(p,indent=2,allow_nan=False).encode()
    with a.output.open('xb') as f:
        f.write(data)


if __name__=='__main__':
    try:
        main()
    except (ValueError,TypeError,KeyError,IndexError,OSError,ArithmeticError) as e:
        raise SystemExit('Architect: '+str(e))
