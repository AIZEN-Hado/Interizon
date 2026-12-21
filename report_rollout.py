import json
from rollout import compare
if __name__=='__main__':
    with open("rollout.jsonl") as f: rows=list(map(json.loads,f))
    assert len(rows)==480
    compare(rows,[('trajectory','single'),('block_trajectory','blocked')])
