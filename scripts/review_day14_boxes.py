"""Render model/proposed boxes at readable camera scale; no CVAT mutations."""
from pathlib import Path
import os, sys, json, math, argparse
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import vf_d14, vf_qa
DATA=Path(r'C:\VinUni\lab13\Data-VF')
FONT=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)

def render(box_file, out):
    doc=json.loads(Path(box_file).read_text(encoding='utf-8'))
    for row in vf_d14.frame_rows(DATA,list(doc['frames'])):
        boxes=doc['frames'][row['name']]
        calib=vf_qa.load_calib(DATA/f"sequence_{row['seq']:02d}")
        photos={cam:Image.open(p).convert('RGB') for cam,p in row['cameras']}
        folder=Path(out)/row['name']; folder.mkdir(parents=True,exist_ok=True)
        page=None
        for i,b in enumerate(boxes):
            if i%12==0:page=Image.new('RGB',(1600,900),(20,23,28))
            tile=Image.new('RGB',(400,300),(20,23,28));d=ImageDraw.Draw(tile)
            options=[]
            for cam,photo in photos.items():
                uv=vf_qa.project((b['x'],b['y'],b['z']),calib[cam])
                lines=vf_qa.project_box(b,calib[cam])
                if not uv or not lines or not (0<uv[0]<1920 and 0<uv[1]<1020):continue
                coords=np.array([p for line in lines for p in line])
                lo=np.maximum(coords.min(0),[0,0]);hi=np.minimum(coords.max(0),[1920,1020])
                span=hi-lo
                if min(span)<=0:continue
                options.append((float(np.prod(span)),cam,lo,hi,lines))
            if options:
                _,cam,lo,hi,lines=max(options,key=lambda v:v[0])
                center=(lo+hi)/2; span=np.maximum(hi-lo,[70,70])*1.45
                lo=np.maximum(center-span/2-[20,10],[0,0]).astype(int)
                hi=np.minimum(center+span/2+[20,10],[1920,1020]).astype(int)
                crop=photos[cam].crop((*lo,*hi));original=crop.size
                crop.thumbnail((398,218));cd=ImageDraw.Draw(crop)
                ratio=crop.width/original[0]
                for line in lines:cd.line([((x-lo[0])*ratio,(y-lo[1])*ratio) for x,y in line],fill=(255,70,70),width=1)
                tile.paste(crop,(0,25))
                d.text((3,3),f"#{i+1} {cam} {b['label']} {math.hypot(b['x'],b['y']):.1f}m",font=FONT,fill='white')
            d.text((3,245),f"xy={b['x']:.1f},{b['y']:.1f} yaw={math.degrees(b['yaw']):.0f}",font=FONT,fill='white')
            d.text((3,266),f"lwh={b['length']:.2f}/{b['width']:.2f}/{b['height']:.2f} n={b.get('npts','?')}",font=FONT,fill='white')
            page.paste(tile,((i%4)*400,((i%12)//4)*300))
            if i%12==11 or i==len(boxes)-1:page.save(folder/f'boxes-{i//12}.jpg',quality=95)
        for p in photos.values():p.close()
        print(row['name'],len(boxes))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--boxes',default=str(ROOT/'d14_2A202603129/pred_A.json'));ap.add_argument('--out',default=str(ROOT/'out/review_A/model'))
    a=ap.parse_args();render(a.boxes,a.out)
