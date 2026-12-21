import json
from world_bench import experiment
if __name__=='__main__':
    for seed in range(261,271):
        for policy in ('gain','coverage','balanced'):
            print(json.dumps(experiment(seed,18,'normal',policy)),flush=True)
