import json
import statistics
from time import perf_counter
from app.db import driver, session

workload={
 'catalogue':"MATCH (c:Course {dataset:'curriculum'}) RETURN c.id ORDER BY c.id LIMIT 100",
 'prerequisite_closure':"MATCH (p:Course)-[:PREREQUISITE_FOR*1..12]->(:Course {id:'cs027'}) RETURN DISTINCT p.id",
 'student_history':"MATCH (:Student {id:'s2'})-[:COMPLETED]->(c) RETURN c.id"}
with driver() as d, session(d) as s:
    counts=s.run("MATCH (n {dataset:'curriculum'}) RETURN count(n) AS nodes").single().data()
    output={'dataset':counts,'runs':30,'warmups':3,'units':'milliseconds','workloads':{}}
    for name,q in workload.items():
        for _ in range(3): list(s.run(q))
        times=[]
        for _ in range(30):
            start=perf_counter();list(s.run(q));times.append((perf_counter()-start)*1000)
        output['workloads'][name]={'mean':statistics.mean(times),'median':statistics.median(times),'min':min(times),'max':max(times)}
    print(json.dumps(output,indent=2))
