"""Synthetic curriculum. MERGE only; never clears the database."""
from app.db import driver, session, snapshot, student
from app.logic import closure

TITLES = [
('Introductory Programming','programming',[]),
('Discrete Mathematics','programming',[]),
('Computer Fundamentals','networking',[]),
('Calculus','artificial intelligence',[]),
('Technical Communication','software engineering',[]),
('Object Oriented Programming','programming',[1]),
('Data Structures','programming',[1,2]),
('Computer Architecture','networking',[3]),
('Probability and Statistics','artificial intelligence',[4]),
('Database Systems','databases',[7]),
('Algorithms','programming',[7,2]),
('Operating Systems','networking',[7,8]),
('Computer Networks','networking',[8]),
('Software Engineering','software engineering',[6,7]),
('Web Development','programming',[6,10]),
('Information Security','cybersecurity',[12,13]),
('Artificial Intelligence','artificial intelligence',[11,9]),
('Machine Learning','artificial intelligence',[17]),
('NoSQL Databases','databases',[10,13]),
('Distributed Systems','networking',[12,13]),
('Software Project Management','software engineering',[14,5]),
('Secure Software Development','cybersecurity',[14,16]),
('Data Engineering','databases',[19,20]),
('Natural Language Processing','artificial intelligence',[18]),
('Cloud Computing','networking',[20]),
('Graph Databases','databases',[19]),
('Capstone Project','software engineering',[21,19]),
('Ethics in Computing','software engineering',[])]

def cid(n):
    return f'cs{n:03}'

def seed(tx):
    tx.run("MERGE (l:GraphLock {id:'curriculum'}) SET l.version=coalesce(l.version,0)+1").consume()
    reserved=[cid(i) for i in range(1,29)]+[f's{i}' for i in range(1,9)]+['dept-cs']+[t[1] for t in TITLES]+[t[0]+' practice' for t in TITLES]
    conflict=tx.run("MATCH (n) WHERE n.id IN $ids AND coalesce(n.dataset,'') <> 'curriculum' RETURN count(n) AS n",ids=reserved).single()['n']
    if conflict:
        raise ValueError('Reserved seed IDs conflict with existing data. Use a dedicated project database.')
    tx.run("MERGE (d:Department {id:'dept-cs'}) SET d.name='Computer Science', d.dataset='curriculum'").consume()
    for i, (title, topic, prerequisites) in enumerate(TITLES, 1):
        tx.run('''MERGE (c:Course {id:$id}) SET c += $props
            MERGE (t:Topic {id:$topic}) SET t.name=$topic,t.dataset='curriculum'
            MERGE (k:Skill {id:$skill}) SET k.name=$skill,k.dataset='curriculum'
            WITH c,t,k MATCH (d:Department {id:'dept-cs'})
            MERGE (c)-[:BELONGS_TO]->(d) MERGE (c)-[:COVERS]->(t) MERGE (c)-[:TEACHES]->(k)''',
            id=cid(i), props=dict(code=f'CS{i:03}', title=title, description=f'Synthetic course exploring foundational concepts and practical applications of {title.lower()}.', credits=3, semester=(i-1)//4+1,dataset='curriculum'), topic=topic,skill=title+' practice').consume()
    for i, (_, _, prerequisites) in enumerate(TITLES,1):
        for p in prerequisites:
            tx.run('MATCH (a:Course {id:$a}),(b:Course {id:$b}) MERGE (a)-[:PREREQUISITE_FOR]->(b)',a=cid(p),b=cid(i)).consume()
    histories = [[],[1,2,3,4,5,6,7,8,9,10],[1,2],[1,2,3,6,7,8,13],[1,2,3,4,7,8,9,10,11,12,13,17],[1],[1,2,6,7,14],[1,2,3,7,8,10,12,13,19,20]]
    for i,(name,history) in enumerate(zip(['Abebe','Sara','Dawit','Hana','Liya','Samuel','Meron','Yonas'],histories),1):
        tx.run("MERGE (s:Student {id:$id}) ON CREATE SET s.name=$name,s.year=$year,s.dataset='curriculum'",id=f's{i}',name=name,year=min(4,1+len(history)//4)).consume()
        for n in history:
            tx.run("MATCH (s:Student {id:$id}),(c:Course {id:$c}) MERGE (s)-[r:COMPLETED]->(c) ON CREATE SET r.grade='A',r.completedAt='2026-06-01'",id=f's{i}',c=cid(n)).consume()
        tx.run("MATCH (s:Student {id:$id}),(t:Topic {id:$topic}) MERGE (s)-[:INTERESTED_IN]->(t)",id=f's{i}',topic=['databases','artificial intelligence','programming','networking'][i%4]).consume()
    _,parents,_=snapshot(tx)
    for course in parents:
        closure(course,parents)
    for i in range(1,9):
        s=student(tx,f's{i}')
        if any(closure(c,parents)-set(s['completed']) for c in s['completed']):
            raise ValueError('Seed would create an inconsistent completion history; transaction rolled back')

def main():
    with driver() as d, session(d) as s:
        for label in ['Student','Course','Department','Topic','Skill','GraphLock']:
            s.run(f'CREATE CONSTRAINT {label.lower()}_id IF NOT EXISTS FOR (n:{label}) REQUIRE n.id IS UNIQUE').consume()
        s.execute_write(seed)
    print('Synthetic curriculum seeded: 28 courses, 8 students. Existing records preserved.')

if __name__ == '__main__':
    main()
