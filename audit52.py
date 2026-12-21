import json,sys
from replay48 import run,SUFFIX
from pairs49 import trial
from shift50 import POS,NEG
from language51 import measure
if __name__=='__main__':
    print(json.dumps(dict(replay=run('admit',SUFFIX),transfer=trial(POS,NEG,'admit'),
                          language=measure(sys.argv[1],['admit']))))
