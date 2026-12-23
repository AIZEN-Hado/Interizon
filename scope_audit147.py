"""Validate manual audit offsets and independently replay the diagnostic sum."""
import json
from pathlib import Path
import sys
from hashlib import sha256

from numeric127 import amounts
from scopes147 import execute

if __name__=='__main__':
    data={c['question_id']:c for c in json.loads(Path(sys.argv[1]).read_text())}
    original={r['id']:r for r in json.loads(Path('scopes147.json').read_text())}
    audit=json.loads(Path('scope_audit147.json').read_text())
    for ident,entry in audit.items():
        case=data[ident]
        known=original[ident]
        found={}
        for i,span in enumerate(entry['spans']):
            sid,turn,offset=span['ref']
            assert span['ref'] in known['methods']['marked']['refs']
            source=case['haystack_sessions'][case['haystack_session_ids'].index(sid)][turn]
            assert source['role']=='user' and source['has_answer']
            window=' '.join(source['content'].split()[offset:offset+80])
            excerpt=window[span['lo']:span['hi']]
            assert sha256(excerpt.encode()).hexdigest()==span['sha256']
            assert amounts(excerpt)==[span['cents']/100]
            found[i]=span['cents']
        assert (sum(found.values()) if found else None)==entry['visible_subtotal']
        actual=execute(found,entry['scope']=='named_query')
        assert actual==entry['oracle_named_manifest']
        if entry['scope']=='named_query':
            assert actual['value']==known['gold']
    print('Four audit manifests and seven evidence spans verified.')
