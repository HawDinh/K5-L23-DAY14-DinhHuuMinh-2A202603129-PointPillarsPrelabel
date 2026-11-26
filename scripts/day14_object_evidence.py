"""Inspect selected LiDAR groups with camera crops and metric orthographic views."""
import sys, json, math, os
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import review_day14_candidates as r
FONT=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)

def evidence(frame,ids,tag,roi=None):
    row=next(f for f in r.FRAMES if f['name']==frame)
    pts=np.fromfile(row['lidar'],dtype='<f4').reshape(-1,4)
    groups=np.load(r.OUT/frame/'clusters.npz')
    p=np.concatenate([groups[str(k)] for k in ids])
    if roi is not None:
        lo,hi=np.array(roi[0]),np.array(roi[1]);p=pts[((pts[:,:3]>=lo)&(pts[:,:3]<=hi)).all(1),:3]
    calib=json.loads((r.DATA/f"sequence_{row['seq']:02d}"/'calib.json').read_text())['calib']
    sheet=Image.new('RGB',(1800,1200),(15,18,24));d=ImageDraw.Draw(sheet)
    options=[]
    for cam,path in row['cameras']:
        uv,z=r.project(p,calib[cam]);ok=(z>.3)&np.isfinite(uv).all(1)&(uv[:,0]>0)&(uv[:,0]<1920)&(uv[:,1]>0)&(uv[:,1]<1020)
        if ok.sum()<3:continue
        a,b=np.quantile(uv[ok],[.01,.99],axis=0);span=np.maximum(b-a,[80,80]);mid=(a+b)/2
        lo=np.maximum(mid-span*.7-[35,35],[0,0]).astype(int);hi=np.minimum(mid+span*.7+[35,35],[1920,1020]).astype(int)
        im=Image.open(path).convert('RGB').crop((*lo,*hi));orig=im.size;im.thumbnail((598,345));dr=ImageDraw.Draw(im);s=im.width/orig[0]
        for x,y in uv[ok][::max(1,ok.sum()//300)]:dr.ellipse(((x-lo[0])*s-1,(y-lo[1])*s-1,(x-lo[0])*s+1,(y-lo[1])*s+1),fill=(0,255,255))
        options.append((np.prod(b-a),cam,im))
    for i,(_,cam,im) in enumerate(sorted(options,key=lambda v:-v[0])[:6]):
        x=(i%3)*600;y=(i//3)*390;sheet.paste(im,(x,y+26));d.text((x+5,y+4),f'{frame} {tag} {cam}',font=FONT,fill='white')
    lower=np.min(p,0)-1;upper=np.max(p,0)+1
    local=pts[((pts[:,:3]>=lower)&(pts[:,:3]<=upper)).all(1),:3]
    for j,(a,b,title) in enumerate([(0,1,'Top x/y'),(1,2,'Side y/z'),(0,2,'Front x/z')]):
        x0=j*600;y0=790;lo=lower[[a,b]];hi=upper[[a,b]];s=min(560/(hi[0]-lo[0]),340/(hi[1]-lo[1]))
        def pix(q):return (x0+25+(q[a]-lo[0])*s,y0+360-(q[b]-lo[1])*s)
        for q in local[::max(1,len(local)//6000)]:d.point(pix(q),fill=(80,80,90))
        for q in p[::max(1,len(p)//5000)]:d.point(pix(q),fill=(0,230,230))
        for v in np.arange(math.ceil(lo[0]),hi[0],1):
            xx=x0+25+(v-lo[0])*s;d.line((xx,y0+15,xx,y0+360),fill=(40,40,45));d.text((xx,y0+363),f'{v:g}',font=FONT,fill='gray')
        for v in np.arange(math.ceil(lo[1]),hi[1],1):
            yy=y0+360-(v-lo[1])*s;d.line((x0+25,yy,x0+590,yy),fill=(40,40,45));d.text((x0+2,yy),f'{v:g}',font=FONT,fill='gray')
        d.text((x0+20,y0),title,font=FONT,fill='white')
    path=r.OUT/frame/f'evidence-{tag}.jpg';sheet.save(path,quality=95);print(path)

if __name__=='__main__':
    targets=[('s02f02',[1,2,3],'bus',[[5,-12,-2.3],[12,10,2.8]]),('s02f02',[41],'c41',None),('s02f02',[74],'c74',None),('s03f22',[4],'c4',None),('s03f22',[10],'c10',None),('s03f22',[26,31],'cars-left',None),('s03f22',[27,33,41,64,73,75,84],'parking',None),('s05f44',[1],'van',None),('s05f44',[14],'truck14',None),('s05f44',[16],'truck16',None),('s05f44',[21,24],'riders',None)]
    for args in targets:evidence(*args)
