import json
from explore_bench import trial

if __name__=="__main__":
    for seed in range(831,841):
        for env in ("stable","drift","noise"):
            for b in (4,10):
                for p in ("balanced","value"):
                    print(json.dumps(trial(seed,env,b,p)),flush=True)
