"""Use the sweep's identical model outputs in the unmodified lab comparison."""
import os,sys,json,hashlib
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import pp_compare,pp_sweep,vf_d14
from vf_pp.core import Config,postprocess,correction_cost

def main():
    data=Path(r'C:\VinUni\lab13\Data-VF');sub=ROOT/'d14_2A202603129'
    names=vf_d14.read_frame_list(str(sub/'frames_A.txt'))
    caches=[json.loads((ROOT/'out/sweep_raw_A'/f'{n}.json').read_text()) for n in names]
    by_hash={c['points_sha256']:c for c in caches}
    class CachedDetector:
        def __init__(self,cfg):self.set_config(cfg)
        def set_config(self,cfg):self.cfg=cfg
        def detect(self,points):
            cache=by_hash[hashlib.sha256(points.tobytes()).hexdigest()]
            for key in pp_sweep.MODEL_KNOBS:assert cache['config'][key]==getattr(self.cfg,key),key
            assert self.cfg.score_thr>=cache['config']['score_thr']
            return postprocess(cache['raw_boxes'],points,self.cfg)
    detector=CachedDetector(Config())
    original=json.loads((sub/'pred_A.json').read_text())['frames']
    for row in vf_d14.frame_rows(data,names):
        reproduced=[vf_d14.as_vf_box(b) for b in detector.detect(vf_d14.load_points(row))]
        assert reproduced==original[row['name']],f"Cache does not reproduce original predictions: {row['name']}"
    print('Verified: cached inference reproduces pred_A.json exactly on all 3 frames.')
    pp_compare.Detector=CachedDetector
    rc=pp_compare.main(['--data',str(data),'--frames',str(sub/'frames_A.txt'),'--gt',str(sub/'ref_A.json'),'--tuned',str(sub/'best_config.json'),'--out',str(sub/'compare')])
    detector.set_config(pp_compare.load_config(str(sub/'best_config.json'),[]))
    tuned={r['name']:[vf_d14.as_vf_box(b) for b in detector.detect(vf_d14.load_points(r))] for r in vf_d14.frame_rows(data,names)}
    vf_d14.save_boxes(sub/'pred_A_tuned.json',tuned,{'config':detector.cfg.to_dict(),'source':'raw predictions cached by the official sweep'})
    gt=json.loads((sub/'ref_A.json').read_text())['frames']
    metrics={n:{'base':correction_cost(gt[n],original[n]),'tuned':correction_cost(gt[n],tuned[n])} for n in names}
    (ROOT/'out/compare_A_metrics.json').write_text(json.dumps(metrics,indent=2),encoding='utf-8')
    return rc

if __name__=='__main__':raise SystemExit(main())
