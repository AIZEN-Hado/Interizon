from fault_planning import stream,environment,evaluate,Blocked,filter_rare,consensus,assess,json
from collect_walk import compare
if __name__=='__main__':
    for seed in range(6501,6541):
        f=environment(seed)
        t,truth=stream(seed,'double')
        for name,u in [('filter',filter_rare(t)),('consensus',consensus(t))]:
            row=evaluate(f,u,seed,Blocked())
            if name=='consensus':row.update(assess(t,u,truth))
            print(json.dumps(dict(row,kind='double',method=name)),flush=True)
