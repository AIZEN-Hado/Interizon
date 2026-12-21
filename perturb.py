import json
from bilateral import bilateral,preference,gate,licensed,audit
UNSEEN=['I {} — only joking around','I {}, she insisted',
        'My brother assumes I {}','I {} was the line in the script',
        'I {} — scratch that','I {} is what my sister always tells people',
        'They mistakenly believe I {}','I {} in the story I am writing']
def test_scope():
    return {f.__name__:audit(f,UNSEEN) for f in [preference,gate,licensed,bilateral]}
if __name__=='__main__':print(json.dumps(test_scope()))
