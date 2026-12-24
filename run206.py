"""Run remembered observations against one installed version (Python 3.9 worker).

run206.py SITE PACKAGE OUT.json.gz collect LIMIT      record memories from their own docstrings, with line traces
run206.py SITE PACKAGE OUT.json.gz replay MEMORIES    run the same code again
run206.py SITE PACKAGE OUT.json.gz retrace MEMORIES   the same, with line traces (used from 207 on)
Each memory runs in its own forked process, directory and time limit.
"""
import sys
site,package,out,mode,arg=sys.argv[1:6]
site=__import__('os').path.abspath(site);out=__import__('os').path.abspath(out)
sys.path.insert(0,site)
import contextlib,doctest,gzip,hashlib,importlib,io,json,os,pkgutil,random,re,shutil,signal,tempfile,time,warnings
warnings.simplefilter('ignore')
import coverage
import numpy as np

SECONDS=6
SKIP=re.compile(r'(^|\.)(tests?|testing|_?vendor|externals|extern|conftest|benchmarks?|__main__|setup|deprecated|examples|plotting|gui|ipython)(\.|$)')

def modules():
    root=importlib.import_module(package)
    assert os.path.abspath(root.__file__).startswith(os.path.abspath(site)),root.__file__
    names=[package]
    for m in pkgutil.walk_packages(getattr(root,'__path__',[]),package+'.',onerror=lambda n:None):
        if not SKIP.search(m.name[len(package):]):
            names.append(m.name)
    for name in sorted(set(names)):
        try:
            with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                yield importlib.import_module(name)
        except BaseException:
            continue

def clean(text):
    return re.sub(r'0x[0-9a-fA-F]+','0x',text).replace(os.getcwd(),'.')

PRELUDE={}
def preload():
    """Names a reader takes for granted; loaded once, before any fork."""
    for name,target in dict(np='numpy',pd='pandas',plt='matplotlib.pyplot',nx='networkx').items():
        try: PRELUDE[name]=importlib.import_module(target)
        except BaseException: pass

def execute(sources,module):
    """Outputs of each step, as a person at the prompt would see them."""
    random.seed(0);np.random.seed(0)
    try:
        space=dict(importlib.import_module(module).__dict__)
    except BaseException as e:
        return ['!module '+type(e).__name__]*len(sources)
    space['__name__']='__main__'
    for name,value in PRELUDE.items():
        space.setdefault(name,value)
    results=[]
    for source in sources:
        said=io.StringIO();shown=[]
        def show(value):
            if value is not None:
                shown.append(repr(value))
        keep,sys.displayhook=sys.displayhook,show
        try:
            with contextlib.redirect_stdout(said),contextlib.redirect_stderr(io.StringIO()):
                exec(compile(source,'<memory>','single',dont_inherit=True),space)
            text=said.getvalue()+'\n'.join(shown)
        except BaseException as e:
            if isinstance(e,TimeoutError):
                raise
            text='!'+type(e).__name__
        finally:
            sys.displayhook=keep
        results.append(clean(text))
    return results

def child(memory,trace,pipe):
    place=tempfile.mkdtemp();os.chdir(place)
    def late(*_):
        raise TimeoutError
    signal.signal(signal.SIGALRM,late);signal.alarm(SECONDS)
    lines={};outputs=None
    try:
        if trace:
            cov=coverage.Coverage(data_file=None,include=[os.path.join(site,package,'*')],config_file=False,messages=False)
            cov.start()
        try:
            outputs=execute(memory['code'],memory['module'])
        finally:
            if trace:
                cov.stop()
                data=cov.get_data()
                for f in data.measured_files():
                    if data.lines(f): lines[os.path.relpath(f,site)]=sorted(data.lines(f))
    except BaseException:
        outputs=None
    signal.alarm(0)
    short=None if outputs is None else [dict(t=x[:300],h=hashlib.sha1(x.encode('utf8','replace')).hexdigest()[:16]) for x in outputs]
    with os.fdopen(pipe,'wb') as f:
        f.write(json.dumps(dict(out=short,lines=lines)).encode())
    os.chdir('/');shutil.rmtree(place,ignore_errors=True)
    os._exit(0)

def isolated(memory,trace):
    read,write=os.pipe();pid=os.fork()
    if pid==0:
        os.close(read)
        devnull=os.open(os.devnull,os.O_RDWR)
        for d in (0,1,2): os.dup2(devnull,d)
        child(memory,trace,write)
    os.close(write)
    import select
    data=b'';end=time.time()+SECONDS+4
    with os.fdopen(read,'rb',0) as f:
        while True:
            ready,_,_=select.select([f],[],[],max(0,end-time.time()))
            if not ready:
                os.kill(pid,signal.SIGKILL);data=b'';break
            part=f.read(1<<20)
            if not part: break
            data+=part
    os.waitpid(pid,0)
    try:
        return json.loads(data)
    except ValueError:
        return dict(out=None,lines={})

def collect(limit):
    finder=doctest.DocTestFinder(exclude_empty=True);seen={}
    for m in modules():
        try:
            tests=finder.find(m,m.__name__)
        except BaseException:
            continue
        for t in tests:
            code=[e.source for e in t.examples if not e.options.get(doctest.SKIP)]
            want=sum(bool(e.want.strip()) for e in t.examples)
            if not code or not want or len(code)>40:
                continue
            key=hashlib.sha1('\n'.join(code).encode('utf8','replace')).hexdigest()[:16]
            seen.setdefault(key,dict(id=key,name=t.name,module=m.__name__,code=code,at=t.lineno,file=os.path.relpath(t.filename,site) if t.filename else None))
    all_=[seen[k] for k in sorted(seen)]
    return all_[:limit]

if __name__=='__main__':
    os.environ.setdefault('MPLBACKEND','agg')
    if mode=='collect':
        memories=collect(int(arg))
    else:
        memories=json.load(gzip.open(arg,'rt'));list(modules())
    preload()
    result=[]
    begin=time.time()
    for m in memories:
        r=isolated(m,mode!='replay')
        result.append(dict({k:m[k] for k in (m if mode=='collect' else ('id',))},**r))
        if time.time()-begin>1500: break
    with gzip.open(out,'wt') as f: json.dump(result,f)
    print(package,mode,len(memories),'ran',len(result),'ok',sum(r['out'] is not None for r in result),round(time.time()-begin),'s')
