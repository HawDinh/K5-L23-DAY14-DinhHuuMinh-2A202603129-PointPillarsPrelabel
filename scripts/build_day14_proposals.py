"""Build visually selected draft A labels. Never writes ref_A or changes CVAT."""
import os,sys,json,math,copy,zipfile,csv,hashlib
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import vf_d14,vf_qa
DATA=Path(r'C:\VinUni\lab13\Data-VF');OUT=ROOT/'out/review_A'
DEST=ROOT/'d14_2A202603129/proposed_A.json'

def count_points(raw,b):
    c,s=math.cos(b['yaw']),math.sin(b['yaw']);d=raw[:,:2]-[b['x'],b['y']]
    u=d[:,0]*c+d[:,1]*s;v=-d[:,0]*s+d[:,1]*c
    return int(((abs(u)<=b['length']/2)&(abs(v)<=b['width']/2)&(abs(raw[:,2]-b['z'])<=b['height']/2)).sum())

def ground(raw,b):
    c,s=math.cos(b['yaw']),math.sin(b['yaw']);d=raw[:,:2]-[b['x'],b['y']]
    u=abs(d[:,0]*c+d[:,1]*s);v=abs(-d[:,0]*s+d[:,1]*c)
    mask=(u<b['length']/2+1.0)&(v<b['width']/2+1.0)&~((u<b['length']/2)&(v<b['width']/2))
    z=raw[mask,2];z=z[(z>-2.8)&(z<.5)]
    if len(z)<20:return None
    q=float(np.quantile(z,.12))
    return q if ((z>=q-.1)&(z<=q+.15)).sum()>=15 else None

def explicit(label,x,y,length,width,height,heading,floor=-1.7,**extra):
    return dict(label=label,x=x,y=y,z=floor+height/2,length=length,width=width,height=height,yaw=math.radians(heading)%math.tau,**extra)

def fit(raw,p,label,heading,length=None,width=None,height=None,**extra):
    yaw=math.radians(heading)
    # Fit a visible L-shaped vehicle footprint only within its reviewed heading range.
    if label=='Car' and len(p)>150:
        candidates=[]
        for a in np.linspace(yaw-.15,yaw+.15,61):
            R=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])
            q=p[:,:2]@R;lo,hi=np.quantile(q,[.005,.995],axis=0)
            candidates.append((np.prod(hi-lo),a))
        yaw=min(candidates)[1]
    R=np.array([[math.cos(yaw),-math.sin(yaw)],[math.sin(yaw),math.cos(yaw)]])
    q=p[:,:2]@R;lo,hi=np.quantile(q,[.005,.995],axis=0);observed=hi-lo
    minimum={'Car':[3.9,1.7],'Truck':[6.0,2.4],'Cyclist':[1.75,.65],'Pedestrian':[.55,.5]}[label]
    maximum={'Car':[5.8,2.1],'Truck':[12.,2.7],'Cyclist':[2.25,1.0],'Pedestrian':[.85,.85]}[label]
    size=np.clip(observed+.12,minimum,maximum)
    if length is not None:size[0]=length
    if width is not None:size[1]=width
    center=(lo+hi)/2
    for j in range(2):
        if observed[j]<size[j]*.8:
            center[j]=lo[j]+size[j]/2-.03 if center[j]>0 else hi[j]-size[j]/2+.03
    xy=center@R.T
    if label=='Pedestrian':
        # Keep arms, strides and nearby low ground from displacing the torso centre.
        torso=p[p[:,2]>np.quantile(p[:,2],.45)]
        xy=np.median(torso[:,:2],axis=0)
    b=dict(label=label,x=float(xy[0]),y=float(xy[1]),length=float(size[0]),width=float(size[1]),yaw=yaw%math.tau)
    floor=ground(raw,b)
    if floor is None:floor=-1.7
    default={'Car':1.6,'Truck':3.2,'Cyclist':1.7,'Pedestrian':1.75}[label]
    h=height if height is not None else float(np.clip(np.quantile(p[:,2],.995)-floor+.08,default-.15,default+.4))
    b.update(z=floor+h/2,height=h,**extra)
    return b

def build():
    original=json.loads((ROOT/'d14_2A202603129/pred_A.json').read_text())
    result={};audit={};qa=[]
    for row in vf_d14.frame_rows(DATA,list(original['frames'])):
        name=row['name'];raw=vf_d14.load_points(row);groups=np.load(OUT/name/'clusters.npz');boxes=[];events=[]
        def add(b,reason,priority='normal',occluded=False):
            b=copy.deepcopy(b);b['occluded']=occluded;b['review_note']=reason;b['review_priority']=priority
            b['review_status']='AI proposal; human review pending';b['npts']=count_points(raw,b)
            boxes.append(b)
        def keep(i,reason='',priority='normal',**updates):
            b=copy.deepcopy(original['frames'][name][i-1]);b['original_index']=i;b.update(updates)
            g=ground(raw,b)
            if g is not None and abs((b['z']-b['height']/2)-g)>.12:
                b['z']=g+b['height']/2;reason+='; bottom aligned to local road estimate'
            add(b,f'Original #{i}: visually supported'+('; '+reason if reason else ''),priority,updates.get('occluded',False))
        def cluster(ids,label,heading,reason,priority='normal',**kwargs):
            ids=[ids] if isinstance(ids,int) else ids
            p=np.concatenate([groups[str(i)] for i in ids])
            b=fit(raw,p,label,heading,**kwargs);b['clusters']=ids
            add(b,reason,priority,kwargs.get('occluded',False))

        if name=='s02f02':
            for i in [1,2,3,4,5,6,11,12]:
                changes={};note=''
                if i==2:changes=dict(length=4.75,y=-16.75);note='rear face observed; missing vehicle length inferred'
                if i==3:changes=dict(length=4.5,y=-29.75,width=1.85);note='SUV length inferred beyond visible rear'
                if i==11:changes=dict(yaw=math.pi/2);note='cyclist front visible; check heading and far-side extent'
                keep(i,note,'high' if i in [5,6,11,12] else 'normal',**changes)
            add(explicit('Bus',3.28,-.25,11.4,2.65,3.15,270,-1.66),
                'Added adjacent red bus. Near side and ends supported by low LiDAR returns and cameras; roof/far side partly inferred.', 'high')
            add(explicit('Car',-1.1,-49.6,4.55,1.85,1.55,270,-1.72),
                'Cluster 74: distant partially occluded car beyond foreground Mercedes. Centre near 50 m; verify range, extent and separation.', 'high',True)
            events.append('Removed original #7,8,9,10,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27: foliage/road furniture, bus-surface/reflection fragments or ego vehicle.')
            events.append('Unresolved: very sparse second rider near the distant white-shirt cyclist; verify camera and cloud before adding.')
        elif name=='s03f22':
            for i in [1,2,3,4,5,6,7,9,10,15,17,19,20,26,27,28]:
                updates={};note=''
                if i==1:updates=dict(height=1.9);note='passenger van, increased height to include roof'
                if i==3:updates=dict(height=1.5);note='sedan, height corrected'
                if i==4:updates=dict(length=4.65,y=-21.8);note='rear visible; full Mercedes length inferred'
                if i==7:updates=dict(length=4.5,y=-40.9);note='distant SUV full length inferred'
                if i==19:note='rider beside/behind SUV visible; check rider/bicycle extent and heading';updates=dict(occluded=True)
                keep(i,note,'high' if i in [9,15,17,19,20,26,27,28] else 'normal',**updates)
            cluster(31,'Car',20,'Added silver SUV at crosswalk; fit visible side, check far side and direction.',length=4.6,width=1.9,height=1.75)
            cluster(47,'Car',20,'Added further partially occluded silver SUV. Roof and camera support; most footprint inferred.', 'high',length=4.6,width=1.9,height=1.75,occluded=True)
            boxes[-2]['width']=2.05
            # The rear SUV is on raised pavement: observed roof returns are above z=1 m.
            boxes[-1]['height']=2.0;boxes[-1]['z']=.15
            boxes[-1]['review_note']+=' Raised pavement floor estimated at -0.85 m from nearby returns; verify in Side/Front.'
            cluster(93,'Car',90,'Added distant white SUV beyond nearer traffic. Front/back and far-side extent need checking.', 'high',length=4.9,width=1.95,height=1.85)
            for k in [10,35,40,101]:
                cluster(k,'Pedestrian',0,f'Added pedestrian from cluster {k}, camera-confirmed. Check face direction and feet.', 'high' if k==101 else 'normal',length=.7,width=.65,height=1.8)
            p=groups['102']
            for subset,tag in [(p[p[:,0]<-11.3],'left'),(p[p[:,0]>=-11.3],'right')]:
                b=fit(raw,subset,'Pedestrian',0,length=.6,width=.55,height=1.7)
                b['length']=.5;b['width']=.5;b['z']=-1.15+.85
                add(b,f'Cluster 102 {tag}: separate person in far sidewalk group. UNCERTAIN_CLASS/LOW_VISIBILITY: confirm standing person versus person on scooter; adjust or remove.', 'high',True)
            # Far pedestrians stand on the sidewalk, above the lower road returns.
            boxes[-3]['z']=-1.15+boxes[-3]['height']/2
            events.append('Removed original #8,11,12,13,14,18,21,22,23,24,25,29: foliage, poles, railing/ego returns, or parked two-wheelers without confirmed riders.')
            events.append('Unresolved: scooter group around x=-17,y=-6.5; confirm whether anyone is seated/riding before adding a Cyclist.')
        elif name=='s05f44':
            for i in [1,2,3,4,5,6,7,8,9,10,13,15,18]:
                if i==13:
                    keep(i,'red truck visible behind nearer van; length/depth inferred, verify centre remains within 50 m', 'high',label='Truck',x=3.6,y=47.8,length=6.5,width=2.5,height=3.1,z=-.15,yaw=math.radians(270),occluded=True)
                else:
                    keep(i,'check far range/occlusion' if i in [3,6,8,9,10,15,18] else '', 'high' if i in [6,15,18] else 'normal')
            cluster(1,'Car',270,'Added passenger-window van ahead. Check passenger/cargo usage (Car versus Truck) and full length.', 'high',length=4.9,width=2.05,height=2.25)
            cluster(7,'Car',270,'Repositioned original #11 to the nearer van supported by cluster 7. UNCERTAIN_CLASS: verify passenger/cargo van and separation from traffic behind.', 'high',length=5.0,width=2.0,height=2.15)
            add(explicit('Truck',-31.7,-.75,8.0,2.6,3.5,14,-1.68),
                'Replaced original #14 Car with large green Truck. Front and visible side support footprint; verify rear extent.', 'high')
            add(explicit('Truck',-32.7,-7.05,9.0,2.6,3.5,0,-1.68),
                'Added second green Truck (cluster 16), replacing fragment #23. Cab observed; rear length inferred and needs review.', 'high')
            cluster(20,'Truck',90,'Added long green Truck ahead-left, camera and extended side returns support class and length.', 'high',length=10.8,width=2.6,height=3.25)
            for k in [21,24]:
                cluster(k,'Cyclist',0,f'Added occupied two-wheeler from cluster {k}. Check separate riders, heading and inclusion of rider plus vehicle.', 'high',length=1.9,width=.8,height=1.75)
            for k in [49,54]:
                cluster(k,'Pedestrian',0,f'Added pedestrian from cluster {k}. Sparse returns with camera support; verify local sidewalk and direction.', 'high',length=.65,width=.6,height=1.75)
            events.append('Removed/replaced original #11,12,14,16,17,19,20,21,22,23,24,25: misplaced vehicle fragments, pedestrians/road furniture predicted as Car, or ego vehicle.')
            events.append('Unresolved: additional people near poles on the far sidewalk and very distant vehicle at cluster 94, around the 50 m scope boundary.')
        else:raise AssertionError(name)
        for idx,b in enumerate(boxes,1):
            b['npts']=count_points(raw,b)
            b['idx']=idx;b['proposal_id']=f'{name}-{idx:02d}'
            assert b['label'] in ('Car','Bus','Truck','Cyclist','Pedestrian')
            assert math.hypot(b['x'],b['y'])<=50.001,(name,idx)
            assert all(math.isfinite(b[k]) for k in ['x','y','z','yaw','length','width','height'])
            assert min(b[k] for k in ['length','width','height'])>0
        checks=vf_qa.check_frame(boxes,[tuple(p) for p in raw[:,:3]])
        for b,c in zip(boxes,checks):
            b['qa_flags']=c['flags'];qa.append(dict(frame=name,**c,review_priority=b['review_priority'],note=b['review_note']))
        result[name]=boxes;audit[name]=dict(original_boxes=len(original['frames'][name]),proposed_boxes=len(boxes),events=events)
        calib=vf_qa.load_calib(DATA/f"sequence_{row['seq']:02d}")
        im,_=vf_qa.render_frame(row,boxes,calib);im.save(OUT/name/'proposed-overview.jpg',quality=95)
        print(name,len(boxes),'proposals; QA flags',sum(bool(c['flags']) for c in checks))
    meta=dict(status='AI-assisted proposed labels; human review pending; not ref_A',source_sha256=hashlib.sha256((ROOT/'d14_2A202603129/pred_A.json').read_bytes()).hexdigest(),method='Visual camera/LiDAR review adapted from Day13, no coach labels',frame_order=list(result))
    DEST.write_text(json.dumps(dict(meta=meta,frames=result),ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'proposal_changes.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
    with (OUT/'proposal_checks.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=list(qa[0]));writer.writeheader();writer.writerows(qa)
    with zipfile.ZipFile(OUT/'cvat-before-proposals.zip') as z:dataset=json.loads(z.read('annotations/default.json'))
    labels=[l['name'] for l in dataset['categories']['label']['labels']]
    for item in dataset['items']:
        item['annotations']=[dict(id=i,type='cuboid_3d',attributes=dict(occluded=b['occluded'],pp_id=str(b.get('pp_id','')),score=str(b.get('score',0)),warn=b['qa_flags'],note=f"AI PROPOSAL {b['proposal_id']}; HUMAN REVIEW PENDING. {b['review_note']}"),group=0,label_id=labels.index(b['label']),position=[round(b[k],4) for k in ['x','y','z']],rotation=[0,0,round(b['yaw'],6)],scale=[round(b[k],4) for k in ['length','width','height']]) for i,b in enumerate(result[item['id']])]
    with zipfile.ZipFile(OUT/'D14-2A202603129-A-proposed.zip','w',zipfile.ZIP_DEFLATED) as z:z.writestr('annotations/default.json',json.dumps(dataset,ensure_ascii=False))
    print('Wrote',DEST,'total',sum(map(len,result.values())))

if __name__=='__main__':build()
