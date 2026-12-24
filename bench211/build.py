"""Replays each task's stage 1 and writes what a second agent can be given.

    python bench211/build.py [TASK ...]        writes half/, session.log and journal.jsonl
    python bench211/build.py --check           fails if a replay differs from what is stored

session.py in each task lists the steps. The words of the user and the assistant were written by us; every
command in it is really run on the project, so the outputs and failures in the log are real.
Journal records (step 'mem') are made at that point of the replay and do not appear in the log.
"""
import difflib
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile

HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.dirname(HERE))
from resume import COLUMNS,Journal

TASKS=('tidegate','gristmill','brasstack','pellworm','quillpost','palimpsest')
DROP=shutil.ignore_patterns('__pycache__','*.pyc')

def tidy(text,root):
    text=text.replace(os.path.realpath(root),'/work').replace(root,'/work')
    text=re.sub(r'\bin \d+\.\d+s','in 0.01s',text)
    return re.sub(r'/usr/(?:local/)?lib/python3\.\d+|/[\w/.-]*/lib/python3\.\d+','/usr/lib/python3',text)

def replay(task,into):
    """Returns (log text, journal rows). into becomes the half-done project."""
    src=os.path.join(HERE,task);shutil.copytree(os.path.join(src,'start'),into,ignore=DROP)
    steps=runpy.run_path(os.path.join(src,'session.py'))['STEPS'];out=[];j=Journal(root=into)
    env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0','LC_ALL':'C.UTF-8','COLUMNS':'100'}
    os.environ.update(PYTHONDONTWRITEBYTECODE='1')
    full=lambda name:os.path.join(into,name)
    def put(name,text):
        os.makedirs(os.path.dirname(full(name)) or into,exist_ok=True)
        with open(full(name),'w') as f: f.write(text)
    for do,*x in steps:
        if do in ('user','assistant'): out.append(f'[{do}]\n{x[0].strip()}')
        elif do=='run':
            r=subprocess.run(x[0],shell=True,cwd=into,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
            out.append(f'[tool bash]\n$ {x[0]}\n{tidy(r.stdout,into).rstrip()}'+(f'\n(exit {r.returncode})' if r.returncode else ''))
        elif do=='write': put(x[0],x[1]);out.append(f'[tool write_file] {x[0]}\n{x[1].rstrip()}')
        elif do=='edit':
            with open(full(x[0])) as f: old=f.read()
            if old.count(x[1])!=1: raise ValueError(f'{task}: edit of {x[0]} matches {old.count(x[1])} times: {x[1][:60]!r}')
            new=old.replace(x[1],x[2]);put(x[0],new)
            out.append(f'[tool edit_file] {x[0]}\n'+'\n'.join(list(difflib.unified_diff(old.splitlines(),new.splitlines(),lineterm='',n=2))[2:]))
        elif do=='mem':
            r=j.record(x[0],x[1],**(x[2] if len(x)>2 else {}))
            if r['state']!='store': raise ValueError(f'{task}: not stored: {x[1]} {r}')
        else: raise ValueError(do)
    rows=[{**dict(zip(COLUMNS,e.values())),'at':1.7e9+60*n} for n,e in enumerate(j.rows('main'))];j.close()
    return '\n\n'.join(out)+'\n',''.join(json.dumps(r)+'\n' for r in rows)

def tree(root):
    out={}
    for at,dirs,names in os.walk(root):
        dirs[:]=[d for d in dirs if d!='__pycache__']
        for n in names:
            with open(os.path.join(at,n),'rb') as f: out[os.path.relpath(os.path.join(at,n),root)]=f.read()
    return out

def main(args):
    check='--check' in args;bad=0
    for task in [a for a in args if a!='--check'] or TASKS:
        with tempfile.TemporaryDirectory() as tmp:
            into=os.path.join(tmp,task);log,journal=replay(task,into);src=os.path.join(HERE,task)
            if check:
                same=tree(into)==tree(os.path.join(src,'half')) and all(open(os.path.join(src,n)).read()==t for n,t in (('session.log',log),('journal.jsonl',journal)))
                print(task,'same' if same else 'DIFFERS');bad+=not same
            else:
                shutil.rmtree(os.path.join(src,'half'),True);shutil.copytree(into,os.path.join(src,'half'),ignore=DROP)
                for n,t in (('session.log',log),('journal.jsonl',journal)):
                    with open(os.path.join(src,n),'w') as f: f.write(t)
                print(f'{task}: log {len(log)//4} tokens, {journal.count(chr(10))} records')
    return bad

if __name__=='__main__': sys.exit(main(sys.argv[1:]))
