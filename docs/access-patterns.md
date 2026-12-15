# Access patterns and modeling rationale

## Reads

1. List students and load one history with interests.
2. Search course title/code; filter department/topic; inspect skills.
3. Find every ancestor of a course using incoming prerequisites.
4. Exclude completed courses and reject candidates with any missing ancestor.
5. Rank remaining candidates by distinct interest/topic intersection.
6. Compute the missing prerequisite sequence for a target.
7. Retrieve a bounded visualization with relationship labels and counts.

## Writes

1. Idempotent synthetic seed through MERGE.
2. Replace one student's interests transactionally.
3. Add a passed course only after its prerequisite closure is passed.
4. Remove a completion only if no passed dependent relies on it.
5. Add a prerequisite only if it preserves a DAG and valid histories.

## Schema and indexes

Stable IDs have uniqueness constraints, which supply backing lookup indexes. This makes profile and endpoint identity lookups efficient and prevents duplicate seed entities. Additional property indexes are intentionally omitted: 28 courses do not justify their write and storage costs. Case-insensitive substring search scans the small bounded curriculum; a large catalogue would need a deliberately designed search index and database pagination.

Relationships fit this workload because prerequisite chains and shared foundations are explicit adjacent entities. Multi-hop traversal expresses dependency closure naturally. The prototype fetches the small scoped curriculum into Python and calculates DAG closures there; the runnable Cypher examples also demonstrate server traversal. A graph model does not establish performance superiority over SQL. A fair comparison needs matched datasets, indexes, hardware, workloads and explain plans.

Indexes accelerate reads at the cost of maintenance on every relevant write. More relationships also require write maintenance and integrity checks. High-degree nodes expand traversal frontiers; unbounded paths can explode, especially in cyclic graphs. Visualization uses a depth limit of 8 (maximum 12), 100 prerequisite nodes, and 150 overview nodes/400 edges, with explicit truncation. Full eligibility must never be inferred from a truncated graph. Full snapshot calculations are appropriate only for this prototype's small curated dataset; admission limits and scalable query design are needed before accepting a large catalogue.
