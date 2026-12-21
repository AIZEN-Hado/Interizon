from shared_check import experiment,json
if __name__=='__main__':
    for seed in range(5501,5531):
        for kind in ('shared','clean'):
            for row in experiment(seed,kind,('raw','expanded','strict')):
                print(json.dumps(row),flush=True)
