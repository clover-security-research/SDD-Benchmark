# Pilot results

The release pilot remains pending. Results below are from local verification and do not qualify the release thresholds.

| Criterion | Observed evidence | Remaining qualification |
| --- | --- | --- |
| SC-001 | SQLite integration tests exercised failed journal append rollback, credential issuance, scoped reads and receiver configuration. | Exercise every inventory entry, including cross-store and protected Git writes. |
| SC-002 | A SQLite service-level run seeded 1,000,000 events. With 10 concurrent readers and 100 first pages, p95 was 347 ms and the maximum was 775 ms. A 100,000-event export yielded its first chunk in 6.4 ms and returned the exact sequence set in 3.30 s. SQLite chose the actor index for a combined org, actor and action query. | Repeat through HTTP and measure the first encoded record. |
| SC-003 | A local HTTPS receiver accepted 18,000 seeded backlog records in 35.3 s over 180 immediate worker polls. The receiver saw each stable ID once. Tests also covered receiver isolation, durable replay, terminal deadlines and generation cancellation. | Measure live arrival lag at 10 events/s and recovery with the configured schedule after an actual 30-minute outage. |
| SC-004 | Tests confirmed overlapping holds, protected deliveries and active export fences. Verification recognized an authorized purge, recovered a committed preparation and detected edits, insertion, reordering and tail removal. | Run the full tamper and purge matrix, including backup restore. |
| SC-005 | The local integration suite exercised the investigation and export routes. | Recruit five pilot admins and observe first-attempt completion. |

Focused integration and upgrade checks ran against SQLite, PostgreSQL 17, MySQL 8.4 and SQL Server 2022. The cross-database integration runs used local storage for PostgreSQL and SQL Server and Bleve for MySQL. The combined-filter plans referenced compliance indexes on all four databases.
