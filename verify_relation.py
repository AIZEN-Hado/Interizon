import json,sys,subprocess
from pathlib import Path
for name in 'relation75 matched76 phrases77 mentions78 shift79 predicate80 pending81'.split():
    result=json.loads(subprocess.check_output([sys.executable,name+'.py']))
    assert result==json.loads(Path(name+'.json').read_text()),name
    print(name,'verified',flush=True)
