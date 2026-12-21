"""Replay the frozen, serial answer and extraction evaluations."""
import json
import os
import subprocess
import sys
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="1"
data=sys.argv[1]
for script,args in (
    ("answers114",["held114.json"]),
    ("parser115",["held115.json"]),
    ("path116",[]),
    ("fork117",[]),
    ("natural118",[data,"gold118.json"]),
    ("clause119",[data,"gold119.json"]),
):
    actual=json.loads(subprocess.check_output([sys.executable,script+".py",*args]))
    assert actual==json.loads(Path(script+".json").read_text()),script
    print(script,"verified",flush=True)
