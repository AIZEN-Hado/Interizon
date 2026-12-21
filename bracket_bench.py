import json
from calibration import run
if __name__=="__main__":
    for mode in ("standard","inverted","noisy","stale","transient"):
        for paired in (False,True):
            rows=[run(seed,mode,paired) for seed in range(901,931)]
            print(json.dumps(dict(condition=mode,paired=paired,
                              **{k:sum(r[k] for r in rows) for k in rows[0]})),flush=True)
