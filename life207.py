"""Follow one library through its yearly releases: run every known memory in every release.

life207.py WORK ENV_PYTHON SITES name=module,name=module...
"""
import concurrent.futures as cf,gzip,json,os,subprocess,sys
from pathlib import Path
from harvest206 import HERE,releases,shell

LIMIT=400

def library(args):
    work,python,sites,name,module=args;log=[];have=[]
    for v,t in releases(name):
        d=sites/f'{name}-{v}'
        if not (d/module).exists() and not (d/(module+'.py')).exists():
            r=subprocess.run(['uv','pip','install','-q','--target',str(d),'--no-deps','-p',python,f'{name}=={v}'],capture_output=True,text=True)
            if r.returncode: log.append(f'{v} install failed');continue
        have.append((v,t,d))
    known={};steps=[];target=work/'life'/name;target.mkdir(parents=True,exist_ok=True)
    if (target/'steps.json').exists(): return name,['done before']
    def go(d,out,mode,arg,seed):
        r=shell([python,str(HERE/'run206.py'),str(d),module,str(out),mode,str(arg)],seed)
        if r.returncode: raise RuntimeError(r.stderr.strip()[-200:])
        return json.load(gzip.open(out,'rt'))
    for v,t,d in have:
        try:
            first=go(d,target/f'{v}.new.gz','collect',LIMIT,1)
            fresh=[{k:m[k] for k in ('id','name','module','code')} for m in first if m['id'] not in known]
            old=list(known.values());every=old+fresh
            if not every: log.append(f'{v} no memories');continue
            ask=target/f'{v}.ask.gz'
            with gzip.open(ask,'wt') as f: json.dump(old,f)
            one={r['id']:r for r in (go(d,target/f'{v}.old.gz','retrace',ask,1) if old else [])}
            one.update({m['id']:dict(id=m['id'],out=m['out'],lines=m['lines']) for m in first if m['id'] not in known})
            with gzip.open(ask,'wt') as f: json.dump(every,f)
            two={r['id']:r for r in go(d,target/f'{v}.two.gz','replay',ask,2)}
            state={}
            for m in every:
                a,b=one.get(m['id']),two.get(m['id'])
                o=a and a['out'];stable=bool(o) and b is not None and o==b['out']
                gone=bool(o) and any(x['t'].startswith(('!NameError','!module')) for x in o)
                good=stable and not gone and any(x['t'] and x['t'][0]!='!' for x in o) and bool(a['lines'])
                state[m['id']]=dict(stable=stable,gone=gone,good=good,answer=[x['h'] for x in o] if o else None,lines=a['lines'] if a and stable else {})
            for m in fresh:
                if state[m['id']]['good']: known[m['id']]=m
                else: state.pop(m['id'])
            with gzip.open(target/f'{v}.state.gz','wt') as f: json.dump(state,f)
            steps.append(dict(version=v,date=t,site=str(d),new=len([m for m in fresh if m['id'] in known]),known=len(known)))
        except Exception as e:
            log.append(f'{v} FAILED {type(e).__name__} {str(e)[-160:]}')
    for f in target.glob('*.gz'):
        if not f.name.endswith('.state.gz'): f.unlink()
    (target/'steps.json').write_text(json.dumps(dict(name=name,steps=steps,names={k:m['name'] for k,m in known.items()})))
    log.append(' '.join(f"{s['version']}:{s['known']}" for s in steps))
    return name,log

if __name__=='__main__':
    work,python,sites=Path(sys.argv[1]).resolve(),os.path.abspath(sys.argv[2]),Path(sys.argv[3]).resolve()
    jobs=[(work,python,sites,*x.split('=')) for x in sys.argv[4].split(',')]
    with cf.ThreadPoolExecutor(2) as pool:
        for name,log in pool.map(library,jobs):
            print(name);[print('  ',l) for l in log];sys.stdout.flush()
