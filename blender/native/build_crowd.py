"""Build a batch of native crowd people from persona files (blender/native/crowd/*.json).
  python3 blender/native/build_crowd.py [id,id,...] [--jobs 2] [--from head|assemble|finish|render]
Each person runs the native pipeline in its own Blender processes with NATIVE_PERSONA set:
head (SDF) -> assemble (shared native body + tailored outfit) -> rig (pose) -> finish (look, outfit
details) -> studio renders -> validate. Outputs:
  assets-src/native_human/crowd/<id>.blend        editable character
  docs/screens/native/crowd/<id>/                  renders, logs, validation.json (local only)
"""
import argparse, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent; REPO = HERE.parent.parent
BLENDER = '/opt/homebrew/bin/blender'
BODY = REPO / 'docs/screens/native/chen_look/body_stage1.blend'          # shared native body (build_body.py)
BASE_HEAD = REPO / 'docs/screens/native/chen_look/head_look_clean.blend' # carries the head object and its look
STEPS = ['head', 'assemble', 'rig', 'finish', 'render', 'validate']

def run_person(pid, start):
    W = REPO / 'docs/screens/native/crowd' / pid; W.mkdir(parents=True, exist_ok=True)
    OUT = REPO / 'assets-src/native_human/crowd' / f'{pid}.blend'; OUT.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, NATIVE_PERSONA=str(HERE / 'crowd' / f'{pid}.json'))
    jobs = {
        'head': ('head_clay.py', [W / 'head', '.6', '--no-render']),
        'assemble': ('assemble_character.py', [BASE_HEAD, BODY, W / 'rest.blend']),
        'rig': ('rig.py', [W / 'rest.blend', W / 'posed.blend']),
        'finish': ('finish_character.py', [W / 'posed.blend', OUT, '--head', W / 'head/head_clay.blend']),
        'render': ('studio.py', [OUT, W, 'body_front,body_34,body_back,face_front,face_34,face_side', '64', '--save', OUT]),
        'validate': ('validate_character.py', [OUT, W / 'validation.json']),
    }
    for name in STEPS[STEPS.index(start):]:
        script, args = jobs[name]; t = time.time()
        with open(W / f'{name}.log', 'w') as log:
            try:
                r = subprocess.run([BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '--python', str(HERE / script), '--']
                                   + [str(a) for a in args], cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=1500)
                code = r.returncode
            except subprocess.TimeoutExpired:
                code = 'timeout'
        print(f'{pid:12s} {name:9s} {"ok" if code == 0 else "FAILED"} {time.time() - t:5.0f}s', flush=True)
        if code != 0:
            return pid, name                      # a failed validation is reported too (the build itself is kept)
    return pid, None

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('ids', nargs='?'); ap.add_argument('--jobs', type=int, default=2)
    ap.add_argument('--from', dest='start', default='head', choices=STEPS)
    a = ap.parse_args()
    ids = a.ids.split(',') if a.ids else sorted(p.stem for p in (HERE / 'crowd').glob('*.json'))
    with ThreadPoolExecutor(a.jobs) as ex:
        res = list(ex.map(lambda p: run_person(p, a.start), ids))
    bad = [r for r in res if r[1]]
    print('failed:', bad if bad else 'none')
    sys.exit(1 if bad else 0)
