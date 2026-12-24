"""Replay a Git history as a stream of functions edited, for worth209.py.

mine209.py REPOS OUT name name ...   (heads are pinned in heads204.json)

Each line of the output is one non-merge commit that changed non-test Python, oldest first:
edited functions, functions that vanished, files renamed, author, message, sizes, and which
names each changed file mentions. Nothing about later commits is written into a line.
"""
from collections import OrderedDict
import gzip
import json
from pathlib import Path
import re
import subprocess
import sys

HEADER=re.compile(r'([ \t]*)(async[ \t]+def|def|class)[ \t]+(\w+)')
HUNK=re.compile(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@')
WORD=re.compile(r'[A-Za-z_]\w{3,}')
CLOSERS=(')',']','}','"""',"'''")

def is_test(path):
    *folders,name=path.split('/')
    return (any(f in ('tests','test','testing') for f in folders) and not path.startswith('django/test/')
            or name.startswith('test_') or name.endswith('_test.py') or name in ('conftest.py','tests.py'))

def spans(text):
    """[(qualified name, first line, last line)] of functions and methods; nested functions belong to the outer one.

    A line scan, not a parser, so that Python 2 files and files with errors work the same way.
    """
    out,stack,decorated,last=[],[],None,0        # stack: (indent, kind, name, first line)
    def close(indent):
        while stack and stack[-1][0]>=indent:
            i,kind,name,first=stack.pop()
            if kind=='def': out.append((name,first,last))
    for n,line in enumerate(text.split('\n'),1):
        bare=line.lstrip(' \t')
        if not bare.strip() or bare[0]=='#': continue
        indent=len(line[:len(line)-len(bare)].expandtabs())
        if not bare.startswith(CLOSERS): close(indent)
        if bare[0]=='@':
            decorated=decorated or n
        elif not any(s[1]=='def' for s in stack):
            m=HEADER.match(line)
            if m:
                name='.'.join([s[2].rsplit('.',1)[-1] for s in stack]+[m[3]])
                stack.append((indent,'class' if m[2]=='class' else 'def',name,decorated or n))
            decorated=None
        else:
            decorated=None
        last=n
    close(-1)
    return out

class Blobs:
    def __init__(self,repo,size=3000):
        self.p=subprocess.Popen(['git','-C',repo,'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        self.cache,self.size=OrderedDict(),size

    def __getitem__(self,sha):
        """(function spans, sorted names mentioned, lines) of one file version."""
        if sha in self.cache:
            self.cache.move_to_end(sha);return self.cache[sha]
        if not sha.strip('0'): return [],[],0
        self.p.stdin.write(sha.encode()+b'\n');self.p.stdin.flush()
        head=self.p.stdout.readline().split()
        text=self.p.stdout.read(int(head[2])).decode('utf8','replace') if head[1]==b'blob' else ''
        if head[1]==b'blob': self.p.stdout.read(1)
        text=text.replace('\r\n','\n')
        self.cache[sha]=value=(spans(text),sorted(set(WORD.findall(text))),text.count('\n')+1)
        if len(self.cache)>self.size: self.cache.popitem(last=False)
        return value

    def close(self):
        self.p.stdin.close();self.p.stdout.close();self.p.wait()

def hit(found,ranges):
    """Names of the functions whose lines overlap one of the ranges."""
    return {name for name,a,b in found for x,y in ranges if a<=y and x<=b}

def commits(repo,head):
    p=subprocess.Popen(['git','-C',repo,'-c','core.quotePath=false','-c','diff.renameLimit=2000','log','--no-merges','--reverse','--date-order',
                        '--full-index','-M','-p','-U0','--no-color','--no-ext-diff','--no-textconv',
                        '--format=%x01%H%x02%an%x02%ct%x02%B%x03',head,'--','*.py'],stdout=subprocess.PIPE)
    commit=file=None;message=False
    for raw in p.stdout:
        line=raw.decode('utf8','replace').rstrip('\n')
        if line.startswith('\x01'):
            if commit: yield commit
            sha,author,when,line=line[1:].split('\x02',3)
            commit,file,message=dict(sha=sha,author=author,time=int(when),text='',files=[]),None,True
        if message:
            if line.endswith('\x03'): message=False;line=line[:-1]
            commit['text']+=line+'\n'
        elif line.startswith('diff --git '):
            file=dict(old=None,new=None,a='0'*40,b='0'*40,minus=[],plus=[]);commit['files'].append(file)
            m=re.match(r'diff --git a/(.*) b/(.*)$',line)
            if m: file['old'],file['new']=m[1],m[2]
        elif line.startswith('rename from '): file['old']=line[12:]
        elif line.startswith('rename to '): file['new']=line[10:];file['moved']=True
        elif line.startswith('index ') and not file['plus'] and not file['minus']:
            file['a'],file['b']=line[6:].split(' ')[0].split('..')
        elif line.startswith('@@'):
            m=HUNK.match(line)
            a,n,b,k=int(m[1]),int(m[2] or 1),int(m[3]),int(m[4] or 1)
            if n: file['minus'].append((a,a+n-1))
            if k: file['plus'].append((b,b+k-1))
    p.stdout.close()
    if commit: yield commit
    if p.wait(): raise RuntimeError(f'git log failed on {repo}')

def mine(repo,head,names=None):
    """One record per commit. To follow a live project, keep the names dict and pass it again with 'last..new' as head."""
    blobs,names=Blobs(repo),{} if names is None else names      # path -> names its latest version mentions
    for c in commits(repo,head):
        edited,gone,moved,spread,sizes={},[],[],{},{}
        for f in c['files']:
            old,new=f['old'],f['new']
            if not (new or '').endswith('.py') or is_test(new) and is_test(old): continue
            if f.get('moved'): moved.append((old,new))
            before,after=blobs[f['a']],blobs[f['b']]
            if f['a'].strip('0') or f['b'].strip('0'):
                was,now=set(names.pop(old,())),set(after[1])
                names[new]=after[1]
                for w in was-now: spread[w]=spread.get(w,0)-1
                for w in now-was: spread[w]=spread.get(w,0)+1
                sizes[new]=after[2] if f['b'].strip('0') else 0
            elif old!=new and old in names: names[new]=names.pop(old)
            if is_test(new): continue
            here={}
            for name,a,b in after[0]: here[name]=here.get(name,0)+b-a+1
            there={name for name,_,_ in before[0]}
            for name in sorted((hit(before[0],f['minus'])|hit(after[0],f['plus']))&set(here)):
                edited[f'{new}::{name}']=[here[name],int(name not in there)]
            gone+=[f'{new}::{name}' for name in sorted(there-set(here))]
        if edited or gone or moved or spread:
            yield dict(sha=c['sha'],author=c['author'],time=c['time'],text=c['text'].strip()[:600],edited=edited,gone=gone,
                       moved=moved,sizes=sizes,spread={w:n for w,n in sorted(spread.items()) if n})
    blobs.close()

if __name__=='__main__':
    repos,out=Path(sys.argv[1]),Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    heads=json.loads((Path(__file__).parent/'heads204.json').read_text())
    for name in sys.argv[3:]:
        n=0
        with open(out/f'{name}.tmp','wb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',mtime=0,compresslevel=4,filename='') as f:
            for c in mine(str(repos/f'{name}.git'),heads[name]):
                f.write((json.dumps(c)+'\n').encode());n+=1
        (out/f'{name}.tmp').rename(out/f'{name}.jsonl.gz')
        print(name,n,flush=True)
