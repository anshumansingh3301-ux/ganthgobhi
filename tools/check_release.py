"""Validate a checkout or an exported RC zip without reading private runtime state."""
from pathlib import Path
import sys,zipfile,json,yaml
root=Path(__file__).resolve().parents[1]
for f in ['compose.yaml','compose.gpu.yaml','.github/workflows/verify.yml']:
 if f.startswith('.github/') and not (root/f).exists():
  f = 'docs/verify.yml'
 assert yaml.safe_load((root/f).read_text(encoding='utf-8-sig'))
assert 'ports' not in yaml.safe_load((root/'compose.yaml').read_text())['services']['db']
assert json.loads((root/'frontend/package.json').read_text())['version']=='1.0.0-rc.4'
for f in ['README.md','INSTALL.md','SECURITY.md','frontend/public/sample.mp4','config/ranking_config.json','reports/phase_4_future_synthetic.csv','backend/migrations/versions/0003.py']:
 assert (root/f).is_file(),f
if len(sys.argv)>1:
 with zipfile.ZipFile(sys.argv[1]) as z:
  assert z.testzip() is None
  for n in z.namelist():
   assert not set(Path(n).parts)&{'.venv','.git','.local','node_modules','..','.env','.semantic_cache'}
   assert not Path(n).suffix.lower() in {'.db','.sqlite','.pem','.key','.pyc'}
print('RC checks passed')
