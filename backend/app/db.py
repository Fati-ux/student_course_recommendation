import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv('../.env')
load_dotenv('.env')

def driver():
    return GraphDatabase.driver(os.getenv('NEO4J_URI', 'bolt://localhost:7687'),
        auth=(os.getenv('NEO4J_USER', 'neo4j'), os.environ['NEO4J_PASSWORD']), connection_timeout=5)

def session(d):
    return d.session(database=os.getenv('NEO4J_DATABASE', 'neo4j'))

def snapshot(tx):
    courses = tx.run('''MATCH (c:Course) WHERE c.dataset = 'curriculum'
        OPTIONAL MATCH (c)-[:COVERS]->(t:Topic)
        WITH c, collect(DISTINCT t.name) AS topics
        OPTIONAL MATCH (c)-[:TEACHES]->(s:Skill)
        WITH c, topics, collect(DISTINCT s.name) AS skills
        OPTIONAL MATCH (c)-[:BELONGS_TO]->(d:Department)
        RETURN c{.*, topics:topics, skills:skills, department:d.name} AS course ORDER BY c.code LIMIT 201''')
    courses = [r['course'] for r in courses]
    if len(courses)>200:
        raise ValueError('Prototype curriculum limit exceeded (200 courses); reduce dataset before traversal')
    edges = [r.data() for r in tx.run("MATCH (a:Course)-[:PREREQUISITE_FOR]->(b:Course) WHERE a.dataset='curriculum' AND b.dataset='curriculum' RETURN a.id AS source,b.id AS target")]
    parents = {c['id']: [] for c in courses}
    for e in edges:
        parents[e['target']].append(e['source'])
    return courses, parents, edges

def student(tx, sid):
    r = tx.run('''MATCH (s:Student {id:$id, dataset:'curriculum'})
        OPTIONAL MATCH (s)-[:COMPLETED]->(c:Course)
        WITH s,collect(c.id) AS completed
        OPTIONAL MATCH (s)-[:INTERESTED_IN]->(t:Topic)
        WITH s,completed,collect(t.name) AS interests
        RETURN s{.id,.name,.year,completed:completed,interests:interests} AS student''', id=sid).single()
    if not r:
        raise LookupError('Student not found')
    return r['student']
