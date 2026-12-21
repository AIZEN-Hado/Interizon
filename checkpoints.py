"""Preference-only checkpoint export for a single-writer Ledger."""
import json
import struct
from pathlib import Path
import numpy as np
from adaptive import Archive,restore

class Checkpoints:
    def __init__(self,actors,depth):
        self.actors=tuple(actors)
        if len(set(self.actors))!=len(self.actors): raise ValueError("duplicate actor")
        self.depth=depth
        self.clock=[]
        self.archive=Archive((len(actors),1<<depth),"hybrid")

    def capture(self,ledger):
        if ledger.depth!=self.depth: raise ValueError("incompatible vocabulary")
        cutoff=ledger.db.execute("SELECT coalesce(max(id),0) FROM log").fetchone()[0]
        if self.clock and cutoff<self.clock[-1]: raise ValueError("journal moved backward")
        a=np.array([[ledger.query_memory(("pref",name,f"x{j}"))[0]
                     for j in range(1<<self.depth)] for name in self.actors],dtype=np.uint8)
        self.archive.append(a)
        self.clock.append(cutoff)

    def save(self,path):
        path=Path(path)
        meta=json.dumps(dict(actors=self.actors,depth=self.depth,clock=self.clock)).encode()
        temp=path.with_name(path.name+".tmp")
        temp.write_bytes(struct.pack("<I",len(meta))+meta+self.archive.data)
        temp.replace(path)

def read_checkpoints(path):
    buf=Path(path).read_bytes()
    n=struct.unpack_from("<I",buf)[0]
    meta=json.loads(buf[4:4+n])
    for stamp,a in zip(meta["clock"],restore(buf[4+n:]),strict=True):
        if a.shape!=(len(meta["actors"]),1<<meta["depth"]):
            raise ValueError("schema mismatch")
        yield stamp,dict(zip(meta["actors"],a,strict=True))
