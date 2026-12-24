"""One front door to the memory of a coding project.

    python project_memory.py wake --db notes.sqlite --root PROJECT "Fix the retry delay on redirects" --budget 6000

A fresh agent runs this after its context was lost. It gets, inside one hard token budget:
  1. the handover: goal, the user's rules, decisions, failed attempts, next step (resume.py)
  2. the code the request most likely needs, with the reason for each piece (find.py)
Everything written to the journal passes the gate (gate.py). worth() says which functions deserve notes (worth.py).
Code is read from the working folder, so unfinished work is seen; past tasks come from Git if there is any.
"""
import argparse
import hashlib
import os
import subprocess
from pathlib import Path

from find import Memory,tokens
from mine210 import Git,clean,is_code
from resume import Journal
from worth import Worth

COMMITS=2500
HANDOVER=.4                                      # largest share of the budget the handover may take

class Reader(Git):
    """Functions from files on disk as well as from Git."""
    def __init__(self,root):
        self.disk={}
        super().__init__(root)
    def read(self,sha):
        return self.disk[sha] if sha in self.disk else super().read(sha)
    def file(self,path):
        text=path.read_text('utf8','replace');sha='disk-'+hashlib.sha1(text.encode('utf8','replace')).hexdigest();self.disk[sha]=text
        return {k:self.text[h] for k,h in self.functions(sha).items()}
    def close(self):
        self.p.stdin.close();self.p.stdout.close();self.p.wait()

class ProjectMemory:
    def __init__(self,root,db=':memory:',commits=COMMITS):
        self.root=Path(root).resolve();self.journal=Journal(db,root=str(self.root));self.memory=Memory();self.watch=Worth()
        r=Reader(self.root)
        try:
            if self._git(): self._past(r,commits)
            for folder,inside,files in os.walk(self.root):
                inside[:]=sorted(d for d in inside if not d.startswith('.') and d not in ('__pycache__','node_modules','venv','build','dist'))
                for f in sorted(files):
                    p=(Path(folder)/f);name=p.relative_to(self.root).as_posix()
                    if is_code(name) and not p.is_symlink():
                        for q,source in r.file(p).items(): self.memory.add_function(name,q,source)
        finally: r.close()
    def _git(self):
        top=subprocess.run(['git','-C',str(self.root),'rev-parse','--show-toplevel'],capture_output=True,text=True)
        return top.returncode==0 and Path(top.stdout.strip()).resolve()==self.root and subprocess.run(['git','-C',str(self.root),'rev-parse','-q','--verify','HEAD'],capture_output=True).returncode==0
    def _past(self,r,commits):
        raw=r.run('log','--no-merges','--no-renames','--root','--raw','--no-abbrev',f'-n{commits}','--format=%x01%H%x02%B%x03','HEAD')
        for part in reversed(raw.split('\x01')[1:]):
            head,rest=part.split('\x03',1);touched,edited,gone=[],{},[]
            for l in rest.strip().split('\n'):
                if not l.startswith(':'): continue
                meta,path=l.split('\t',1);_,_,a,b,_=meta.split(' ')
                if not is_code(path): continue
                old=r.functions(a) if a.strip('0') else {};new=r.functions(b) if b.strip('0') else {}
                if (a.strip('0') and not old)!=(b.strip('0') and not new) and a.strip('0') and b.strip('0'): continue   # one side does not parse
                for k in sorted(set(old)|set(new)):
                    if old.get(k)!=new.get(k):
                        touched.append((path,k))
                        if k in new: edited[f'{path}::{k}']=r.text[new[k]].count('\n')+1
                        else: gone.append(f'{path}::{k}')
            self.memory.add_commit(clean(head.split('\x02',1)[1]),touched);self.watch.commit(edited,gone)
    def close(self):
        self.journal.close()
    def worth(self,share=.10):
        """The functions whose notes most deserve room, best first."""
        return self.watch.keep(share)
    def wake(self,request,budget_tokens=6000,task='main'):
        """What a fresh agent should read first. Never longer than the budget."""
        brief=self.journal.focus(request,task,max(200,int(budget_tokens*HANDOVER)))
        parts=[brief,'','CODE THIS REQUEST MOST LIKELY NEEDS (a guess from words, past tasks and edit history; look further if it does not fit)']
        goal=' '.join(e['text'] for e in self.journal.live(task) if e['kind'] in ('goal','next') and e['source']!='outside')
        room=budget_tokens-tokens('\n'.join(parts))-10
        for x in self.memory.find(f'{request}\n{goal}',max(0,room)) if self.memory.rows else []:
            block=f'\n--- {x.path} :: {x.name}   [{x.why}]\n{x.source}'
            if tokens('\n'.join(parts+[block]))<=budget_tokens: parts.append(block)
        return '\n'.join(parts)

def main(argv=None):
    p=argparse.ArgumentParser(description='The memory of a coding project. Write to it with resume.py; read it with wake.')
    s=p.add_subparsers(dest='what',required=True)
    w=s.add_parser('wake',help='what a fresh agent should read first');w.add_argument('request');w.add_argument('--budget',type=int,default=6000);w.add_argument('--task',default='main')
    k=s.add_parser('worth',help='functions whose notes deserve room');k.add_argument('--share',type=float,default=.10)
    for x in (w,k): x.add_argument('--db',default='.branchledger.sqlite');x.add_argument('--root',default='.')
    a=p.parse_args(argv);m=ProjectMemory(a.root,a.db)
    print(m.wake(a.request,a.budget,a.task) if a.what=='wake' else '\n'.join(m.worth(a.share)));m.close()

if __name__=='__main__': main()
