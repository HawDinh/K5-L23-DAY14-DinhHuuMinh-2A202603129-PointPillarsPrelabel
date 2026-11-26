"""Run the lab sweep unchanged, additionally saving raw predictions for comparison."""
import os,sys,json,hashlib
from pathlib import Path
os.environ['OMP_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['ONEDNN_PRIMITIVE_CACHE_CAPACITY']='0'
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import pp_sweep,vf_d14
from vf_pp.core import Detector

def main():
    data=Path(r'C:\VinUni\lab13\Data-VF')
    names=vf_d14.read_frame_list(str(ROOT/'d14_2A202603129/frames_A.txt'))
    rows=vf_d14.frame_rows(data,names)
    lookup={hashlib.sha256(vf_d14.load_points(r).tobytes()).hexdigest():r['name'] for r in rows}
    out=ROOT/'out/sweep_raw_A';out.mkdir(parents=True,exist_ok=True)
    class CachedDetector(Detector):
        def raw_detect(self,points):
            digest=hashlib.sha256(points.tobytes()).hexdigest();name=lookup[digest]
            boxes=super().raw_detect(points)
            doc={'frame':name,'points_sha256':digest,'config':self.cfg.to_dict(),'raw_boxes':boxes}
            (out/f'{name}.json').write_text(json.dumps(doc),encoding='utf-8')
            print(f'Cached raw predictions: {name} ({len(boxes)} boxes)',flush=True)
            return boxes
    pp_sweep.Detector=CachedDetector
    return pp_sweep.main(['--data',str(data),'--frames',str(ROOT/'d14_2A202603129/frames_A.txt'),'--gt',str(ROOT/'d14_2A202603129/ref_A.json'),'--grid','score_thr=0.1,0.2,0.3,0.4,0.5','--grid','min_points=0,5,10','--out',str(ROOT/'d14_2A202603129/sweep.csv')])

if __name__=='__main__':raise SystemExit(main())
