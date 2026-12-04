"""Export the native crowd for the street: one GLB per person into public/models/people_native/, named after the
MPFB street model each stands in for, then meshopt-compress them.
  python3 blender/native/build_game.py [id,id,...] [--jobs 1]
The game loads them with ?people=native (src/walk/PopulationCast.tsx).
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BLENDER = '/opt/homebrew/bin/blender'
AS = {'laborer_a': 'jacket_a', 'laborer_b': 'jacket_b', 'gown_a': 'gown_a', 'gown_b': 'gown_b',
      'western_a': 'western_a', 'western_b': 'western_b', 'woman_a': 'woman_a', 'woman_b': 'woman_b'}
args = sys.argv[1:]
jobs = int(args[args.index('--jobs') + 1]) if '--jobs' in args else 1   # two GPU bakes at once run ~10x slower
ids = next((a.split(',') for a in args if not a.startswith('--') and (args.index(a) == 0 or args[args.index(a) - 1] != '--jobs')), list(AS))
unknown = [i for i in ids if i not in AS]
if unknown:
    sys.exit(f'unknown ids {unknown}; known: {list(AS)}')
OUT = ROOT / 'public/models/people_native'
LOGS = ROOT / 'docs/screens/native/crowd'
OUT.mkdir(parents=True, exist_ok=True)


def one(pid):
    variant = AS[pid]
    glb = OUT / f'{variant}.glb'
    log = LOGS / pid / 'game.log'
    log.parent.mkdir(parents=True, exist_ok=True)
    env = dict(__import__('os').environ, NATIVE_PERSONA=str(HERE / 'crowd' / f'{pid}.json'))
    for p in (glb, glb.with_suffix('.tmp.glb')):
        p.unlink(missing_ok=True)           # never leave a stale or partial model behind
    with open(log, 'w') as f:
        r = subprocess.run([BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '--python', str(HERE / 'game_export.py'), '--',
                            str(ROOT / 'assets-src/native_human/crowd' / f'{pid}.blend'), str(glb),
                            str(ROOT / 'public/models/people' / f'{variant}.glb'), variant], stdout=f, stderr=subprocess.STDOUT, env=env, timeout=1800)
    if r.returncode or not glb.exists():
        glb.unlink(missing_ok=True)
        return pid, f'FAILED (see {log})'
    tmp = glb.with_suffix('.tmp.glb')
    c = subprocess.run(['npx', '--no-install', 'gltf-transform', 'meshopt', str(glb), str(tmp), '--level', 'high'], cwd=ROOT,
                       capture_output=True, text=True)
    if c.returncode:
        glb.unlink(missing_ok=True); tmp.unlink(missing_ok=True)
        return pid, f'compress FAILED: {c.stderr[-300:]}'
    tmp.replace(glb)
    return pid, f'ok {glb.stat().st_size // 1024} KB'


with ThreadPoolExecutor(jobs) as ex:
    results = list(ex.map(one, ids))
for pid, r in results:
    print(f'{pid:10s} -> {AS[pid]:10s} {r}')
sys.exit(1 if any('FAILED' in r for _, r in results) else 0)
