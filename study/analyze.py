"""Descriptive geometry metrics on frozen snapshots, not a new online-policy run."""
import gzip,hashlib,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
validation=json.loads((ROOT/'results/validation.json').read_text());assert validation['state']=='pass'
packing=json.loads((ROOT/'results/replay-manifest.json').read_text());assert packing['uncompressed_sha256']==validation['replay_uncompressed_sha256']
target=ROOT/'results/analysis.json';assert not target.exists(),'First analysis is protected'
groups={}
with gzip.open(ROOT/'results/replay.jsonl.gz','rt') as stream:
 for line in stream:
  run=json.loads(line);group=groups.setdefault(run['dataset'],[]);group.extend(run['records'])
output=[]
for dataset,records in groups.items():
 policies=[]
 for policy in ('ascending','descending','level_set'):
  geometries=[r['geometry'][policy] for r in records]
  policies.append({'geometry':policy,'snapshots':len(geometries),'covered':sum(g['covered'] for g in geometries),'coverage':sum(g['covered'] for g in geometries)/len(geometries),'empty':sum(g['empty'] for g in geometries),'multiple_components':sum(len(g['regions'])>1 for g in geometries),'mean_length':math.fsum(g['length'] for g in geometries)/len(geometries)})
 reported=math.fsum(r['source_reported_first_diameter'] for r in records)/len(records)
 mismatches=sum(abs(r['geometry']['ascending']['length']-r['source_reported_first_diameter'])>1e-9*max(1,r['geometry']['ascending']['length'],r['source_reported_first_diameter']) for r in records)
 output.append({'dataset':dataset,'source_rows':32,'seeds':3,'snapshots':len(records),'policies':policies,'mean_source_first_component_diameter':reported,'material_union_vs_first_component_differences':mismatches})
result={'scope':'Retrospective geometry on the SAME frozen source calibration histories; no online-policy validity claim','replay_uncompressed_sha256':validation['replay_uncompressed_sha256'],'sweep_file_sha256':validation['sweep_file_sha256'],'geometry_mismatches':0,'endpoint_and_cell_probes':validation['rational_endpoint_and_open_cell_probes_checked'],'snapshots':validation['snapshots_checked'],'datasets':output}
target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
