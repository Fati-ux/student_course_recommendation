# Limitations

This is a local academic prototype, not an institutional registration system. Student selection is not authentication. There are no user accounts, authorization roles, audit history or production deployment controls. Keep all services bound to localhost. Database backups and real student privacy policies are outside the demo.

Recommendations are rule-based topic overlap. They do not predict success, infer ability or use a trained model. All COMPLETED relationships signify passing grades. Alternative prerequisites, concurrent enrollment, transfer equivalences, retakes, grade thresholds and credit limits are excluded.

Plans are prerequisite sequences, not timetables. Semester availability, workload and scheduling are not calculated. Shared foundations appear once. Course semester metadata is descriptive only.

The curated synthetic curriculum is small and read as a snapshot per transaction. Catalogue pagination bounds responses, not internal snapshot cost. Snapshot reads reject more than 200 courses with a useful error before dependency traversal. Large graphs need database-side closure queries, caching and load testing. The graph view is bounded and reports truncation. External Neo4j changes can bypass application DAG and history validation. Application writes use managed transactions and shared locks; seed is an explicit maintenance operation, intended before concurrent demonstration editing.

The seed preserves existing entities but can restore seed relationships removed during a demo. Its fixed application IDs reserve a namespace in the target database. Use an empty dedicated project database or inspect possible ID conflicts first; never seed an unrelated production database. No comparative SQL performance claim is made.
