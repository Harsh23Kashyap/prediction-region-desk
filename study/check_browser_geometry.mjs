import fs from 'node:fs';
import zlib from 'node:zlib';
import assert from 'node:assert/strict';
import {levelSet,descendingUnion,contains,measure} from '../website/regions.mjs';
const raw=zlib.gunzipSync(fs.readFileSync(new URL('../results/replay.jsonl.gz',import.meta.url))).toString();
let records=0;
for(const line of raw.trim().split('\n')) {
 for(const row of JSON.parse(line).records) {
  assert.deepEqual(levelSet(row.intervals),row.geometry.level_set.regions);
  assert.deepEqual(descendingUnion(row.intervals),row.geometry.descending.regions);
  for(const name of ['ascending','descending','level_set']) {
   const geometry=row.geometry[name];
   assert.equal(contains(geometry.regions,row.target_residual),geometry.covered);
   assert.ok(Math.abs(measure(geometry.regions)-geometry.length)<=1e-9*Math.max(1,geometry.length));
  }
  records++;
 }
}
const singleton=[{state:0,lo:-1,hi:0,p:.5},{state:1,lo:0,hi:1,p:.5}];
assert.deepEqual(levelSet(singleton),[[0,0]]);
assert.equal(contains(levelSet(singleton),0),true);
assert.deepEqual(levelSet([{state:0,lo:-2,hi:-1,p:.5},{state:1,lo:1,hi:2,p:.5}]),[]);
assert.throws(()=>levelSet([{lo:0,hi:-1,p:1}]));
assert.throws(()=>levelSet([{lo:0,hi:1,p:-.1}]));
const report={state:'pass',snapshots_checked:records,geometry_module:'website/regions.mjs',all_exact_level_sets_and_descending_unions_match_private_oracle_bound_records:true,all_saved_coverage_and_lengths_match_centered_geometry:true,isolated_endpoint_disjoint_invalid_bounds_and_probability_fixtures:true};
fs.writeFileSync(new URL('../results/browser-geometry-validation.json',import.meta.url),JSON.stringify(report,null,2)+'\n');
console.log(report);
