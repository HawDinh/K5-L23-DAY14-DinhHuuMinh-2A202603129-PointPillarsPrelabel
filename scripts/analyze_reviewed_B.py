"""Export reviewed CVAT Datumaro snapshot to lab reference format and audit changes."""
import os,sys,json,math,zipfile,hashlib,csv
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import vf_common as vf,vf_d14,vf_qa
OUT=ROOT/'out/review_B';SUB=ROOT/'d14_2A202603129'
SOURCE=OUT/'cvat-user-reviewed-20261126.zip'

def main():
    with zipfile.ZipFile(SOURCE) as z:doc=json.loads(z.read('annotations/default.json'))
    labels=[v['name'] for v in doc['categories']['label']['labels']]
    names=vf_d14.read_frame_list(str(SUB/'frames_B.txt'))
    assert [v['id'] for v in doc['items']]==names
    frames={};notes={}
    for item in doc['items']:
        bs=[];ns=[]
        for a in item['annotations']:
            assert a['type']=='cuboid_3d'
            b=vf.cuboid_from_cvat(a['position']+a['rotation']+a['scale'],labels[a['label_id']],occluded=a.get('attributes',{}).get('occluded',False))
            assert all(math.isfinite(b[k]) for k in ['x','y','z','length','width','height','yaw'])
            assert min(b[k] for k in ['length','width','height'])>0
            bs.append({k:round(v,4) if isinstance(v,float) else v for k,v in b.items()})
            ns.append(a.get('attributes',{}))
        frames[item['id']]=bs;notes[item['id']]=ns
    ref={'meta':{'task':'D14-2A202603129-B','task_id':27,'job_id':26,'source':'CVAT Datumaro 3D export after user confirmed reviewing and saving set B','human_review_confirmed_in_chat':True,'source_archive_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest()},'frames':frames}
    (SUB/'ref_B.json').write_text(json.dumps(ref,ensure_ascii=False,indent=1),encoding='utf-8')
    proposed=json.loads((SUB/'proposed_B.json').read_text(encoding='utf-8'))['frames']
    audit={};qa=[]
    for row in vf_d14.frame_rows(Path(r'C:\VinUni\lab13\Data-VF'),names):
        name=row['name'];old=proposed[name];new=frames[name]
        pairs=vf.match_boxes(new,old,.3);matched_old={j for i,j,_ in pairs};matched_new={i for i,j,_ in pairs}
        changed=[]
        for i,j,iou in pairs:
            fields=[k for k in ['x','y','z','length','width','height'] if abs(new[i][k]-old[j][k])>.011]
            if vf.yaw_delta(new[i]['yaw'],old[j]['yaw'])>.011:fields.append('yaw')
            if new[i]['label']!=old[j]['label']:fields.append('label')
            if new[i]['occluded']!=old[j].get('occluded',False):fields.append('occluded')
            if fields:changed.append({'cvat_export_index':i+1,'proposal_id':old[j]['proposal_id'],'fields':fields,'before':old[j],'after':new[i],'iou':round(iou,3)})
        audit[name]={'before':len(old),'after':len(new),'changed':changed,'removed_proposals':[old[j]['proposal_id'] for j in range(len(old)) if j not in matched_old],'added_indices':[i+1 for i in range(len(new)) if i not in matched_new]}
        boxes=[dict(b,idx=i+1) for i,b in enumerate(new)]
        raw=vf_d14.load_points(row)
        checks=vf_qa.check_frame(boxes,[tuple(p) for p in raw[:,:3]])
        for c in checks:qa.append({'frame':name,**c})
        calib=vf_qa.load_calib(Path(r'C:\VinUni\lab13\Data-VF')/f"sequence_{row['seq']:02d}")
        im,_=vf_qa.render_frame(row,boxes,calib);im.save(OUT/name/'user-reviewed-overview.jpg',quality=95);im.close()
        print(name,'boxes',len(new),'changed',len(changed),'removed',len(audit[name]['removed_proposals']),'added',len(audit[name]['added_indices']),'QA flags',sum(bool(c['flags']) for c in checks))
    (OUT/'user_review_changes.json').write_text(json.dumps({'matching':'One-to-one BEV IoU >= 0.3; changes > 0.011 m/rad to exclude CVAT rounding','frames':audit,'attributes':notes},ensure_ascii=False,indent=2),encoding='utf-8')
    with (OUT/'user_review_checks.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(qa[0]));w.writeheader();w.writerows(qa)
    from vf_pp.core import correction_cost
    pred=json.loads((SUB/'pred_B.json').read_text())['frames']
    costs={n:correction_cost(frames[n],pred[n]) for n in names}
    totals={k:round(sum(r[k] for r in costs.values()),2) for k in costs[names[0]]}
    (OUT/'evaluation_B.json').write_text(json.dumps({'source':'Lab correction_cost using saved tuned pred_B.json and freshly exported ref_B.json; official correction_cost, no inference rerun','frames':costs,'total':totals},ensure_ascii=False,indent=2),encoding='utf-8')
    print('Tuned B:',totals)
    print('Wrote',SUB/'ref_B.json')

if __name__=='__main__':main()
