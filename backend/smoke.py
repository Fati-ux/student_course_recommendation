"""Run against the live project API. Reverts the single demo completion it adds."""
import httpx

with httpx.Client(base_url='http://127.0.0.1:18000/api',timeout=30) as client:
    def get(path):
        r=client.get(path);r.raise_for_status();return r.json()
    assert get('/ready')['status']=='connected'
    assert len(get('/students')['items'])==8
    assert get('/courses')['total']==28
    s=get('/students/s1')
    before={c['id'] for c in get('/students/s1/recommendations')['items']}
    assert 'cs001' in before
    graph=get('/students/s1/prerequisites/cs019')
    assert set(graph['direct'])=={'cs010','cs013'}
    assert set(graph['missing'])=={'cs001','cs002','cs003','cs007','cs008','cs010','cs013'}-set(s['completed'])
    plan=get('/students/s1/plan/cs019')['steps']
    ids=[c['id'] for c in plan]
    assert len(ids)==len(set(ids)) and ids[-1]=='cs019'
    assert client.put('/prerequisites/cs001/cs001').status_code==409
    assert client.put('/prerequisites/cs019/cs001').status_code==409
    assert client.put('/students/s1/completions/cs019',json={}).status_code==409
    if 'cs001' not in s['completed']:
        try:
            client.put('/students/s1/completions/cs001',json={}).raise_for_status()
            after={c['id'] for c in get('/students/s1/recommendations')['items']}
            assert 'cs006' in after and 'cs001' not in after and 'cs007' not in after
        finally:
            client.delete('/students/s1/completions/cs001').raise_for_status()
    assert get('/graph')['node_count']>60
    assert get('/students/s1/prerequisites/cs019?max_depth=1&limit=2')['truncated']
    print('PASS: readiness, seed counts, recommendations, missing closure, plan, invalid writes, completion-driven eligibility, graph bounds. Demo change reverted.')
