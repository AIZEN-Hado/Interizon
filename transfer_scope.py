from licensed import *
from scope import INVALID
SUFFIX=['I {}, or so she believes','I {}, according to Max',
        'I {} — just kidding','I {} was the example sentence',
        'I {}, he wrote','I {}, she guessed']
if __name__=='__main__':
    print(json.dumps(dict(replay={f.__name__:audit(f,SUFFIX) for f in (preference,gate,licensed)},
                          sentence=compare(sys.argv[1],600,'transfer_gold.json'))))
