"""Fixed sampling frame on the original three development conversations."""
import re,random
from conversation import corpus
CUE=r'\b(?:love|like|hate|enjoy|prefer|dislike|adore|favorite|favourite|fond|fan|into|stand|avoid|obsessed)\b'
def sample(path,fresh=False):
    result=[]
    for conv in (corpus(path)[3:] if fresh else corpus(path)[:3]):
        for key,turns in conv['conversation'].items():
            if not re.fullmatch(r'session_\d+',key):continue
            for turn in turns:
                for i,s in enumerate(re.split(r'(?<=[.!?])\s+',turn['text'])):
                    if re.search(CUE,s,re.I):
                        result.append((conv['sample_id'],turn['dia_id'],i,turn['speaker'],s))
    random.Random(3500).shuffle(result)
    return result
