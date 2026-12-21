from mask_path import recover,run
from functools import partial
if __name__=='__main__':
    run(6301,40,{name+str(g):partial(recover,margin=g,entry=e,stay=s)
                 for name,e,s in [('old',2.55,.45),('low',2.4,.1)] for g in (0,.6)})
