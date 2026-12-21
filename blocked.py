from select_effect import Selector,controls,methods,run
class Blocked(Selector):
    def learn(self,trace):
        width=len(trace)//4
        def loss(item):
            _,m=item
            errors=0
            for i in range(0,len(trace),width):
                m.learn(trace[:i]+trace[i+width:])
                errors+=sum(m(s,p,a)!=y for s,p,a,y in trace[i:i+width])
            return errors
        self.family,self.model=min(controls()[1:],key=loss)
        self.model.learn(trace)
def candidates():
    return methods()+[('blocked',Blocked())]
if __name__=='__main__':
    for kind in ('majority','triple'):
        run('blocked_'+kind+'.jsonl',2401,kind,160,candidates)
