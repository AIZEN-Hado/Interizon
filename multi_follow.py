from multistep import trial
import json
if __name__=='__main__':
    for seed in range(1401,1421):
        for kind in ('instant','delayed','coupled','interaction'):
            for row in trial(seed,kind,follow=True):print(json.dumps(row),flush=True)
