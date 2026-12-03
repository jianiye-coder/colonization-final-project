"""Rebuild the editable native student look. No third-party human mesh.
python3 blender/native/build_character.py --body-cache NATIVE_STAGE1.blend
"""
import argparse,shutil,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parent.parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--blender',default=shutil.which('blender') or '/Applications/Blender.app/Contents/MacOS/Blender')
p.add_argument('--body-cache',type=Path)
p.add_argument('--out',type=Path,default=REPO/'assets-src/native_human/chen_liang_look.blend')
p.add_argument('--work',type=Path,default=REPO/'docs/screens/native/chen_look/build')
a=p.parse_args();a.work=a.work.resolve();a.out=a.out.resolve();a.work.mkdir(parents=True,exist_ok=True);a.out.parent.mkdir(parents=True,exist_ok=True)
def run(name,script,args,timeout=600):
    log=a.work/(name+'.log');print(name,log,flush=True)
    with log.open('w') as stream:
        subprocess.run([a.blender,'-b','--factory-startup','--python-exit-code','1','--python',str(HERE/script),'--']+[str(x) for x in args],
                       cwd=REPO,stdout=stream,stderr=subprocess.STDOUT,check=True,timeout=timeout)
body=a.body_cache.resolve() if a.body_cache else a.work/'body_native.blend'
if a.body_cache and not body.is_file():raise FileNotFoundError(body)
if not a.body_cache:run('body','build_body.py',[body,a.work/'body_work'],1200)
run('head','head_clay.py',[a.work/'head','.6','--no-render'])
run('look','look.py',[a.work/'head/head_clay.blend',a.work/'head_look.blend'])
run('assemble','assemble_character.py',[a.work/'head_look.blend',body,a.work/'character_rest.blend'])
run('rig','rig.py',[a.work/'character_rest.blend',a.work/'character_posed.blend'])
run('finish','finish_character.py',[a.work/'character_posed.blend',a.out])
run('render','studio.py',[a.out,a.work/'renders','body_front,body_34,body_back,face_front,face_34,face_side','96','--save',a.out])
run('validate','validate_character.py',[a.out,a.work/'validation.json'])
print('Saved',a.out)
