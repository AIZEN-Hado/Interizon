from multistep import trial
import json
if __name__=='__main__':
    for seed in range(1701,1721):
        for kind in ('triple',):
            for row in trial(seed,kind,follow=True):print(json.dumps(row),flush=True)
