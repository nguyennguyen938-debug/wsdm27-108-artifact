"""Verify source hashes and local Ollama identity before a fresh Table 1 run."""
import argparse,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--ollama-manifest',type=Path);a=p.parse_args()
d=json.loads((ROOT/'MODEL-DIGESTS.json').read_text())
for r in d['dataset_files']:
 path=ROOT/'data/mind2web'/r['name']
 assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256'],f'Dataset hash mismatch: {path}'
if a.ollama_manifest:
 assert hashlib.sha256(a.ollama_manifest.read_bytes()).hexdigest()==d['ollama']['manifest_sha256'],'Ollama manifest differs from recorded local model'
 for row in d['ollama']['manifest']['layers']:
  path=a.ollama_manifest.parents[4]/'blobs'/row['digest'].replace(':','-')
  assert path.is_file(),f'Missing blob: {path}'
  h=hashlib.sha256()
  with path.open('rb') as f:
   for chunk in iter(lambda:f.read(8*1024*1024),b''):h.update(chunk)
  assert h.hexdigest()==row['digest'].split(':')[1],f'Blob hash mismatch: {path}'
print('Table 1 source hashes verified'+('; Ollama manifest and layer hashes verified' if a.ollama_manifest else ''))
