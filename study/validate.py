"""Independent source-state replay and exact rational endpoint/cell oracle."""
import gzip,hashlib,itertools,json,math
from fractions import Fraction
from pathlib import Path
import numpy as np
from geometry import level_set as sweep_under_test
ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'sources/upstream';manifest=json.loads((ROOT/'SOURCE_MANIFEST.json').read_text());selection=json.loads((ROOT/'results/selection.json').read_text());packing=json.loads((ROOT/'results/replay-manifest.json').read_text())
archive=(ROOT/'results/replay.jsonl.gz').read_bytes();raw=gzip.decompress(archive)
assert hashlib.sha256(archive).hexdigest()==packing['archive_sha256'] and hashlib.sha256(raw).hexdigest()==packing['uncompressed_sha256']
assert hashlib.sha256((source/'algos/cptc.py').read_bytes()).hexdigest()==manifest['function_file_sha256']

def join(regions):
    combined=[]
    for low,high in sorted(regions):
        if not combined or low>combined[-1][1]:combined.append([low,high])
        elif high>combined[-1][1]:combined[-1][1]=high
    return combined

def member(regions,x):return any(low<=x<=high for low,high in regions)
def measure(regions):return math.fsum(high-low for low,high in regions)

def oracle(intervals):
    endpoints=sorted({value for interval in intervals for value in (interval['lo'],interval['hi'])})
    rational=[Fraction(x) for x in endpoints]
    triples=[(Fraction(r['lo']),Fraction(r['hi']),Fraction(r['p'])) for r in intervals]
    target=Fraction(.9);pieces=[];probes=[]
    for i,x in enumerate(rational):
        if sum((p for low,high,p in triples if low<=x<=high),Fraction())>=target:pieces.append([endpoints[i],endpoints[i]])
        probes.append((x,sum((p for low,high,p in triples if low<=x<=high),Fraction())>=target))
        if i+1<len(rational):
            middle=(x+rational[i+1])/2
            included=sum((p for low,high,p in triples if low<=middle<=high),Fraction())>=target
            probes.append((middle,included))
            if included:pieces.append([endpoints[i],endpoints[i+1]])
    return join(pieces),probes

checked=0;probe_count=0;run_count=0;seen=set();source_cache={}
params={'3_mode_system':(.2,3),'bouncing_ball_dyn':(.2,3),'bouncing_ball_obs':(1,5),'electricity':(1,60),'traffic':(1,.2)}
for line in raw.splitlines():
    run=json.loads(line);dataset=run['dataset'];key=(dataset,run['source_row'],run['seed']);assert key not in seen;seen.add(key)
    if dataset not in source_cache:
        path=source/'data/inference_per_z'/f'{dataset}.npz';item=next(r for r in manifest['archives'] if r['file']==path.name)
        assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256']
        with np.load(path,allow_pickle=False) as saved:
            g=saved['ground_truth'].reshape(saved['ground_truth'].shape[:2]);p=saved['all_mean'].reshape(saved['all_mean'].shape[:2]);prob=saved['all_z_probs'];m=saved['z_mean'].reshape(prob.shape)
            source_cache[dataset]=(g,p,prob,m)
    g,p,prob,m=source_cache[dataset];i=run['source_row'];gamma,initial=params[dataset];warm=min(g.shape[1]//2,100)
    chosen=sorted(range(len(g)),key=lambda index:hashlib.sha256(f'interval-geometry-v1:{dataset}:{index}'.encode()).hexdigest())[:32]
    assert i in chosen and run['seed'] in (0,1,2) and run['warm_start']==warm and (run['gamma'],run['initial_radius'])==(gamma,initial)
    assert next(x for x in selection['selection'] if x['dataset']==dataset)['rows']==chosen
    residual=[np.linalg.norm(g[i,t]-p[i,t]) for t in range(g.shape[1])]
    histories=[[initial]+[residual[t] for t in range(warm) if prob[i,t,z]>.3] for z in range(prob.shape[-1])]
    fallback=residual[:warm]+[initial];levels=[.1]*prob.shape[-1];rng=np.random.RandomState(run['seed'])
    assert len(run['records'])==g.shape[1]-warm
    for t,record in zip(range(warm,g.shape[1]),run['records']):
        assert record['time']==t
        base=float(p[i,t]);actual=float(g[i,t]);intervals=[]
        for state in range(prob.shape[-1]):
            if prob[i,t,state]==0:continue
            scores=histories[state] if len(histories[state])>=25 else fallback
            radius=float(np.quantile(scores,max(0.,min(1.,1-levels[state]))));center=float(m[i,t,state])
            intervals.append({'state':state,'center':center,'radius':radius,'lo':center-radius,'hi':center+radius,'p':float(prob[i,t,state])})
        ascending=sorted(intervals,key=lambda r:(r['p'],r['state']));included=[];mass=0
        for interval in ascending:
            if mass<.9:included.append([interval['lo'],interval['hi']]);mass+=prob[i,t,interval['state']]
        up_regions=join(included);down=[];mass_fraction=Fraction()
        for interval in sorted(intervals,key=lambda r:(-r['p'],r['state'])):
            if mass_fraction>=Fraction(.9):break
            down.append([interval['lo'],interval['hi']]);mass_fraction+=Fraction(interval['p'])
        level_regions,probes=oracle(intervals);sweep_output=sweep_under_test(intervals);assert sweep_output==level_regions
        expected={'ascending':up_regions,'descending':join(down),'level_set':level_regions}
        centered=[{**r,'center':r['center']-base,'lo':r['lo']-base,'hi':r['hi']-base} for r in ascending]
        assert record['intervals']==centered and record['target_residual']==actual-base
        assert record['source_reported_first_diameter']==2*ascending[0]['radius']
        for name,regions in expected.items():
            value=record['geometry'][name]
            assert value['regions']==[[low-base,high-base] for low,high in regions]
            assert value['length']==measure(regions) and value['covered']==member(regions,actual) and value['empty']==(not regions)
        rational_regions=[(Fraction(low),Fraction(high)) for low,high in sweep_output]
        for x,inside in probes:assert any(low<=x<=high for low,high in rational_regions)==inside
        probe_count+=len(probes)
        selected=int(rng.choice(prob.shape[-1],p=prob[i,t]));error=int(not member(up_regions,actual))
        levels[selected]+=(gamma*(.1-error));histories[selected].append(residual[t]);checked+=1
    run_count+=1
    if run_count%96==0:print('Independently checked',run_count,'source replays',flush=True)
assert checked==67200 and run_count==480
result={'state':'pass','source_pin':manifest['pin'],'replay_uncompressed_sha256':packing['uncompressed_sha256'],'runs_checked':run_count,'snapshots_checked':checked,'rational_endpoint_and_open_cell_probes_checked':probe_count,'geometry_mismatches':0,'sweep_file_sha256':hashlib.sha256((ROOT/'study/geometry.py').read_bytes()).hexdigest(),'all_source_histories_quantiles_random_updates_and_geometry_checked':True,'selection_sha256':hashlib.sha256((ROOT/'results/selection.json').read_bytes()).hexdigest()}
(ROOT/'results/validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
