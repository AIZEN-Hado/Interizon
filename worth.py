"""Which notes about code are worth keeping when the memory has limited room.

An agent writes notes about functions it worked on. This module watches the project's commits and
says which of those functions are most likely to be edited again, so their notes stay and the rest
move to the archive. Rule (experiment 209, WORTH.md), no training and no imports beyond the standard library:

    worth = edits, each fading by half every 400 commits
            x lines in the function
            x (edits of its file, fading by half every 100 commits) ** 0.3

    w = Worth()
    w.commit({'app/db.py::Pool.get': 41, 'app/db.py::connect': 12})      # item -> lines in it now
    w.commit({'app/db.py::Pool.get': 44}, gone=['app/db.py::connect'])
    w.keep(.10)           # best tenth of the items seen, best first
    w.keep(lines=2000)    # when a note costs as much room as its function has lines, length counts against it:
                          # faded edits x busy file ** 0.3 / lines
"""
import json
import math

class Worth:
    """State grows by one small record per item. Only commits already passed to commit() can matter."""

    def __init__(self,half_life=400,file_half_life=100,warmth=.3,big=50):
        self.half_life,self.file_half_life,self.warmth,self.big=half_life,file_half_life,warmth,big
        self.now=0
        self.items={}      # item -> [faded edits, commit of last edit, lines, still exists]
        self.files={}      # path -> [faded edits, commit of last edit]

    def commit(self,edited,gone=(),moved=()):
        """One commit, in order. edited: {'path::name': lines}; gone: items deleted; moved: [(old path, new path)].

        Commits editing more than `big` items (reformatting, mass renames) update sizes but do not count as interest.
        """
        self.now+=1
        moved=dict(moved)
        if moved:
            self.files.update({moved[p]:v for p,v in [(p,self.files.pop(p)) for p in moved if p in self.files]})
            old={k:self.items.pop(k) for k in [k for k in self.items if k.split('::')[0] in moved]}
            for k,v in old.items():
                path,_,name=k.partition('::');self.items[f'{moved[path]}::{name}']=v
        for k in gone:
            if k in self.items: self.items[k][3]=0
        for k,lines in edited.items():
            if k in self.items: self.items[k][2]=lines
        if len(edited)>self.big: return
        for k,lines in edited.items():
            v=self.items.setdefault(k,[0.,self.now,lines,1])
            v[0]=self._faded(v,self.half_life)+1;v[1]=self.now;v[3]=1
        for path in sorted({k.split('::')[0] for k in edited}):
            v=self.files.setdefault(path,[0.,self.now])
            v[0]=self._faded(v,self.file_half_life)+1;v[1]=self.now

    def _faded(self,v,half_life):
        return v[0]*2**(-(self.now-v[1])/half_life)

    def score(self,item):
        """Log of the worth; higher is better. Raises KeyError for an item never seen."""
        v=self.items[item];f=self.files.get(item.split('::')[0],(0.,0))
        return math.log(self._faded(v,self.half_life)+1e-9)+math.log1p(v[2])+self.warmth*math.log(self._faded(f,self.file_half_life)+.02)

    def keep(self,room=None,lines=None):
        """Items to keep, best first. room: a share (.10) or a number of items (500). lines: total lines instead."""
        live=[k for k,v in self.items.items() if v[3]]
        if (room is None)==(lines is None): raise ValueError('give room or lines, not both')
        if lines is None:
            count=math.ceil(room*len(live)) if isinstance(room,float) else room
            return sorted(live,key=self.score,reverse=True)[:count]
        out=[]
        for k in sorted(live,key=lambda k:self.score(k)-2*math.log1p(self.items[k][2]),reverse=True):   # length is now a cost
            if self.items[k][2]>lines: break
            lines-=self.items[k][2];out.append(k)
        return out

    def dump(self):
        return json.dumps(vars(self))

    @classmethod
    def load(cls,text):
        w=cls();vars(w).update(json.loads(text));return w
