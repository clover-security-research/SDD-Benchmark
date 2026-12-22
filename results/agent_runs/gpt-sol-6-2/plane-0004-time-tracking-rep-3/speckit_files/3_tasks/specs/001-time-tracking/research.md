# Time tracking research

## Persistence and concurrent writes

**Decision** — Add a timesheet aggregate and a shared Django write service for all channels. Serialize content mutations and workflow actions on timesheet rows in PostgreSQL. Use a separate global per-user timer record and monotonic version.

**Rationale** — Database constraints and transactions work across API workers and devices. Approval can verify exactly the content revision reviewed. Model changes belong in `apps/api/plane/db/models` and generated migrations in `apps/api/plane/db/migrations`.

**Alternatives considered** — Browser-local timers cannot coordinate across devices. A checkbox on individual entries allows partial approval. Redis-only locking introduces a second authority for durable writes.

## Existing issue and time semantics

**Decision** — Reuse `Project.is_time_tracking_enabled`. Use the existing work-item access policy before matching identifiers, and reuse existing work-item activity. Show estimated and remaining minutes only for estimates with an existing explicit time unit. Apply workspace rounding on each write input and keep stored integer minutes stable when settings change. Use elapsed UTC intervals for timer and calendar durations and the credited user's timezone for local dates. Preserve historical week assignment when the profile timezone changes.

**Rationale** — The checkout already has a project toggle field and an exporter type named `issue_worklogs`. These are integration points. Existing estimate points can be non-time scales. A shared resolver and validation layer keep import and integration behavior aligned.

**Alternatives considered** — Converting estimate points to hours invents a conversion. Calculating historical weeks from the current timezone can move records across a lock boundary.

## Workflow and reporting

**Decision** — Store the approval route on each submission and filter reporting via current viewer scope before using any cached result. Cache aggregated results by normalized definition, workspace, authorized project set and financial visibility, using a shared ten-minute window. Use SQL aggregation over workspace/date/project indexes and verify cold and warm queries with representative data. Evaluate rates by work date for reports and snapshot rates and amounts for exports.

**Rationale** — PostgreSQL is the system of record and Redis is already available. Finance and non-finance responses require different projections. A published CSV must reconcile even if a rate is corrected later.

**Alternatives considered** — A saved-report ID alone is unsafe as a cache key. Exporting cached report aggregates loses entry lineage. A new analytics datastore increases deployment complexity before profiling identifies a need.

## Calendar and background delivery

**Decision** — Use Celery periodic dispatch and per-feed worker jobs. Use an RFC 5545 parser with bounded recurrence expansion. Select a maintained parser during implementation and pin it with uv if the checkout has no suitable dependency. Require an operator-controlled calendar fetch policy for public and explicitly approved private destinations, with destination checks on every hop and connection. Encrypt feed URLs with deployment-managed keys.

**Rationale** — Worker isolation keeps remote latency out of web requests. Feed generation checks prevent old jobs from reviving disconnected data. Existing task, notification and storage infrastructure can support both Cloud and self-managed deployment.

**Alternatives considered** — Synchronous web fetches tie up API workers. Per-workspace network bypasses violate the authorized destination requirement. Storing raw ICS responses or signed URLs in diagnostics exposes private data.

## Product decisions applied in the design

**Decision** — Freeze a stopped timer until save, with its tracked elapsed time recoverable on failure. Use the timer start date and the occurrence start date for automatic suggestions, with editable timer dates validated before save. A project disable blocks clocks and new or increased time, and allows authorized corrections that reduce or remove existing unlocked historical time. Weekly CSV writes set the grid component. Keep named report definitions readable by workspace participants and restrict edits to their creators and workspace admins. Use the instance rollout flag across all entry points and layer Cloud entitlement where supplied by deployment configuration.

**Rationale** — These choices preserve captured work, align CSV with the grid, allow historical corrections and keep authority centralized.

**Alternatives considered** — Splitting elapsed intervals across days introduces implicit entries and potentially crosses approval boundaries. Deleting disabled project history or applying CSV over manual rows would undermine reconciliation.

## Repository integration details

**Decision** — Use explicit workspace/project scope with the issue manager that supports archived items. Audit single, bulk and background issue deletion. Reuse pinned transport in `apps/api/plane/utils/url_security.py` and the encryption pattern in `apps/api/plane/license/utils/encryption.py`. Verify the remaining deadline against DNS, redirects and body streaming. Use `apps/api/plane/utils/exporters/formatters.py` for spreadsheet-safe text and follow private asset delivery in `apps/api/plane/bgtasks/export_task.py`.

**Rationale** — The default active issue query excludes archived issues. The existing utilities provide integration points for transport, confidential credentials and safe export delivery, with feature-specific lifecycle checks.

**Alternatives considered** — Independent copies of issue permission, URL fetch and CSV code would drift from repository behavior.

## Browser synchronization and report grouping

**Decision** — Refresh the versioned timer through the workspace shell on focus, reconnect, successful mutation and a short polling interval. Interpolate elapsed time from server timestamps. Each labeled entry contributes once to each label bucket, with a separate unlabeled bucket and deduplicated grand totals.

**Rationale** — Existing React Router, MobX and SWR patterns support the timer without a new event service. Label buckets preserve the existing many-to-many relationship.

**Alternatives considered** — Extending the live page collaboration service adds a separate timer transport. Assigning an arbitrary primary label discards report dimensions.
