import json,sys
from replay48 import run,SUFFIX
from pairs49 import trial
from shift50 import POS,NEG
from language51 import measure
if __name__=='__main__':
    from role53 import bench
    print(json.dumps(dict(roles=bench('intersect'),replay=run('intersect',SUFFIX),transfer=trial(POS,NEG,'intersect'),
                          language=measure(sys.argv[1],['intersect']))))
