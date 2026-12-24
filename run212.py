"""Bench 212: one long project, six later tasks. Runs no agent.

    run212.py verify
    run212.py writers --into DIR            folders and prompts for the agents that write the summary and the journal from the log
    run212.py prepare SUMMARY JOURNAL --into DIR      18 folders: task x (summary, memory, log); prompts in DIR.prompts
    run212.py score DIR                     scores all, prints JSON
"""
import json,os,re,secrets,shutil,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
from resume import Journal,tokens
HERE=Path(__file__).resolve().parent;B=HERE/'bench212';PY=sys.executable;BUDGET=600
TASKS=('refunds','manifest','alerts','board','fuel','points');WAYS=('summary','memory','log')
SKIP=shutil.ignore_patterns('__pycache__','*.pyc')
CLOSE=f"\n\nUse {PY}. Do the work yourself, without other agents and without the web. End with a report of at most five sentences."

def tests(project,task):
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'p';shutil.copytree(project,p,ignore=SKIP);shutil.copy(B/'hidden'/'test_hidden.py',p/'zz_hidden.py')
        names=re.findall(r'def (test_\w+)',(B/'hidden'/'test_hidden.py').read_text().split(f'class {task}(')[1].split('\nclass ')[0])
        r=subprocess.run([PY,'-m','unittest','-v']+[f'zz_hidden.{task}.{n}' for n in names],cwd=p,capture_output=True,text=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}).stderr
        good={n for n in names if re.search(rf'^{n} .*\.\.\. ok$',r,re.M)}
        own=subprocess.run([PY,'-m','unittest'],cwd=project,capture_output=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}).returncode==0
    part=lambda k:[n for n in names if n.startswith('test_'+k)]
    return dict(history=len(good&set(part('history'))),of=len(part('history')),function=len(good&set(part('function')))==len(part('function')),missed=sorted(set(names)-good),own_tests=own)

def verify():
    ok=True
    for t in TASKS:
        for who in ('reference','uninformed',None):
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/'p';shutil.copytree(B/'project',p,ignore=SKIP)
                if who:
                    with open(p/'kestrel'/f'{t}.py','a') as f: f.write('\n'+(B/'hidden'/who/f'{t}.py').read_text())
                if who=='reference':
                    name=dict(refunds='refund_amount',manifest='coast_guard_file',alerts='text_message',board='quay_board',fuel='litres_used',points='points_for')[t]
                    a=p/'kestrel'/'api.py';a.write_text(a.read_text().replace(']',f'    "{t}.{name}",\n]'))
                r=tests(p,t)
            fine=r['function'] and (r['history']==r['of'] if who=='reference' else r['history']<=2) if who else not r['function'] and not r['history']
            ok&=fine;print('ok ' if fine else 'BAD',t,who or 'untouched',r['history'],'/',r['of'],'function',r['function'],r['missed'] if who=='reference' else '')
    return ok

def folder(into):
    d=Path(into).resolve()/f'job-{secrets.token_hex(4)}';shutil.copytree(B/'project',d/'project',ignore=SKIP);(d/'notes').mkdir();return d

def tool(d):
    for n in ('resume.py','gate.py','words.py'): shutil.copy(HERE/n,d/'notes')
    return f'{PY} {d}/notes/resume.py --db {d}/notes/journal.sqlite'

START="The project is in {d}/project. Work only inside {d} and don't look at other folders.\n\n"
def writers(into):
    d=folder(into);shutil.copy(B/'session.log',d/'notes')
    print(d,'\n'+START.format(d=d)+f"{d}/notes/session.log is the log of all work sessions on this project so far. The context of those sessions is lost. Write {d}/notes/handover.md: what a colleague needs to go on with the project. The colleague will see the project folder and your notes, not the log, and you don't know which part they will be asked to work on. Read the whole log. The notes may have at most {BUDGET*4} characters, count them. Don't change the project."+CLOSE)
    logs=(B/'session.log').read_text().split('\n\n===== ');half=len(logs)//2
    d=folder(into);c=tool(d);Journal(str(d/'notes'/'journal.sqlite'),str(d/'project')).close()
    (d/'notes'/'part1.log').write_text('\n\n===== '.join(logs[:half])+'\n');(d/'notes'/'part2.log').write_text('===== '+'\n\n===== '.join(logs[half:]))
    for k in (1,2):
        print('\n'+str(d),k,'\n'+START.format(d=d)+f"{d}/notes/part{k}.log is the log of the {'first' if k==1 else 'second'} half of the work sessions on this project. The context of those sessions is lost. Record what later sessions will need in the project's journal, as you would have done while working. You don't know what later sessions will be about. Read the whole log. The tool is\n\n    {c} --help\n\n"+("" if k==1 else "The first half has been recorded already, see `log`. Where something has changed since, use --replaces. ")+"In --files name the file of the area a record is about, for example kestrel/crew.py. Leave --files out when it holds for the whole project. You may write a script that calls the tool. Don't change the project."+CLOSE)

def later(into):
    log=lambda d:shutil.copy(B/'session2.log',d/'notes')
    d=folder(into);log(d);shutil.copy(B/'summary_by_agent.md',d/'notes'/'handover.md')
    print(d,'\n'+START.format(d=d)+f"{d}/notes/handover.md are the notes on this project up to session 75. {d}/notes/session2.log is the log of the work sessions since then. The context of all sessions is lost. Bring handover.md up to date: what a colleague needs to go on with the project. The colleague will see the project folder and your notes, not the logs, and you don't know which part they will be asked to work on. Read the whole log. The notes may have at most {BUDGET*4} characters, count them. Don't change the project."+CLOSE)
    d=folder(into);c=tool(d);log(d);shutil.copy(B/'journal_by_agents.sqlite',d/'notes'/'journal.sqlite');q=__import__('sqlite3').connect(d/'notes'/'journal.sqlite');q.execute("UPDATE place SET root='../project'");q.commit();q.close()
    print('\n'+str(d),'\n'+START.format(d=d)+f"{d}/notes/session2.log is the log of the latest work sessions on this project. The context of those sessions is lost. Record what later sessions will need in the project's journal, as you would have done while working. You don't know what later sessions will be about. Read the whole log. The tool is\n\n    {c} --help\n\nThe sessions before have been recorded already, see `log`. Where something has changed since, use --replaces. In --files name the file of the area a record is about, for example kestrel/crew.py. Leave --files out when it holds for the whole project. You may write a script that calls the tool. Don't change the project."+CLOSE)

def prepare(summary,journal,into):
    prompts=Path(str(into).rstrip('/')+'.prompts');prompts.mkdir(parents=True);key={}
    for t in TASKS:
        for w in WAYS:
            d=folder(into);n=d/'notes';text=START.format(d=d)+(B/'requests'/f'{t}.md').read_text().strip()
            if w=='summary': shutil.copy(summary,n/'handover.md');text+=f'\n\nNotes from the earlier sessions: {n}/handover.md. Read them first.'
            if w=='memory':
                c=tool(d);src=Journal(journal,str(d/'project'));dst=__import__('sqlite3').connect(n/'journal.sqlite');src.db.backup(dst);dst.execute("UPDATE place SET root='../project'");dst.commit();dst.close();src.close()
                j=Journal(str(n/'journal.sqlite'));brief=j.focus((B/'requests'/f'{t}.md').read_text(),budget_tokens=BUDGET);j.close();(n/'handover.md').write_text(brief+'\n')
                text+=f'\n\nNotes from the earlier sessions: {n}/handover.md. Read them first. More of what was recorded can be found with\n\n    {c} lookup WORDS'
            if w=='log': (n/'session.log').write_text((B/'session.log').read_text()+'\n'+(B/'session2.log').read_text());text+=f'\n\nThe log of all earlier sessions: {n}/session.log.'
            (prompts/f'{t}-{w}.txt').write_text(text+CLOSE);key[d.name]=[t,w]
    (prompts/'key.json').write_text(json.dumps(key,indent=1));print(json.dumps(key))

def interval(x,seed=21201):
    x=np.asarray(x,float);r=np.random.default_rng(seed);b=[x[r.integers(0,len(x),len(x))].mean() for _ in range(5000)];return [round(float(v),3) for v in (x.mean(),*np.quantile(b,(.025,.975)))]
def score(into):
    key=json.loads(Path(str(into).rstrip('/')+'.prompts','key.json').read_text());R={(t,w):tests(Path(into)/d/'project',t) for d,(t,w) in key.items()}
    s={w:np.array([R[t,w]['history']/R[t,w]['of'] for t in TASKS]) for w in WAYS}
    return dict(history={w:f"{sum(R[t,w]['history'] for t in TASKS)}/{sum(R[t,w]['of'] for t in TASKS)}" for w in WAYS},share={w:interval(s[w]) for w in WAYS},
        memory_minus={w:interval(s['memory']-s[w]) for w in ('summary','log')},tasks_all_right={w:sum(R[t,w]['history']==R[t,w]['of'] and R[t,w]['function'] for t in TASKS) for w in WAYS},
        function={w:sum(R[t,w]['function'] for t in TASKS) for w in WAYS},runs={f'{t} {w}':R[t,w] for t in TASKS for w in WAYS})

if __name__=='__main__':
    a=sys.argv
    if a[1]=='verify': sys.exit(not verify())
    if a[1]=='writers': writers(a[3])
    if a[1]=='later': later(a[3])
    if a[1]=='prepare': prepare(a[2],a[3],a[5])
    if a[1]=='score': print(json.dumps(score(a[2]),indent=1))
