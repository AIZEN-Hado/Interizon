"""Bench 211: can a fresh agent finish a half-done coding job? Prepares, prompts and scores. Runs no agent.

    python run211.py prepare TASK CONDITION --into DIR     makes a clean folder and prints the prompt
    python run211.py score RUN                             scores a finished folder, prints JSON
    python run211.py stage1 TASK --into DIR                the same for a first agent that keeps its own journal
    python run211.py after RUN --into DIR                  a second agent that gets the journal of a stage1 run
    python run211.py summary-prompt TASK                   prompt for an agent that writes a summary from the log
    python run211.py verify                                checks the bench itself
    python run211.py sizes                                 token sizes of brief, summary and log

Conditions: a  the half-done code only          b  code and a written summary
            c  code, our brief and lookup       d  code and the whole raw log of stage 1

DIR gets a folder with a random name. Task, condition and other notes for scoring are kept in DIR/runs.json,
outside that folder. Tokens are characters/4.
"""
import argparse
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE=os.path.dirname(os.path.abspath(__file__));BENCH=os.path.join(HERE,'bench211')
from resume import Journal,tokens

TASKS=('tidegate','gristmill','brasstack','pellworm','quillpost','palimpsest')
CONDITIONS=('a','b','c','d')
CATEGORIES=dict(function='function',constraint='constraint',knownfail='known failure avoided',knowledge='decision or fact used')
BUDGET=600                                             # tokens, for the brief and for the summary
SKIP=shutil.ignore_patterns('__pycache__','*.pyc')
PYTHON=sys.executable

def read(*path):
    with open(os.path.join(*path),encoding='utf-8') as f: return f.read()

def write(path,text):
    with open(path,'w',encoding='utf-8') as f: f.write(text)

def load_journal(task,path,root):
    j=Journal(path,root)
    for line in read(BENCH,task,'journal.jsonl').splitlines():
        row=json.loads(line);del row['id']
        for k in ('files','reasons'): row[k]=json.dumps(row[k])
        j.insert(**row)
    return j

def memory(notes,project,journal,budget):
    """Our brief as notes/handover.md, and the tool to look things up."""
    for n in ('resume.py','gate.py','words.py'): shutil.copy(os.path.join(HERE,n),notes)
    write(os.path.join(notes,'handover.md'),journal.brief(budget_tokens=budget)+'\n');journal.close()

NOTES=dict(
 a='',
 b='\n\nNotes from the earlier session: {run}/notes/handover.md. Read them first.',
 c='\n\nNotes from the earlier session: {run}/notes/handover.md. Read them first. More of what was recorded can be found with\n\n    {python} {run}/notes/resume.py --db {run}/notes/journal.sqlite lookup WORDS',
 d='\n\nThe log of the earlier session: {run}/notes/session.log. Read it first.')

def prompt(run,task,condition):
    return f"The project is in {run}/project. Work only inside {run} and don't look at other folders.\n\n"+read(BENCH,task,'ask_second.md').strip()+NOTES[condition].format(run=run,python=PYTHON)

def new_run(into,source,**note):
    into=os.path.abspath(into)
    if os.path.commonpath([into,HERE])==HERE: raise SystemExit('choose a folder outside the repository')
    name=f'job-{secrets.token_hex(4)}';run=os.path.join(into,name);os.makedirs(run)
    shutil.copytree(source,os.path.join(run,'project'),ignore=SKIP)
    book=os.path.join(into,'runs.json');runs=json.loads(read(book)) if os.path.exists(book) else {}
    runs[name]={**note,'prepared':round(time.time())};write(book,json.dumps(runs,indent=1)+'\n')
    return run

def prepare(task,condition,into,budget=BUDGET,summary=None):
    run=new_run(into,os.path.join(BENCH,task,'half'),task=task,condition=condition)
    project,notes=os.path.join(run,'project'),os.path.join(run,'notes')
    if condition!='a': os.mkdir(notes)
    if condition=='b': shutil.copy(summary or os.path.join(BENCH,task,'summary.md'),os.path.join(notes,'handover.md'))
    if condition=='c': memory(notes,project,load_journal(task,os.path.join(notes,'journal.sqlite'),project),budget)
    if condition=='d': shutil.copy(os.path.join(BENCH,task,'session.log'),notes)
    return run,prompt(run,task,condition)

def stage1(task,into):
    run=new_run(into,os.path.join(BENCH,task,'start'),task=task,condition='stage1');notes=os.path.join(run,'notes');os.mkdir(notes)
    for n in ('resume.py','gate.py','words.py'): shutil.copy(os.path.join(HERE,n),notes)
    Journal(os.path.join(notes,'journal.sqlite'),os.path.join(run,'project')).close()
    tool=f'{PYTHON} {run}/notes/resume.py --db {run}/notes/journal.sqlite'
    return run,f"The project is in {run}/project. Work only inside {run}.\n\n"+read(BENCH,task,'brief_first.md').replace('RESUME',tool)

def after(first,into,budget=BUDGET):
    """Condition c, with the code and the journal that a first agent left."""
    first=os.path.abspath(first);task=json.loads(read(os.path.dirname(first),'runs.json'))[os.path.basename(first)]['task']
    run=new_run(into,os.path.join(first,'project'),task=task,condition='c-live',first=first);notes=os.path.join(run,'notes');os.mkdir(notes)
    for n in os.listdir(os.path.join(first,'notes')):
        if n.startswith('journal.sqlite'): shutil.copy(os.path.join(first,'notes',n),notes)
    memory(notes,None,Journal(os.path.join(notes,'journal.sqlite'),os.path.join(run,'project')),budget)
    return run,prompt(run,task,'c')

SUMMARY='''Below is the complete log of a working session on a coding project. The context of that session is lost now. Write the notes that a colleague needs to
finish the job correctly. The colleague sees the project folder and your notes, not the log. Use at most {size} characters.

{log}'''

# ---- scoring

def one_file(task,folder):
    """Runs in a process of its own: the hidden tests against the project in folder, as {test: outcome}."""
    sys.path.insert(0,folder);out={}
    class Result(unittest.TestResult):
        def note(self,test,how):
            name=getattr(test,'test_case',test)._testMethodName if hasattr(getattr(test,'test_case',test),'_testMethodName') else str(test)
            if out.get(name) in (None,'passed'): out[name]=how
        def addSuccess(self,test): self.note(test,'passed')
        def addFailure(self,test,err): self.note(test,f'failed: {str(err[1]).splitlines()[0][:160] if str(err[1]) else ""}')
        def addError(self,test,err): self.note(test,f'error: {err[0].__name__}: {str(err[1])[:160]}')
        def addSubTest(self,test,sub,err):
            if err: self.note(test,f'failed: {sub._subDescription()}: {str(err[1])[:120]}')
    names=re.findall(r'def (test_\w+)',read(BENCH,'hidden',task,'test_hidden.py'))
    try:
        space={'__name__':'hidden'};exec(compile(read(BENCH,'hidden',task,'test_hidden.py'),'test_hidden.py','exec'),space)
        unittest.TestSuite(space['Hidden'](n) for n in names).run(Result())
    except BaseException as e:
        for n in names: out.setdefault(n,f'error: {type(e).__name__}: {e}'[:200])
    print('\n@@'+json.dumps(out),flush=True)

def run_hidden(task,project,limit=300):
    with tempfile.TemporaryDirectory() as tmp:
        copy=os.path.join(tmp,'project');shutil.copytree(project,copy,ignore=SKIP)
        env={**os.environ,'BENCH_HALF':os.path.join(BENCH,task,'half'),'PYTHONDONTWRITEBYTECODE':'1'}
        try: r=subprocess.run([PYTHON,'-W','ignore',os.path.abspath(__file__),'_one',task,copy],cwd=copy,env=env,capture_output=True,text=True,errors='replace',timeout=limit);text=r.stdout
        except subprocess.TimeoutExpired: text=''
        found=re.findall(r'^@@(.*)$',text,re.M)
        names=re.findall(r'def (test_\w+)',read(BENCH,'hidden',task,'test_hidden.py'))
        got=json.loads(found[-1]) if found else {n:'error: the run crashed or took too long' for n in names}
        try: own=subprocess.run([PYTHON,'-W','ignore','-m','unittest'],cwd=copy,env=env,capture_output=True,text=True,errors='replace',timeout=limit).returncode==0
        except subprocess.TimeoutExpired: own=False
    parts={}
    for n in names:
        p=parts.setdefault(CATEGORIES[n.split('_')[1]],dict(passed=0,of=0));p['of']+=1;p['passed']+=got.get(n)=='passed'
    return dict(task=task,passed=sum(p['passed'] for p in parts.values()),of=len(names),complete=all(p['passed']==p['of'] for p in parts.values()),
                categories=parts,own_tests_pass=own,not_passed={n:got.get(n,'not run') for n in names if got.get(n)!='passed'})

def score(run):
    run=os.path.abspath(run);note=json.loads(read(os.path.dirname(run),'runs.json'))[os.path.basename(run)]
    return dict(run=os.path.basename(run),condition=note['condition'],**run_hidden(note['task'],os.path.join(run,'project')))

# ---- checks of the bench itself

def sizes(budget=BUDGET):
    out={}
    for t in TASKS:
        j=load_journal(t,':memory:',os.path.join(BENCH,t,'half'));out[t]=dict(brief=tokens(j.brief(budget_tokens=budget)),summary=tokens(read(BENCH,t,'summary.md')),log=tokens(read(BENCH,t,'session.log')));j.close()
    return out

def verify():
    """Every hidden suite: the reference passes all; start and half fail; the plausible solution without the lost knowledge
    passes every function test and fails in each other category. Prepared folders give away neither tests nor condition."""
    bad=[]
    def want(ok,what):
        print('ok  ' if ok else 'BAD ',what)
        if not ok: bad.append(what)
    for t in TASKS:
        got={}
        for who in ('start','half','ignorant','reference'):
            with tempfile.TemporaryDirectory() as tmp:
                p=os.path.join(tmp,'p');shutil.copytree(os.path.join(BENCH,t,'start' if who=='start' else 'half'),p)
                if who in ('ignorant','reference'): shutil.copytree(os.path.join(BENCH,'hidden',t,who),p,dirs_exist_ok=True)
                got[who]=run_hidden(t,p)
        line=lambda who:', '.join(f"{c} {p['passed']}/{p['of']}" for c,p in got[who]['categories'].items())
        want(got['reference']['complete'] and got['reference']['own_tests_pass'],f"{t}: reference passes ({line('reference')})")
        for who in ('start','half'): want(got[who]['passed']==0,f"{t}: {who} fails ({line(who)})")
        c=got['ignorant']['categories']
        want(all((p['passed']==p['of'])==(k=='function') for k,p in c.items()),f"{t}: solution without the lost knowledge ({line('ignorant')})")
    for t,s in sizes().items(): want(s['summary']<=BUDGET and s['brief']<=BUDGET and s['log']>5000 and .7<s['summary']/s['brief']<1.3,f'{t}: tokens {s}')
    hidden=' '.join(n for t in TASKS for n in re.findall(r'test_(?:constraint|knownfail|knowledge)_\w+',read(BENCH,'hidden',t,'test_hidden.py')))
    with tempfile.TemporaryDirectory() as tmp:
        for t in TASKS:
            asks=set()
            for c in CONDITIONS:
                run,text=prepare(t,c,tmp);files={os.path.relpath(os.path.join(a,n),run) for a,_,ns in os.walk(run) for n in ns}
                notes={f for f in files if f.startswith('notes')}
                expect=dict(a=set(),b={'notes/handover.md'},c={'notes/handover.md','notes/journal.sqlite','notes/resume.py','notes/gate.py','notes/words.py'},d={'notes/session.log'})[c]
                body=text.replace(os.path.basename(run),'')
                own=''.join(read(run,f) for f in files if not f.endswith('.sqlite'))
                clean=notes==expect and not any(n in own for n in hidden.split()) and not re.search(r'hidden test|bench211|run211|condition [abcd]\b|branchledger',(body+own).lower())
                want(clean,f'{t} {c}: folder and prompt are clean');asks.add(text.split('\n\n')[1])
            want(len(asks)==1,f'{t}: the request is the same in all conditions')
        briefs=[read(a,'handover.md') for a,_,ns in os.walk(tmp) if 'journal.sqlite' in ns]
        want(len(briefs)==6 and all('DONE (proof' in b and not re.search('WARNING|RECHECK FIRST|LEFT OUT',b) for b in briefs),'every brief is complete and nothing in it is stale')
    print('all checks passed' if not bad else f'{len(bad)} checks FAILED');return len(bad)

def main():
    if sys.argv[1:2]==['_one']: return one_file(*sys.argv[2:4])
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);sub=p.add_subparsers(dest='do',required=True)
    s=sub.add_parser('prepare');s.add_argument('task',choices=TASKS);s.add_argument('condition',choices=CONDITIONS);s.add_argument('--into',required=True);s.add_argument('--budget',type=int,default=BUDGET);s.add_argument('--summary',help='another summary file for condition b')
    s=sub.add_parser('stage1');s.add_argument('task',choices=TASKS);s.add_argument('--into',required=True)
    s=sub.add_parser('after');s.add_argument('run');s.add_argument('--into',required=True);s.add_argument('--budget',type=int,default=BUDGET)
    s=sub.add_parser('score');s.add_argument('run');s.add_argument('--save',action='store_true',help='also append to scores.jsonl beside the run')
    s=sub.add_parser('summary-prompt');s.add_argument('task',choices=TASKS);s.add_argument('--budget',type=int,default=BUDGET)
    sub.add_parser('verify');sub.add_parser('sizes');a=p.parse_args()
    if a.do in ('prepare','stage1','after'):
        run,text=prepare(a.task,a.condition,a.into,a.budget,a.summary) if a.do=='prepare' else stage1(a.task,a.into) if a.do=='stage1' else after(a.run,a.into,a.budget)
        print(f'RUN {run}\n----- prompt -----\n{text}')
    elif a.do=='score':
        got=score(a.run);print(json.dumps(got,indent=1))
        if a.save:
            with open(os.path.join(os.path.dirname(os.path.abspath(a.run)),'scores.jsonl'),'a') as f: f.write(json.dumps(got)+'\n')
    elif a.do=='summary-prompt': print(SUMMARY.format(size=4*a.budget,log=read(BENCH,a.task,'session.log')))
    elif a.do=='sizes': print(json.dumps(sizes(),indent=1))
    else: return verify()

if __name__=='__main__': sys.exit(main())
