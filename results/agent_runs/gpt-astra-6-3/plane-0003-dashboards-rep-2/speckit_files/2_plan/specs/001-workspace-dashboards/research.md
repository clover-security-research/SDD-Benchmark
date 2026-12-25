# Phase 0 research

## Visibility and reuse

**Decision** — Follow apps/api/plane/app/views/analytic/base.py and tests/contract/app/test_workspace_analytics_project_scope_app.py. Factor a dashboard queryset that requires active project memberships even for admins and applies current work visibility before joins. Use one batch read, Redis multi-get and short per-key computation leases.

**Rationale** — Board roles authorize actions independently of work visibility. Equivalent scopes can share results only when all row predicates are identical. Include principal for user-dependent predicates. Recheck permissions on hits.

**Alternatives considered** — A board-only cache crosses audiences. Always querying each chart independently wastes Monday peak capacity.

## Report semantics

**Decision** — Personal selections replace corresponding default fields locally. AND the resulting fields with widget filters. Use creation date for ranges except completion series, workspace-local inclusive days and ISO weeks. Count distinct issues per bucket, sum each issue's estimate once per bucket and compute cycle completion as completed over total matching cycle items. Return empty for a zero denominator. Public table counts reflect displayed rows.

**Rationale** — Explicit date and join semantics make drill-ins reproducible. Multiple labels can put an item in several buckets.

**Alternatives considered** — Summing bucket counts inflates totals. Recipient-specific digest calculations conflict with the common owner report.

## Delivery and rendering

**Decision** — Use plane/celery.py Beat schedules, PostgreSQL occurrence claims, Python zoneinfo and Django multipart mail. Share a typed chart descriptor between Recharts and a light server PNG renderer using Pillow (add and pin via uv). Compare labels, colors and values against common fixtures.

**Rationale** — Email must render without an open browser. Persisted occurrences survive retries and schedule changes.

**Alternatives considered** — Per-digest cron entries complicate DST recovery. A browser worker adds runtime overhead. Client-only downloads cannot enforce withdrawal.

## External transport

**Decision** — Reuse plane/utils/url_security.py single-hop pinned_fetch and read_capped_body with dashboard-specific destination validation. Extend the helper narrowly where needed for approved addresses and total deadlines while preserving existing defaults. Use the existing cryptography package with a dedicated deployment encryption key.

**Rationale** — Redirects require fresh destination and credential decisions. Copies need protected server-side access.

**Alternatives considered** — The automatic redirect helper can forward headers. Browser fetch exposes credentials and depends on browser connectivity.

## Hosting and rollout

**Decision** — Use React Router in web and space, shared blocks and the existing instance configuration mechanism. Default the workspace rollout gate off pending enablement. Treat owner departure as suspension of owner computations, outbound sends and publication until transfer. Keep viewer-scoped reads available. A guest copy owner retains owner actions but cannot become an editor or transfer target.

**Rationale** — This preserves explicit guest duplication and independent administrative controls. No outstanding design questions remain.

**Alternatives considered** — Anonymous access through the signed-in web shell adds unnecessary session dependencies. A global rollout cannot isolate beta workspaces.
