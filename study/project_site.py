import gzip,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
read=lambda p:json.loads((ROOT/p).read_text())
v=read('results/validation.json');a=read('results/analysis.json');m=read('results/replay-manifest.json');selection=read('results/selection.json')
assert v['state']=='pass' and a['replay_uncompressed_sha256']==m['uncompressed_sha256']==v['replay_uncompressed_sha256']
packed=(ROOT/'results/replay.jsonl.gz').read_bytes();assert hashlib.sha256(packed).hexdigest()==m['archive_sha256']
groups={}
for line in gzip.decompress(packed).splitlines():
 run=json.loads(line);groups.setdefault((run['dataset'],run['seed']),[]).append(run)
site=ROOT/'website';(site/'conditions').mkdir(parents=True,exist_ok=True);conditions=[]
for (dataset,seed),runs in groups.items():
 name=f'conditions/{dataset}-{seed}.json';body=json.dumps({'scope':'Saved centered geometry from unchanged source calibration; retrospective alternatives','dataset':dataset,'seed':seed,'runs':runs},separators=(',',':'))+'\n';(site/name).write_text(body)
 conditions.append({'dataset':dataset,'seed':seed,'file':name,'sha256':hashlib.sha256(body.encode()).hexdigest(),'source_rows':[r['source_row'] for r in runs],'snapshots':sum(len(r['records']) for r in runs)})
(site/'data.json').write_text(json.dumps({'scope':a['scope'],'source_pin':selection['source_pin'],'replay_sha256':m['uncompressed_sha256'],'analysis_sha256':hashlib.sha256((ROOT/'results/analysis.json').read_bytes()).hexdigest(),'snapshots':a['snapshots'],'oracle_probes':a['endpoint_and_cell_probes'],'geometry_mismatches':a['geometry_mismatches'],'datasets':a['datasets'],'conditions':conditions},separators=(',',':'))+'\n');print('Projected15dataset/seedconditions,all480runs/67200snapshots;no rawforecastarchive')
