from pathlib import Path
import sys, json, math, os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'
os.environ['MKL_NUM_THREADS'] = '1'
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import vf_d14, vf_qa
DATA = Path(r"C:\VinUni\lab13\Data-VF")
OUT = ROOT / "out" / "review_A"
OUT.mkdir(parents=True, exist_ok=True)
FONT = ImageFont.truetype("C:/Windows/Fonts/arial.ttf",18)
SMALL = ImageFont.truetype("C:/Windows/Fonts/arial.ttf",14)
FRAMES = vf_d14.frame_rows(DATA, vf_d14.read_frame_list(str(ROOT / "d14_2A202603129" / "frames_A.txt")))

def project(xyz, calib):
    T = np.asarray(calib['cam_to_velo'])
    q = (xyz-T[:3,3]) @ T[:3,:3]
    depth = q[:,2]
    xy = q[:,:2]/np.maximum(depth[:,None], .001)
    x,y = xy.T
    k1,k2,p1,p2,k3 = calib['distortion']
    r2=x*x+y*y
    radial=1+k1*r2+k2*r2*r2+k3*r2*r2*r2
    xd=x*radial+2*p1*x*y+p2*(r2+2*x*x)
    yd=y*radial+p1*(r2+2*y*y)+2*p2*x*y
    K=np.asarray(calib['cam_intrinsic'])
    uv=np.column_stack((K[0,0]*xd+K[0,1]*yd+K[0,2],K[1,1]*yd+K[1,2]))
    uv[(r2>vf_qa._max_radius2(calib['distortion']))|(depth<.3)]=np.nan
    return uv, depth

def load(i):
    f=FRAMES[i]
    pts=np.fromfile(f['lidar'],dtype='<f4').reshape(-1,4)
    calib=json.loads((DATA/f"sequence_{f['seq']:02d}"/'calib.json').read_text())['calib']
    return f,pts,calib

def color(i):
    import colorsys
    return tuple(int(c*230+25) for c in colorsys.hsv_to_rgb((i*.61803398875)%1,.85,.9))

def cluster(pts):
    # Keep raw data untouched. A low obstacle slice separates objects from road.
    mask=(np.linalg.norm(pts[:,:2],axis=1)<52)&(pts[:,2]>-1.30)&(pts[:,2]<1.5)
    xyz=pts[mask,:3]
    cell=.16; origin=-55; size=690
    ij=np.floor((xyz[:,:2]-origin)/cell).astype(int)
    valid=(ij>=0).all(1)&(ij<size).all(1)
    xyz,ij=xyz[valid],ij[valid]
    occ=np.zeros((size,size),bool);occ[ij[:,0],ij[:,1]]=True
    expanded=ndimage.binary_dilation(occ, structure=np.ones((3,3)))
    labels,n=ndimage.label(expanded)
    ids=labels[ij[:,0],ij[:,1]]
    groups=[]
    for k in range(1,n+1):
        p=xyz[ids==k]
        if len(p)<12: continue
        center=np.median(p,axis=0)
        if np.linalg.norm(center[:2])<3: continue
        if np.max(np.ptp(p[:,:2],axis=0))>22:continue
        groups.append(p)
    groups.sort(key=lambda p:np.linalg.norm(np.median(p[:,:2],axis=0)))
    return groups

def metric(p):
    # Axis-aligned values are for candidate review, never accepted as class labels.
    return dict(n=len(p), center=np.median(p,axis=0).round(3).tolist(),
                lo=np.quantile(p,.01,axis=0).round(3).tolist(),
                hi=np.quantile(p,.99,axis=0).round(3).tolist())

def analyze(i):
    f,pts,calib=load(i); groups=cluster(pts)
    folder=OUT/f['name'];folder.mkdir(exist_ok=True)
    np.savez_compressed(folder/'clusters.npz',**{str(k+1):p for k,p in enumerate(groups)})
    stats={str(k+1):metric(p) for k,p in enumerate(groups)}
    (folder/'candidates.json').write_text(json.dumps(stats,indent=2))
    # BEV: forward (-y) up, vehicle-left (+x) left.
    im=Image.new('RGB',(1500,1500),(12,15,20));d=ImageDraw.Draw(im)
    scale=14;cx=750;cy=750
    def pixel(x,y):return cx-x*scale,cy+y*scale
    for rr in [10,20,30,40,50]:
        d.ellipse((cx-rr*scale,cy-rr*scale,cx+rr*scale,cy+rr*scale),outline=(45,50,60))
        d.text((cx+4,cy-rr*scale),f'{rr}m',font=SMALL,fill='gray')
    raw=pts[(np.abs(pts[:,0])<53)&(np.abs(pts[:,1])<53)&(pts[:,2]>-2.2)&(pts[:,2]<2)]
    for x,y,z,_ in raw[::2]:d.point(pixel(x,y), fill=(65,70,80))
    for k,p in enumerate(groups,1):
        c=color(k)
        for x,y,z in p:d.point(pixel(x,y),fill=c)
        x,y=np.median(p[:,:2],axis=0);u,v=pixel(x,y)
        d.rectangle((u-12,v-11,u+16,v+13),fill='black')
        d.text((u-10,v-11),str(k),font=FONT,fill=c)
    d.text((15,15),f"{f['name']} | candidate clusters, NOT labels | -y forward/up; +x left",font=FONT,fill='white')
    d.rectangle((cx-14,cy-28,cx+14,cy+28),outline='white',width=2)
    im.save(folder/'bev.png')
    montage=Image.new('RGB',(1600,1900),(25,25,30));md=ImageDraw.Draw(montage)
    for ci,(cam,path) in enumerate(f['cameras']):
        photo=Image.open(path).convert('RGB'); photo.thumbnail((800,425))
        dr=ImageDraw.Draw(photo); ratio=photo.width/1920
        for k,p in enumerate(groups,1):
            uv,z=project(p,calib[cam]); ok=(z>1)&(uv[:,0]>0)&(uv[:,0]<1920)&(uv[:,1]>0)&(uv[:,1]<1020)
            if ok.sum()<5:continue
            v=uv[ok]*ratio; c=color(k)
            for x,y in v[::max(1,len(v)//100)]:dr.ellipse((x-1,y-1,x+1,y+1),fill=c)
            x,y=np.median(v,axis=0)
            dr.rectangle((x-10,y-18,x+20,y+3),fill='black')
            dr.text((x-8,y-18),str(k),font=FONT,fill=c)
        x=(ci%2)*800;y=(ci//2)*475
        montage.paste(photo,(x,y+30));md.text((x+10,y+5),f"{f['name']} {cam}: numbered point clusters",font=FONT,fill='white')
    montage.save(folder/'cameras.png')
    crops=Image.new('RGB',(1800,220*math.ceil(len(groups)/6)),(20,23,28));cd=ImageDraw.Draw(crops)
    photos={cam:Image.open(path).convert('RGB') for cam,path in f['cameras']}
    for k,p in enumerate(groups,1):
        best=None
        for cam,photo in photos.items():
            uv,z=project(p,calib[cam]);ok=(z>1)&np.isfinite(uv).all(1)&(uv[:,0]>0)&(uv[:,0]<1920)&(uv[:,1]>0)&(uv[:,1]<1020)
            if ok.sum()<5:continue
            a,b=np.quantile(uv[ok],[.02,.98],axis=0)
            score=np.prod(np.maximum(b-a,1))*(.25 if a[0]<30 or b[0]>1890 else 1)
            if best is None or score>best[0]:best=(score,cam,a,b)
        if best is None:continue
        _,cam,a,b=best;sz=np.maximum(b-a,[45,35]);mid=(a+b)/2
        lo=mid-sz*.8-[30,25];hi=mid+sz*.8+[30,45]
        lo=np.maximum(lo,0);hi=np.minimum(hi,[1920,1020])
        crop=photos[cam].crop(tuple(map(int,(*lo,*hi))));raw_size=crop.size;crop.thumbnail((298,168))
        uv,z=project(p,calib[cam]);dr=ImageDraw.Draw(crop);ratio=crop.width/raw_size[0]
        for x,y in uv[::max(1,len(uv)//200)]:
            if np.isfinite(x+y):
                x=(x-int(lo[0]))*ratio;y=(y-int(lo[1]))*ratio
                dr.ellipse((x-1,y-1,x+1,y+1),fill=(0,255,255))
        x=((k-1)%6)*300;y=((k-1)//6)*220
        crops.paste(crop,(x,y+25));m=stats[str(k)];dims=np.array(m['hi'])-m['lo']
        cd.text((x+3,y+2),f"#{k} {cam} {np.linalg.norm(p[:,:2].mean(0)):.0f}m",font=FONT,fill=color(k))
        cd.text((x+3,y+195),f"n={len(p)} xyz={dims[0]:.1f}/{dims[1]:.1f}/{dims[2]:.1f}",font=SMALL,fill='white')
    crops.save(folder/'candidate_crops.jpg',quality=90)
    for page in range(math.ceil(len(groups)/30)):
        crops.crop((0,page*1100,1800,min((page+1)*1100,crops.height))).save(folder/f'crops-{page}.jpg',quality=92)
    print(f['name'],len(groups),'candidates')

if __name__ == "__main__":
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('--part',choices=['A','B'],default='A')
    ap.add_argument('--frame')
    args=ap.parse_args()
    OUT=ROOT/'out'/f'review_{args.part}'
    OUT.mkdir(parents=True,exist_ok=True)
    FRAMES=vf_d14.frame_rows(DATA,vf_d14.read_frame_list(str(ROOT/'d14_2A202603129'/f'frames_{args.part}.txt')))
    # Candidates support visual review; they are not reference annotations.
    for i in range(len(FRAMES)):
        if args.frame is None or FRAMES[i]['name']==args.frame:
            analyze(i)
