"""Losslessly archive first replay bytes; never replace the original evidence."""
import gzip,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'results/replay.jsonl';target=ROOT/'results/replay.jsonl.gz'
assert source.exists() and not target.exists()
raw=source.read_bytes();packed=gzip.compress(raw,compresslevel=9,mtime=0)
assert gzip.decompress(packed)==raw
target.write_bytes(packed)
(ROOT/'results/replay-manifest.json').write_text(json.dumps({'format':'gzip of unchanged first JSONL bytes','uncompressed_sha256':hashlib.sha256(raw).hexdigest(),'archive_sha256':hashlib.sha256(packed).hexdigest(),'uncompressed_bytes':len(raw),'archive_bytes':len(packed)},indent=2)+'\n')
print(len(raw),'first-output bytes archived as',len(packed),'bytes; exact round trip checked')
