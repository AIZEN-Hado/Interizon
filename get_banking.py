"""Optional public corpus download. No credentials needed."""
from urllib.request import urlopen
from pathlib import Path
import sys
from language import read,HASHES
import hashlib
if __name__=="__main__":
    folder=Path(sys.argv[1])
    folder.mkdir(parents=True,exist_ok=True)
    for split,digest in HASHES.items():
        p=folder/(split+'.csv')
        if not p.exists():
            url='https://raw.githubusercontent.com/PolyAI-LDN/task-specific-datasets/master/banking_data/'+p.name
            with urlopen(url,timeout=45) as response:
                data=response.read()
            if hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=digest:
                raise ValueError("Source differs from the evaluated version")
            with p.open('xb') as f: f.write(data)
        print(split,len(read(folder,split)))
