from pref_eval import evaluate
import json,sys
from pathlib import Path

if __name__=='__main__':
    for split,version,name in [
        ('dev','v1','pref_dev'),('audit','v1','pref_audit'),
        ('fresh','v1','pref_v1'),('fresh','v2','pref_v2'),
        ('next','v1','next_v1'),('next','v3','next_v3')]:
        stored=json.loads(Path(name+'.json').read_text())
        stored.setdefault('version',version)
        current=evaluate(sys.argv[1],split,version)
        if current!=stored:raise ValueError((name,current,stored))
        print(name,current['tp'],current['predicted'],current['gold'])
