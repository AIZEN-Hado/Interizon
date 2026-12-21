import re,sys,json
from pathlib import Path
from pref_sample import sample,corpus
from bilateral import bilateral

def words(s):return ' '+' '.join(re.findall(r'\w+',s.casefold()))+' '
def measure(path):
    data=sample(path,True)
    turns={}
    for conv in corpus(path)[3:]:
        c=conv['conversation']
        sessions=sorted(int(k[8:]) for k in c if re.fullmatch(r'session_\d+',k))
        turns[conv['sample_id']]=[x for j in sessions for x in c[f'session_{j}']]
    out={k:[] for k in ['any','same','later','parsed','later_parsed']}
    for file in ['span_gold.json','transfer_gold.json']:
        for i,v in json.loads(Path(file).read_text()).items():
            c,turn,_,a,_=data[int(i)]
            t=turns[c]
            origin=next(j for j,r in enumerate(t) if r['dia_id']==turn)
            target=v.lstrip('!')
            match=(('pref',a,target),2 if v.startswith('!') else 1)
            flags=set()
            for j,r in enumerate(t):
                if j==origin:continue
                if words(target) in words(r['text']):
                    flags.add('any')
                    if r['speaker']==a:
                        flags.add('same')
                        if j>origin:flags.add('later')
                if r['speaker']==a and any(bilateral(s,a,j)==match for s in re.split(r'(?<=[.!?])\s+',r['text'])):
                    flags.add('parsed')
                    if j>origin:flags.add('later_parsed')
            for key in flags:out[key].append(int(i))
    return out
if __name__=='__main__':print(json.dumps(measure(sys.argv[1])))
