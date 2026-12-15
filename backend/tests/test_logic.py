import pytest
from app.logic import closure, plan, recommend

# a -> b, a -> c, b+c -> d, d -> e. Shared foundation a.
P={'a':[],'b':['a'],'c':['a'],'d':['b','c'],'e':['d']}
C=[{'id':n,'code':n.upper(),'topics':['databases'] if n in 'bc' else []} for n in P]

def test_no_prerequisite_and_completed_exclusion():
    assert [x['id'] for x in recommend(C,P,set(),[])]==['a']
    assert 'a' not in [x['id'] for x in recommend(C,P,{'a'},[])]

def test_two_mandatory_and_indirect():
    assert 'd' not in [x['id'] for x in recommend(C,P,{'a','b'},[])]
    assert closure('d',P)=={'a','b','c'}
    assert 'd' not in [x['id'] for x in recommend(C,P,{'b','c'},[])]

def test_shared_order_and_completed_target():
    result=plan('e',P,set())
    assert result==['a','b','c','d','e']
    assert len(result)==len(set(result))
    assert plan('e',P,{'e'})==[]
    assert plan('d',P,{'a'})==['b','c','d']
    assert plan('e',P,{'b','c'})==['a','d','e']

@pytest.mark.parametrize('p',[{'a':['a']},{'a':['b'],'b':['a']}])
def test_cycle(p):
    with pytest.raises(ValueError): closure('a',p)

def test_no_interests_and_deterministic_ties():
    assert [x['id'] for x in recommend(C,P,{'a'},[])]==['b','c']
    assert [x['id'] for x in recommend(list(reversed(C)),P,{'a'},['databases'])]==['b','c']

