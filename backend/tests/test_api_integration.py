import os
import pytest
from fastapi.testclient import TestClient

pytestmark=pytest.mark.skipif(os.getenv('RUN_INTEGRATION')!='1',reason='Dedicated test instance required')

def test_curriculum_api():
    # Only run against the disposable instance specified by the test command.
    assert ':17687' in os.environ['NEO4J_URI'], 'Use the dedicated test container'
    from app.seed import main as seed
    from app.main import app
    seed();seed()
    with TestClient(app) as c:
        assert c.get('/api/ready').status_code==200
        assert c.get('/api/courses').json()['total']==28
        assert c.get('/api/students').json()['total']==8
        assert c.get('/api/students/s1').status_code==200
        def eligible():
            return [x['id'] for x in c.get('/api/students/s1/recommendations').json()['items']]
        # Restore mutable fixture from an earlier interrupted test if necessary.
        c.delete('/api/students/s1/completions/cs001')
        try:
            assert eligible()==['cs004','cs001','cs002','cs003','cs005','cs028']
            assert c.put('/api/students/s1/interests',json={'topics':[]}).status_code==200
            assert len(eligible())==6
            assert eligible()==['cs001','cs002','cs003','cs004','cs005','cs028']
            assert c.get('/api/students/s2/plan/cs001').json()['steps']==[]
            assert c.put('/api/students/s1/completions/cs001',json={}).status_code==200
            assert 'cs006' in eligible() and 'cs007' not in eligible()
            assert c.put('/api/students/s1/completions/cs002',json={}).status_code==200
            assert 'cs007' in eligible()
            g=c.get('/api/students/s1/prerequisites/cs019').json()
            assert set(g['missing'])=={'cs003','cs007','cs008','cs010','cs013'}
            assert g['direct']==['cs010','cs013'] or set(g['direct'])=={'cs010','cs013'}
            p=c.get('/api/students/s1/plan/cs019').json()['steps']
            ids=[x['id'] for x in p]
            assert len(ids)==len(set(ids)) and ids[-1]=='cs019'
            assert ids.index('cs007')<ids.index('cs010')<ids.index('cs019')
            assert c.put('/api/prerequisites/cs001/cs001').status_code==409
            assert c.put('/api/prerequisites/cs019/cs001').status_code==409
            assert c.put('/api/students/s1/completions/cs019',json={}).status_code==409
            assert c.get('/api/students/s1/prerequisites/cs019?limit=1').json()['truncated']
        finally:
            c.delete('/api/students/s1/completions/cs002')
            c.delete('/api/students/s1/completions/cs001')
            c.put('/api/students/s1/interests',json={'topics':['artificial intelligence']})
