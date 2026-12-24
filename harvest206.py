"""Install consecutive yearly releases, record memories in each, replay them in the next.

harvest206.py WORK ENV_PYTHON train|test
"""
import concurrent.futures as cf,gzip,json,os,re,subprocess,sys,urllib.request
from pathlib import Path
# distribution name -> import name. The test list was fixed before any of it was installed.
SPLIT=dict(
 train={'networkx':'networkx','fonttools':'fontTools','nltk':'nltk','pandas':'pandas','scikit-image':'skimage','mpmath':'mpmath','pint':'pint',
        'boltons':'boltons','pyrsistent':'pyrsistent','arrow':'arrow','more-itertools':'more_itertools','toolz':'toolz','natsort':'natsort',
        'inflect':'inflect','construct':'construct','humanize':'humanize','dask':'dask'},
 test={'sympy':'sympy','xarray':'xarray','scikit-learn':'sklearn','astropy':'astropy','biopython':'Bio','scipy':'scipy','music21':'music21',
       'glom':'glom','funcy':'funcy','uncertainties':'uncertainties','textdistance':'textdistance','sqlglot':'sqlglot','galois':'galois',
       'trimesh':'trimesh','statsmodels':'statsmodels','ftfy':'ftfy'})
LIMIT,GAP=900,300
HERE=Path(__file__).resolve().parent

def releases(name):
    """One final release for each gap of at least 300 days that Python 3.9 can install."""
    q=urllib.request.Request(f'https://pypi.org/simple/{name}/',headers={'Accept':'application/vnd.pypi.simple.v1+json'})
    files=json.load(urllib.request.urlopen(q,timeout=60))['files']
    first={}
    for f in files:
        n=f['filename'];v=None
        m=re.match(r'[^-]+-([0-9][0-9.]*)-(.+)\.whl$',n)
        if m and re.search(r'py3|cp39-(cp39|abi3)-manylinux[^-]*x86_64|cp39-cp39-manylinux[^-]*x86_64',m[2]) and not re.search(r'macosx|win',n): v=m[1]
        m=re.match(r'.+-([0-9][0-9.]*)\.(tar\.gz|zip)$',n)
        if m and name not in ('pandas','scikit-image','scikit-learn','astropy','biopython','scipy','statsmodels'): v=v or m[1]
        need=f.get('requires-python') or ''
        if v and not f.get('yanked') and not re.search(r'>=\s*3\.(1\d)',need):
            first[v]=min(first.get(v,'9'),f.get('upload-time','9'))
    order=sorted(first.items(),key=lambda z:z[1]);out=[]
    from datetime import datetime
    day=lambda t:datetime.fromisoformat(t[:10]).toordinal()
    order=[(v,t) for v,t in order if '2017-06'<t<'2026-07']
    for v,t in order:
        if not out or day(t)-day(out[-1][1])>=GAP: out.append((v,t[:10]))
    return out[-9:]

def shell(cmd,seed,seconds=2400):
    env=dict(os.environ,PYTHONHASHSEED=str(seed),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MPLBACKEND='agg',HOME='/tmp/h206',MPLCONFIGDIR='/tmp/h206')
    os.makedirs('/tmp/h206',exist_ok=True)
    return subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=seconds,cwd='/tmp/h206')

def package(args):
    work,python,name,module=args;log=[];site={}
    versions=releases(name)
    for v,_ in versions:
        d=work/'site'/f'{name}-{v}'
        if not (d/module).exists() and not (d/(module+'.py')).exists():
            r=subprocess.run(['uv','pip','install','-q','--target',str(d),'--no-deps','-p',python,f'{name}=={v}'],capture_output=True,text=True)
            if r.returncode: log.append(f'{v} install failed');continue
        site[v]=d
    have=[(v,t) for v,t in versions if v in site]
    base=lambda *v:str(work/'runs'/'-'.join((name,)+v))
    def go(site,out,mode,arg,seed):
        r=shell([python,str(HERE/'run206.py'),str(site),module,out,mode,str(arg)],seed)
        if r.returncode: raise RuntimeError(r.stderr.strip()[-160:])
        return r.stdout.strip()
    for i,(a,ta) in enumerate(have):
        for b,tb in have[i+1:i+3]:
            if Path(base(a,b)+'.meta.json').exists(): continue
            try:
                m=base(a)+'.a1.gz'
                if not Path(m).exists(): log.append(a+' '+go(site[a],m,'collect',LIMIT,1))
                if not Path(base(a)+'.a2.gz').exists(): go(site[a],base(a)+'.a2.gz','replay',m,2)
                for x in (1,2): go(site[b],base(a,b)+f'.b{x}.gz','replay',m,x)
                Path(base(a,b)+'.meta.json').write_text(json.dumps(dict(name=name,module=module,a=a,b=b,ta=ta,tb=tb,step=have.index((b,tb))-i)))
            except Exception as e:
                log.append(f'{a}->{b} FAILED {type(e).__name__} {str(e)[-120:]}')
    return name,log

if __name__=='__main__':
    work,python,split=Path(sys.argv[1]).resolve(),os.path.abspath(sys.argv[2]),sys.argv[3]
    names=sys.argv[4].split(',') if len(sys.argv)>4 else list(SPLIT[split])
    (work/'runs').mkdir(parents=True,exist_ok=True)
    jobs=[(work,python,n,SPLIT[split][n]) for n in names]
    with cf.ThreadPoolExecutor(2) as pool:
        for name,log in pool.map(package,jobs):
            print(name);[print('  ',l) for l in log];sys.stdout.flush()
