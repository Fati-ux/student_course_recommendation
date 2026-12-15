"""Isolated fixture nodes. Run only with RUN_INTEGRATION=1 against a test instance."""
import os
import uuid
import pytest
from app.db import driver, session

pytestmark=pytest.mark.skipif(os.getenv('RUN_INTEGRATION')!='1',reason='Set RUN_INTEGRATION=1 with dedicated Neo4j test instance')

def test_idempotent_merge_and_prerequisite_query():
    prefix='fixture-'+uuid.uuid4().hex
    with driver() as d, session(d) as s:
        try:
            def seed(tx):
                tx.run('UNWIND $ids AS id MERGE (:Course {id:id, fixture:$prefix})',ids=[prefix+x for x in 'abcd'],prefix=prefix).consume()
                tx.run('MATCH (a:Course {id:$a}),(b:Course {id:$b}),(c:Course {id:$c}),(d:Course {id:$d}) MERGE (a)-[:PREREQUISITE_FOR]->(b) MERGE (a)-[:PREREQUISITE_FOR]->(c) MERGE (b)-[:PREREQUISITE_FOR]->(d) MERGE (c)-[:PREREQUISITE_FOR]->(d)',**{x:prefix+x for x in 'abcd'}).consume()
            s.execute_write(seed);s.execute_write(seed)
            assert s.run('MATCH (c:Course {fixture:$p}) RETURN count(c) AS n',p=prefix).single()['n']==4
            assert s.run('MATCH (:Course {fixture:$p})-[r:PREREQUISITE_FOR]->() RETURN count(r) AS n',p=prefix).single()['n']==4
            result=s.run('MATCH (p:Course)-[:PREREQUISITE_FOR*1..12]->(:Course {id:$d}) RETURN collect(DISTINCT p.id) AS ids',d=prefix+'d').single()['ids']
            assert set(result)=={prefix+x for x in 'abc'}
        finally:
            s.run('MATCH (n {fixture:$p}) DETACH DELETE n',p=prefix).consume()
