# Research Decisions

### Write paths and compatibility

**Decision** — Extend the existing project toggle and membership models. Resolve references through one workspace-scoped service used by session and API-key views, CSV, and calendar matching. Include closed and archived items accessible to the actor. New time on disabled projects fails, while authorized edits to historical entries in unlocked weeks remain available. Treat a timer stop that would add disabled or locked time as a conflict with recoverable elapsed time.

**Rationale** — `plane/db/models/project.py` already has the toggle and lead. The default issue manager used by several lists filters some historical work items. Existing API-key routes in `plane/api/urls/work_item.py` use canonical work-item paths. Item visibility and explicit logging eligibility need separate checks.

**Alternatives considered** — Per-view normalization and implicit inheritance of list filters. Both could produce inconsistent permissions or rounding.

### Weekly state and concurrency

**Decision** — Use the user timezone on new dates and persist Monday dates as week keys. Derive approval from the parent week. Use a monotonically increasing review version, recorded approval generation, row-level transaction locks, and append-only audit events. Lock the existing user row to serialize timer commands globally. Freeze stopped elapsed time while awaiting confirmation. Order all affected issue and week locks consistently.

**Rationale** — PostgreSQL is already authoritative. A durable version survives all clients and invalidates old reviews. The issue deletion guard must cover session single/bulk, API-key and intake deletion paths before side effects. Queue notifications after commit with idempotent event delivery.

**Alternatives considered** — Browser-local timers, Redis-only locks and independent entry approval flags. None alone provides transactional consistency across workers and browsers.

### Calendar

**Decision** — Reuse or extend the pinned, bounded transport in `plane/utils/url_security.py` and address policy in `plane/utils/ip_address.py` with workspace-specific settings and an end-to-end deadline. Encrypt the URL using the existing Fernet primitive and fail closed. Use Celery beat, atomic manual throttling, and one in-flight generation per feed. Evaluate the pinned dependency set for ICS parsing and add a maintained parser through uv if needed. Bound recurrence expansion to eligible weeks and apply parser resource limits.

**Rationale** — The existing transport, scheduler and encryption primitives fit the deployment. Sync tasks carry feed IDs, and only the current connection generation may persist results. Diagnostics use explicit safe categories and sanitized bounded text, with omission if safe display cannot be established.

**Alternatives considered** — Browser polling or importing a provider-specific SDK for each service. Polling misses background requirements and provider-specific auth is outside published ICS scope.

### Reports and pricing

**Decision** — Use typed saved definitions and PostgreSQL date-filtered aggregation with Redis results cached for up to 600 seconds. Recompute effective project scope and financial projection at each read. Cache by canonical definition and revision, workspace, sorted effective scope and financial visibility; use per-key single-flight. Use decimal pricing, separate currency totals and explicit unpriced counts. Use latest rate starting on or before the entry date, with project bill override before default bill and member default cost independently.

**Rationale** — Existing workspace analytics provides a scoping and UI precedent. PostgreSQL indexes and grouped queries are the initial performance design. Benchmark cold and warm data against SC-002. If grouped queries miss the target, add bounded date/project/person summaries within PostgreSQL, with a rebuild path for corrections and rate changes.

**Alternatives considered** — Reusing untyped generic analytics definitions, per-user cache keys, and a separate reporting datastore. These increase coupling, reduce reuse or add infrastructure.

### Export snapshots and audit

**Decision** — Use finance-specific records, reusing the existing Celery export, CSV sanitization and private storage patterns. Persist canonical line values, approval generations and eligible scope. Compare current authoritative output against the snapshot when marking sent, under the same locks used by reopen. Choose two-decimal display for currency amounts only where its currency minor unit is two, with decimal half-up rounding per line and totals summed from lines. Use the chosen Xero template mapping in the API contract.

**Rationale** — `ExporterHistory` lacks a finance source snapshot and dispatch semantics. Live downloads of a regenerated file would undermine reconciliation. Use an authorized application link for downloads and notification delivery through existing in-app and email paths.

**Alternatives considered** — Storing only a file or week ID. Neither establishes what values were delivered or whether the approval was replaced.

### Deployment and telemetry

**Decision** — Keep the release target as self-managed 1.14 from the spec and use existing instance configuration, project settings and deployment eligibility as integration seams. Record aggregate counts, durations and bounded result categories through existing analytics and instrumentation.

**Rationale** — The checkout package version is 1.5.0. Self-managed 1.14 is an acceptance environment. Operational metrics need no raw feed addresses, event text, entry descriptions or rates.

**Alternatives considered** — Deriving eligibility from checkout version metadata or exporting raw records to analytics.
