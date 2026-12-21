import json,sys
from collections import Counter,defaultdict

def report(file):
    totals=defaultdict(Counter)
    for line in file:
        row=json.loads(line)
        totals[row['condition'],row['policy']].update({k:row[k] for k in ('total','correct','accepted','wrong','opposite','reference')})
    for k,d in totals.items():
        print(*k,round(100*d['correct']/d['total'],2),d['accepted'],d['wrong'],d['opposite'],round(d['reference']/d['total'],2))

if __name__=='__main__':
    with open(sys.argv[1]) as file: report(file)
