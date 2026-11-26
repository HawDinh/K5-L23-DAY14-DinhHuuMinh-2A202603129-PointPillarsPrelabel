"""Build visually reviewed B proposals from saved selections; no CVAT writes."""
import os,sys,json,math,copy,zipfile,csv,hashlib,gc
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import vf_d14,vf_qa
from scripts.build_day14_proposals import fit,ground,explicit,count_points
SUB=ROOT/'d14_2A202603129';OUT=ROOT/'out/review_B';DATA=Path(r'C:\VinUni\lab13\Data-VF')

def main():
    pred=json.loads((SUB/'pred_B.json').read_text())
    selections=json.loads((OUT/'selections.json').read_text())
    names=vf_d14.read_frame_list(str(SUB/'frames_B.txt'))
    assert set(pred['frames'])==set(names)==set(selections)
    result={};checks_all=[];audit={}
    for row in vf_d14.frame_rows(DATA,names):
        name=row['name'];selection=selections[name];raw=vf_d14.load_points(row)
        groups=np.load(OUT/name/'clusters.npz');boxes=[];excluded=[]
        def append(box,note,priority='high'):
            b=copy.deepcopy(box)
            if math.hypot(b['x'],b['y'])>50.001:
                excluded.append({'reason':'proposed centre outside 50 m','box':b,'note':note});return
            b.update(review_note=note,review_priority=priority,review_status='AI proposal; human review pending')
            b['occluded']=b.get('occluded',priority=='high')
            b['npts']=count_points(raw,b);boxes.append(b)
        for index in selection['keep']:
            b=copy.deepcopy(pred['frames'][name][index-1]);b['original_index']=index
            changes=selection['updates'].get(str(index),{}).copy();note=changes.pop('note','Camera/LiDAR review supports this model box; verify exact extent and direction.')
            if 'heading' in changes:changes['yaw']=math.radians(changes.pop('heading'))%math.tau
            b.update(changes)
            floor=ground(raw,b)
            if floor is not None and abs(b['z']-b['height']/2-floor)>.12:
                b['z']=floor+b['height']/2;note+=' Bottom adjusted to local road estimate.'
            append(b,f'Original #{index}. {note}','high' if changes or b.get('npts',0)<50 else 'normal')
        for spec in selection['add']:
            note=spec.get('note','Camera-confirmed object missed or misclassified by model; check full extent and heading.')
            if 'explicit' in spec:
                b=explicit(**spec['explicit']);append(b,note);continue
            p=np.concatenate([groups[str(k)] for k in spec['clusters']])
            filt=spec.get('filter')
            if filt:
                if 'max' in filt:p=p[p[:,filt['axis']]<=filt['max']]
                if 'min' in filt:p=p[p[:,filt['axis']]>=filt['min']]
            split=spec.get('split')
            parts=[p] if not split else [p[p[:,split['axis']]<split['threshold']],p[p[:,split['axis']]>=split['threshold']]]
            for part_idx,points in enumerate(parts):
                if len(points)<4:
                    excluded.append({'reason':'too few selected points','clusters':spec['clusters'],'note':note});continue
                size={k:spec[k] for k in ('length','width','height') if k in spec}
                b=fit(raw,points,spec['label'],spec['heading'],**size)
                if 'floor' in spec:b['z']=spec['floor']+b['height']/2
                if 'center' in spec:b['x'],b['y']=spec['center']
                b['clusters']=spec['clusters']
                append(b,f"Clusters {spec['clusters']}"+(f' part {part_idx+1}' if split else '')+f'. {note}')
        for i,b in enumerate(boxes,1):
            b['idx']=i;b['proposal_id']=f'{name}-{i:02d}'
            assert b['label'] in ('Car','Bus','Truck','Cyclist','Pedestrian')
            assert min(b[k] for k in ('length','width','height'))>0
            assert all(math.isfinite(b[k]) for k in ('x','y','z','length','width','height','yaw'))
        checks=vf_qa.check_frame(boxes,[tuple(p) for p in raw[:,:3]])
        for b,c in zip(boxes,checks):
            b['qa_flags']=c['flags'];checks_all.append(dict(frame=name,**c,review_priority=b['review_priority'],note=b['review_note']))
        result[name]=boxes
        audit[name]={'original_boxes':len(pred['frames'][name]),'proposed_boxes':len(boxes),'retained_original_indices':selection['keep'],'removed_original_indices':[i+1 for i in range(len(pred['frames'][name])) if i+1 not in selection['keep']],'unresolved':selection['unresolved'],'excluded_candidates':excluded}
        image,_=vf_qa.render_frame(row,boxes,vf_qa.load_calib(DATA/f"sequence_{row['seq']:02d}"));image.save(OUT/name/'proposed-overview.jpg',quality=95);image.close()
        print(name,len(boxes),'proposals; QA flags',sum(bool(c['flags']) for c in checks),flush=True)
        groups.close();del raw;gc.collect()
    meta={'status':'AI-assisted proposed B labels; human review pending; not ref_B','task_id':27,'job_id':26,'source_sha256':hashlib.sha256((SUB/'pred_B.json').read_bytes()).hexdigest(),'method':'Camera/LiDAR visual review and metric fitting adapted from Day13; no coach labels, no retuning on B','frame_order':names}
    (SUB/'proposed_B.json').write_text(json.dumps({'meta':meta,'frames':result},ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'proposal_changes.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
    with (OUT/'proposal_checks.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(checks_all[0]));w.writeheader();w.writerows(checks_all)
    with zipfile.ZipFile(ROOT/'out/B-before-proposals.zip') as z:dataset=json.loads(z.read('annotations/default.json'))
    label_names=[l['name'] for l in dataset['categories']['label']['labels']]
    for item in dataset['items']:
        item['annotations']=[{'id':i,'type':'cuboid_3d','attributes':{'occluded':b['occluded'],'pp_id':str(b.get('pp_id','')),'score':str(b.get('score',0)),'warn':b['qa_flags'],'note':f"AI PROPOSAL {b['proposal_id']}; HUMAN REVIEW PENDING. {b['review_note']}"},'group':0,'label_id':label_names.index(b['label']),'position':[round(b[k],4) for k in ('x','y','z')],'rotation':[0,0,round(b['yaw'],6)],'scale':[round(b[k],4) for k in ('length','width','height')]} for i,b in enumerate(result[item['id']])]
    with zipfile.ZipFile(OUT/'D14-2A202603129-B-proposed.zip','w',zipfile.ZIP_DEFLATED) as z:z.writestr('annotations/default.json',json.dumps(dataset,ensure_ascii=False))
    print('Total',sum(map(len,result.values())),'proposals')

if __name__=='__main__':main()
