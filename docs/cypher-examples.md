# Runnable Cypher examples

Run individually in Neo4j Browser after seeding. Parameters use Browser syntax. Prerequisites always point from foundation to dependent.

```cypher
:param sid => 's1';
:param cid => 'cs019';
```

1. List synthetic courses.
```cypher
MATCH (c:Course {dataset:'curriculum'}) RETURN c.code,c.title ORDER BY c.code LIMIT 100;
```
2. Student history.
```cypher
MATCH (:Student {id:$sid})-[r:COMPLETED]->(c:Course) RETURN c.code,c.title,r.grade,r.completedAt;
```
3. Student interests.
```cypher
MATCH (:Student {id:$sid})-[:INTERESTED_IN]->(t:Topic) RETURN t.name;
```
4. Direct prerequisites.
```cypher
MATCH (p:Course)-[:PREREQUISITE_FOR]->(:Course {id:$cid}) RETURN p.code,p.title;
```
5. Transitive prerequisites, bounded to 12 hops (the synthetic DAG is shallower).
```cypher
MATCH (p:Course)-[:PREREQUISITE_FOR*1..12]->(:Course {id:$cid}) RETURN DISTINCT p.code,p.title;
```
6. Missing prerequisites.
```cypher
MATCH (s:Student {id:$sid}), (p:Course)-[:PREREQUISITE_FOR*1..12]->(:Course {id:$cid})
WHERE NOT EXISTS { MATCH (s)-[:COMPLETED]->(p) }
RETURN DISTINCT p.code,p.title ORDER BY p.code;
```
7. Eligible courses, including foundations.
```cypher
MATCH (s:Student {id:$sid}), (c:Course {dataset:'curriculum'})
WHERE NOT EXISTS { MATCH (s)-[:COMPLETED]->(c) }
AND NOT EXISTS {
  MATCH (p:Course)-[:PREREQUISITE_FOR*1..12]->(c)
  WHERE NOT EXISTS { MATCH (s)-[:COMPLETED]->(p) }
}
RETURN c.code,c.title ORDER BY c.code;
```
8. Ranked recommendations (bounded closure is complete for the synthetic DAG).
```cypher
MATCH (s:Student {id:$sid}), (c:Course {dataset:'curriculum'})
WHERE NOT EXISTS { MATCH (s)-[:COMPLETED]->(c) }
AND NOT EXISTS { MATCH (p:Course)-[:PREREQUISITE_FOR*1..12]->(c) WHERE NOT EXISTS { MATCH (s)-[:COMPLETED]->(p) } }
OPTIONAL MATCH (s)-[:INTERESTED_IN]->(t:Topic)<-[:COVERS]-(c)
RETURN c.code,c.title,count(DISTINCT t) AS score,collect(DISTINCT t.name) AS matches
ORDER BY score DESC,c.code;
```
9. Department filter.
```cypher
MATCH (c:Course)-[:BELONGS_TO]->(:Department {id:'dept-cs'}) RETURN c.code,c.title ORDER BY c.code LIMIT 100;
```
10. Topic filter and skills.
```cypher
MATCH (c:Course)-[:COVERS]->(:Topic {name:'databases'})
OPTIONAL MATCH (c)-[:TEACHES]->(s:Skill)
RETURN c.code,c.title,collect(s.name) AS skills;
```
11. Detect a cycle (no rows expected).
```cypher
MATCH p=(c:Course {dataset:'curriculum'})-[:PREREQUISITE_FOR*1..12]->(c) RETURN p LIMIT 1;
```
12. Relationship counts.
```cypher
MATCH (a {dataset:'curriculum'})-[r]->(b {dataset:'curriculum'}) RETURN type(r),count(r) ORDER BY type(r);
```
13. Uniqueness constraint (idempotent).
```cypher
CREATE CONSTRAINT course_id IF NOT EXISTS FOR (c:Course) REQUIRE c.id IS UNIQUE;
```

Writes to histories/prerequisites should go through validated application transactions. Raw Cypher can bypass integrity checks; no arbitrary-query HTTP endpoint exists.
