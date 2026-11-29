# Beyond CRUD — learning roadmap

Audience: working backend developers at early SDE-1 and SDE-2 levels in India. Use original explanations in conversational English, familiar production problems, readable animation, practical decisions and active recall. DDIA (second edition) is a learning reference; this independent series is not a reproduction or a guaranteed substitute for the book.

## Curriculum progress

Track each episode from planned through spec validated, rendered, reviewed, approved and published. For every approved episode retain an objective, evidence-backed claim mapping, limitations, a prediction question, and a follow-up exercise. Keep the original book and private drafts out of the public repository.

| ID | Original lesson | Primary concept |
|---|---|---|
| 001 | [Replication lag](../episodes/replication-lag.json) | Freshness and read-your-writes |
| 002 | [Payment idempotency](../episodes/payment-idempotency.json) | Ambiguous failures and safe retries |
| 003 | [Lost updates](../episodes/lost-update.json) | Single-row concurrency and atomic SQL |
| 004 | [Message redelivery](../episodes/message-redelivery.json) | Durable consumer effects and deduplication |

The [sprint roadmap data](roadmap.json) feeds the local tracker. From the repo root run `python curriculum_progress.py` for the current state of all 15 lessons. Use `--json` for a machine-readable report and `--output PATH` if renders live outside `drafts/`.

The tracker checks the spec, layout, passing media report and package hashes. Review, approval and publication require manual records. Records are tied to the exact spec and exported files. A changed spec needs a fresh render, and a materially different package needs a fresh review. Private milestone records are kept in `drafts/curriculum-reviews.json` by default.

## Proposed modules

The following themes are independently designed from the scope of the 14 chapters verified in the supplied second-edition reference. Counts and order remain provisional; use learning outcomes, not chapter counts, to determine completeness.

| Module | Practical learning objectives | Current links | Prerequisites |
|---|---|---|---|
| System choices | Separate transactional and analytical workloads, identify authoritative vs derived data, choose deployment boundaries and justify distribution | Planned | Basic API and SQL knowledge |
| Reliability and performance | Explain tail latency, workload growth, resource saturation, fault tolerance, maintainability and operational constraints | Planned | System choices |
| Data modeling | Compare relationships and document locality, reason about normalization, denormalization, graph queries, event sourcing and read models | Planned | Basic SQL |
| Storage internals | Trace a lookup and write through indexes, B-trees, log-structured storage, compaction and analytical column storage; explain write amplification and search trade-offs | Planned | Data modeling |
| Contracts and change | Safely evolve fields and schemas, distinguish API and event compatibility, explain durable workflow and RPC trade-offs | Planned | System choices |
| Replication | Compare synchronous and asynchronous commits, follow replay and failover, reason about read guarantees, conflict handling and quorum limitations | 001 | Storage fundamentals; HTTP |
| Partitioning | Select a partition key, recognize skew and hot spots, reason about routing, rebalancing and indexes spanning shards | Planned | Data modeling; replication basics |
| Transactions | Apply ACID and isolation to concrete anomalies, reason about MVCC, lost updates, write skew, locking, retries and atomic commitment | 003 | Basic SQL |
| Distributed failures | Distinguish failure from uncertain outcome, use timeouts, retry budgets, clocks, leases and fencing; reason about safety and liveness | 002 | HTTP; transactions basics |
| Consistency and coordination | Compare linearizability, ordering and logical clocks; explain partitions, consensus and coordination trade-offs | Planned | Replication; distributed failures |
| Batch data pipelines | Trace data through partitioned jobs, grouping, joins, shuffle and retries; understand derived data and reproducibility | Planned | Storage; partitioning |
| Event processing | Reason about acknowledgment, redelivery, offsets, replay, CDC, windows, state and failure recovery | 004 | Transactions; distributed failures |
| End-to-end dataflow | Maintain derived views, reconcile duplicate effects, reason about causality, event-driven integrity and auditable recovery | 002, 004 (partial) | Event processing; consistency |
| Responsible data engineering | Identify data collection risks, reason about retention, consent, accountability and feedback effects | Planned | System choices |

## Proposed release sequence for the first learning sprint

This is a production-first path for working engineers, not the book's chapter order. IDs 001–004 are existing episode IDs, not a promise that they must be the first four published reels.

1. Replication lag — 001
2. Ambiguous payment timeout and retry — 002
3. Lost update on an inventory row — 003
4. Redelivery after a committed reward — 004
5. Why a database transaction does not eliminate every concurrency bug
6. MVCC: why a reader may see an older committed version
7. Write skew: separate row updates can violate a shared invariant
8. Deadlocks and safe transaction retries
9. B-tree point and range lookups
10. Why an index speeds reads but can slow writes
11. Tail latency and misleading averages
12. Retry amplification across services
13. Queue lag and backpressure
14. Why a hot partition is a scaling bottleneck
15. Schema changes during rolling deployments

Later modules should add prerequisites and review evidence before publishing. The initial sprint will reveal which diagram types are reusable and which require new components. Do not mass-produce until the pilot is approved and the per-episode production cost is measured.

## Episode review rubric

Each lesson should let a working engineer explain a specific failure or design decision. Test comprehension with a scenario the reel did not already answer verbatim. Check the stated assumptions, causality of animations, caveats, source support, pronunciation, subtitle timing, mobile legibility and original expression. A media-format pass alone is insufficient.

See [HANDOFF.md](../HANDOFF.md) for the measured renders and the remaining playback review.
