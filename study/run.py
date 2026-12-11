"""Execute the unchanged pinned function, then audit its frozen interval snapshots."""
import ast,hashlib,json,math,subprocess
from pathlib import Path
import numpy as np
from geometry import contains,descending_union,length,level_set,merge
ROOT=Path(__file__).resolve().parents[1]
PARAMS={'3_mode_system':(.2,3),'bouncing_ball_dyn':(.2,3),'bouncing_ball_obs':(1,5),'electricity':(1,60),'traffic':(1,.2)}

def main():
    target=ROOT/'results/replay.jsonl';assert not target.exists(),'First outputs are protected'
    manifest=json.loads((ROOT/'SOURCE_MANIFEST.json').read_text());up=ROOT/'sources/upstream'
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=up,text=True).strip()==manifest['pin']
    source=(up/manifest['function_file']).read_bytes();assert hashlib.sha256(source).hexdigest()==manifest['function_file_sha256']
    function=next(node for node in ast.parse(source).body if isinstance(node,ast.FunctionDef) and node.name=='conformal_prediction_cptc')
    namespace={'np':np,'math':math};exec(compile(ast.Module(body=[function],type_ignores=[]),str(up/manifest['function_file']),'exec'),namespace)
    selection=[];counts=0
    with target.open('x') as output:
        for dataset,(gamma,max_width) in PARAMS.items():
            file=up/'data/inference_per_z'/f'{dataset}.npz'
            item=next(x for x in manifest['archives'] if x['file']==file.name)
            assert hashlib.sha256(file.read_bytes()).hexdigest()==item['sha256']
            with np.load(file,allow_pickle=False) as saved:
                gt=saved['ground_truth'];pred=saved['all_mean'];means=saved['z_mean'];probs=saved['all_z_probs']
                if gt.ndim==3 and gt.shape[-1]==1:gt=gt.squeeze(-1)
                if pred.ndim==3 and pred.shape[-1]==1:pred=pred.squeeze(-1)
                if means.ndim==4 and means.shape[-1]==1:means=means.squeeze(-1)
                assert gt.shape==pred.shape and probs.shape==means.shape and probs.shape[:2]==gt.shape
                assert all(np.all(np.isfinite(value)) for value in (gt,pred,means,probs))
                assert np.all(probs>=0) and np.all(probs<=1) and np.allclose(probs.sum(axis=-1),1,rtol=0,atol=1e-5)
                chosen=sorted(range(len(gt)),key=lambda i:hashlib.sha256(f'interval-geometry-v1:{dataset}:{i}'.encode()).hexdigest())[:32]
                selection.append({'dataset':dataset,'rows':chosen,'source_sha256':item['sha256']})
                warm=min(gt.shape[1]//2,100)
                for series in chosen:
                    for seed in (0,1,2):
                        np.random.seed(seed)
                        coverage,reported,intervals=namespace['conformal_prediction_cptc'](gt[series],pred[series],probs[series],means[series],T=warm,alpha=.1,gamma=gamma,max_width=max_width,min_residuals=25)
                        records=[]
                        for offset,t in enumerate(range(warm,gt.shape[1])):
                            triples=intervals[t];states=sorted([z for z in range(probs.shape[-1]) if probs[series,t,z]>0],key=lambda z:(float(probs[series,t,z]),z))
                            assert len(triples)==len(states)
                            rows=[];selected=[];mass=0
                            for state,(mean,radius,probability) in zip(states,triples):
                                mean=float(mean);radius=float(radius);p=float(probability)
                                assert math.isfinite(mean) and math.isfinite(radius) and radius>=0
                                row={'state':state,'center':mean,'radius':radius,'lo':mean-radius,'hi':mean+radius,'p':p};rows.append(row)
                                if mass<.9:selected.append([row['lo'],row['hi']]);mass+=probability
                            geometries={'ascending':merge(selected),'descending':descending_union(rows),'level_set':level_set(rows)}
                            actual=float(gt[series,t]);base=float(pred[series,t])
                            assert contains(geometries['ascending'],actual)==bool(coverage[offset]),'As-is source coverage differs from selected union'
                            summary={name:{'regions':[[low-base,high-base] for low,high in region],'length':length(region),'covered':contains(region,actual),'empty':not region} for name,region in geometries.items()}
                            centered=[{**r,'center':r['center']-base,'lo':r['lo']-base,'hi':r['hi']-base} for r in rows]
                            records.append({'time':t,'target_residual':actual-base,'intervals':centered,'geometry':summary,'source_reported_first_diameter':2*float(reported[offset])})
                        run={'dataset':dataset,'source_row':series,'seed':seed,'warm_start':warm,'gamma':gamma,'initial_radius':max_width,'records':records}
                        output.write(json.dumps(run,separators=(',',':'),allow_nan=False)+'\n');output.flush();counts+=len(records)
            print('Completed',dataset,flush=True)
    assert counts==67200
    (ROOT/'results/selection.json').write_text(json.dumps({'protocol_commit':'ff00b86','execution_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'source_pin':manifest['pin'],'numpy_version':np.__version__,'runs':480,'records':counts,'selection':selection},indent=2)+'\n')
    print('Saved480sourcefunctionreplays/67200frozenintervalsnapshots',flush=True)
if __name__=='__main__':main()
