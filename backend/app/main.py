from contextlib import asynccontextmanager
from typing import Any
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from neo4j.exceptions import Neo4jError, DriverError
import os
from app.db import driver, session, snapshot, student
from app.logic import closure, plan, recommend
from app.models import StudentProfile, StudentsPage, CoursesPage, CourseDetail, RecommendationsPage, LearningPlan, PrerequisiteGraph, Overview
from datetime import date

@asynccontextmanager
async def lifespan(app):
    app.state.driver = driver()
    yield
    app.state.driver.close()

app = FastAPI(title='Course Compass', lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=os.getenv('CORS_ORIGINS','http://localhost:5173,http://localhost:8080').split(','), allow_methods=['GET','PUT','DELETE'], allow_headers=['Content-Type'])

from fastapi.responses import JSONResponse
@app.exception_handler(Neo4jError)
@app.exception_handler(DriverError)
async def database_error(request, exc):
    return JSONResponse(status_code=503, content={'detail':'Database unavailable. Check Neo4j readiness and server credentials.'})

def read(fn):
    with session(app.state.driver) as s:
        try:
            return s.execute_read(fn)
        except LookupError as e:
            raise HTTPException(404,str(e))
        except ValueError as e:
            raise HTTPException(409,str(e))

def write(fn):
    def locked(tx):
        tx.run("MERGE (l:GraphLock {id:'curriculum'}) SET l.version=coalesce(l.version,0)+1").consume()
        return fn(tx)
    with session(app.state.driver) as s:
        try:
            return s.execute_write(locked)
        except LookupError as e:
            raise HTTPException(404,str(e))
        except ValueError as e:
            raise HTTPException(409,str(e))

class Health(BaseModel):
    status: str

class Items(BaseModel):
    items: list[dict[str, Any]]
    total: int

class Interests(BaseModel):
    topics: list[str] = Field(max_length=20)

class Completion(BaseModel):
    grade: str = Field(default='A',pattern=r'^(A|B|C|D|Pass)$')
    completedAt: date = Field(default_factory=date.today)

@app.get('/api/health',response_model=Health)
def health():
    return {'status':'alive'}

@app.get('/api/ready',response_model=Health)
def ready():
    read(lambda tx: tx.run('RETURN 1').single())
    return {'status':'connected'}

@app.get('/api/students',response_model=StudentsPage)
def students(offset: int=Query(0,ge=0),limit: int=Query(50,ge=1,le=100)):
    return read(lambda tx: {'items':[r['s'] for r in tx.run("MATCH (s:Student {dataset:'curriculum'}) RETURN s{.*} AS s ORDER BY s.name SKIP $offset LIMIT $limit",offset=offset,limit=limit)],'total':tx.run("MATCH (s:Student {dataset:'curriculum'}) RETURN count(s) AS n").single()['n']})

@app.get('/api/students/{sid}',response_model=StudentProfile)
def profile(sid:str):
    return read(lambda tx: student(tx,sid))

@app.get('/api/courses',response_model=CoursesPage)
def courses(q:str=Query('',max_length=100),department:str='',topic:str='',offset:int=Query(0,ge=0),limit:int=Query(50,ge=1,le=100)):
    def run(tx):
        data,_,_=snapshot(tx)
        data=[c for c in data if q.lower() in (c['code']+' '+c['title']).lower() and (not department or department==c['department']) and (not topic or topic in c['topics'])]
        return {'items':data[offset:offset+limit],'total':len(data)}
    return read(run)

@app.get('/api/courses/{cid}',response_model=CourseDetail)
def course(cid:str):
    def run(tx):
        cs,parents,_=snapshot(tx)
        c=next((c for c in cs if c['id']==cid),None)
        if not c: raise LookupError('Course not found')
        return dict(c,prerequisites=parents[cid])
    return read(run)

@app.get('/api/students/{sid}/recommendations',response_model=RecommendationsPage)
@app.get('/api/students/{sid}/eligible',response_model=RecommendationsPage)
def recommendations(sid:str,offset:int=Query(0,ge=0),limit:int=Query(50,ge=1,le=100)):
    def run(tx):
        s=student(tx,sid); cs,p,_=snapshot(tx)
        rows=recommend(cs,p,set(s['completed']),s['interests'])
        return {'items':rows[offset:offset+limit],'total':len(rows)}
    return read(run)

@app.get('/api/students/{sid}/prerequisites/{cid}',response_model=PrerequisiteGraph)
def prerequisites(sid:str,cid:str,max_depth:int=Query(8,ge=1,le=12),limit:int=Query(80,ge=1,le=100)):
    def run(tx):
        s=student(tx,sid); cs,p,edges=snapshot(tx); byid={c['id']:c for c in cs}
        if cid not in byid: raise LookupError('Course not found')
        all_ids=closure(cid,p); completed=set(s['completed'])
        visited={cid}; frontier={cid}
        for _ in range(max_depth):
            frontier={a for n in frontier for a in p[n]}-visited
            visited |= frontier
        ids=[cid]+sorted(visited-{cid}); ids=ids[:limit]; visible=set(ids)
        return {'direct':p[cid],'missing':sorted(all_ids-completed),'total_prerequisites':len(all_ids), 'truncated':len(visible)<len(all_ids)+1,
            'nodes':[dict(byid[n],status='target' if n==cid else 'completed' if n in completed else 'missing',direct=n in p[cid]) for n in ids],
            'edges':[e for e in edges if e['source'] in visible and e['target'] in visible]}
    return read(run)

@app.get('/api/students/{sid}/plan/{cid}',response_model=LearningPlan)
def learning_plan(sid:str,cid:str):
    def run(tx):
        s=student(tx,sid); cs,p,_=snapshot(tx); byid={c['id']:c for c in cs}
        if cid not in byid: raise LookupError('Course not found')
        ordered=plan(cid,p,set(s['completed']))
        required=closure(cid,p)|{cid}
        return {'steps':[dict(byid[n],shared=sum(n in p[v] for v in required)>1) for n in ordered], 'message':'Target already completed.' if not ordered else 'Prerequisite sequence; availability, workload and semester scheduling are not modeled.'}
    return read(run)

@app.put('/api/students/{sid}/interests',response_model=Health)
def interests(sid:str,body:Interests):
    def run(tx):
        student(tx,sid)
        known={r['name'] for r in tx.run("MATCH (t:Topic {dataset:'curriculum'}) RETURN t.name AS name")}
        if set(body.topics)-known: raise ValueError('Unknown topic')
        tx.run('MATCH (s:Student {id:$sid}) SET s._lock=coalesce(s._lock,0)+1',sid=sid).consume()
        tx.run('MATCH (s:Student {id:$sid})-[r:INTERESTED_IN]->() DELETE r',sid=sid).consume()
        tx.run('MATCH (s:Student {id:$sid}) UNWIND $topics AS name MATCH (t:Topic {name:name}) MERGE (s)-[:INTERESTED_IN]->(t)',sid=sid,topics=body.topics).consume()
        return {'status':'updated'}
    return write(run)

@app.put('/api/students/{sid}/completions/{cid}',response_model=Health)
def complete(sid:str,cid:str,body:Completion):
    def run(tx):
        tx.run('MATCH (s:Student {id:$sid}) SET s._lock=coalesce(s._lock,0)+1',sid=sid).consume()
        s=student(tx,sid); cs,p,_=snapshot(tx)
        if cid not in p: raise LookupError('Course not found')
        if closure(cid,p)-set(s['completed']): raise ValueError('Complete all prerequisites first')
        tx.run('MATCH (s:Student {id:$sid}),(c:Course {id:$cid}) MERGE (s)-[r:COMPLETED]->(c) SET r.grade=$grade,r.completedAt=$date',sid=sid,cid=cid,grade=body.grade,date=body.completedAt.isoformat()).consume()
        return {'status':'updated'}
    return write(run)

@app.delete('/api/students/{sid}/completions/{cid}',response_model=Health)
def remove_completion(sid:str,cid:str):
    def run(tx):
        tx.run('MATCH (s:Student {id:$sid}) SET s._lock=coalesce(s._lock,0)+1',sid=sid).consume()
        s=student(tx,sid); _,p,_=snapshot(tx)
        if any(cid in closure(c,p) for c in s['completed'] if c!=cid): raise ValueError('Remove dependent completions first')
        tx.run('MATCH (:Student {id:$sid})-[r:COMPLETED]->(:Course {id:$cid}) DELETE r',sid=sid,cid=cid).consume()
        return {'status':'updated'}
    return write(run)

@app.put('/api/prerequisites/{source}/{target}',response_model=Health)
def add_prerequisite(source:str,target:str):
    def run(tx):
        tx.run("MERGE (l:GraphLock {id:'curriculum'}) SET l.version=coalesce(l.version,0)+1").consume()
        _,p,_=snapshot(tx)
        if source not in p or target not in p: raise LookupError('Course not found')
        if source==target or target in closure(source,p): raise ValueError('Self-prerequisites and cycles are forbidden')
        p[target]=list(set(p[target]+[source]))
        for r in tx.run("MATCH (s:Student {dataset:'curriculum'}) RETURN s.id AS id"):
            s=student(tx,r['id'])
            if any(closure(c,p)-set(s['completed']) for c in s['completed']): raise ValueError('Change invalidates an existing completion history')
        tx.run('MATCH (a:Course {id:$a}),(b:Course {id:$b}) MERGE (a)-[:PREREQUISITE_FOR]->(b)',a=source,b=target).consume()
        return {'status':'updated'}
    return write(run)

@app.get('/api/graph',response_model=Overview)
def graph(kind:str=Query('all',pattern='^(all|Student|Course|Department|Topic|Skill)$'),limit:int=Query(100,ge=1,le=150)):
    def run(tx):
        nodes=[r['n'] for r in tx.run("MATCH (n) WHERE n.dataset='curriculum' AND ($kind='all' OR $kind IN labels(n)) RETURN n{.*,kind:labels(n)[0]} AS n ORDER BY n.id LIMIT $limit",kind=kind,limit=limit)]
        ids=[n['id'] for n in nodes]
        edges=[r.data() for r in tx.run('MATCH (a)-[r]->(b) WHERE a.id IN $ids AND b.id IN $ids RETURN a.id AS source,b.id AS target,type(r) AS label LIMIT 401',ids=ids)]
        total=tx.run("MATCH (n) WHERE n.dataset='curriculum' AND ($kind='all' OR $kind IN labels(n)) RETURN count(n) AS n",kind=kind).single()['n']
        rels=tx.run("MATCH (a)-[r]->(b) WHERE a.dataset='curriculum' AND b.dataset='curriculum' RETURN count(r) AS n").single()['n']
        return {'nodes':nodes,'edges':edges[:400],'node_count':total,'relationship_count':rels,'truncated':total>len(nodes) or len(edges)>400}
    return read(run)
