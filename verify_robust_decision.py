"""Reproduce frozen CPU controller simulations in sequence."""
import json
import os
import subprocess
import sys
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="1"

for name in ("decision97","robust98","matched99","frontier100","calibrate101",
             "delayed102","sentinel103","hidden104"):
    actual=json.loads(subprocess.check_output([sys.executable,name+".py"]))
    expected=json.loads(Path(name+".json").read_text())
    assert actual==expected,name
    print(name,"verified",flush=True)
