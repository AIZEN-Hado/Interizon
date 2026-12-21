from sequence import Conditional,run,controls
class Selector:
    def learn(self,trace):
        split=3*len(trace)//4
        candidates=controls()[1:]
        def loss(item):
            _,m=item
            m.learn(trace[:split])
            return sum(m(s,p,a)!=y for s,p,a,y in trace[split:])
        self.family,self.model=min(candidates,key=loss)
        self.model.learn(trace)
    def __call__(self,*args):
        return self.model(*args)
def methods():
    return controls()[1:]+[('selected',Selector())]
if __name__=='__main__':
    for kind in ('majority','triple'):
        run('selector_'+kind+'.jsonl',2301,kind,160,methods)
