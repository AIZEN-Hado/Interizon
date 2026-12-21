from world_bench import experiment
import json
if __name__=='__main__':
    for seed in range(161,171):
        for k in (6,18,36):
            for case in ('normal','near','noisy'):
                for policy in ('balanced','gain'):
                    print(json.dumps(experiment(seed,k,case,policy,matched=True)),flush=True)
