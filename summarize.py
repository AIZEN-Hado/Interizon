import json,statistics
def report():
    print("events mode bytes group write now past graph (median trial p95 us)")
    for row in map(json.loads,open('sql.jsonl')):
        print(row["n"],row["mode"],row["bytes"],
            *(round(statistics.median(r[k][1] for r in row["runs_us"]),3)
              for k in ("group","write","now","past","graph")))
if __name__=="__main__": report()

def snapshots():
    for path,label,fields in [('mdl.jsonl','noise',['flat','payload']),
                             ('stress.jsonl','scenario',['flat','learned','guarded','zlib','ordered_zlib'])]:
        with open(path) as f:
            data=list(map(json.loads,f))
        print(label,*fields,'(median bytes)')
        for k in dict.fromkeys(r[label] for r in data):
            print(k,*(statistics.median(r[f] for r in data if r[label]==k) for f in fields))

if __name__=="__main__": snapshots()
