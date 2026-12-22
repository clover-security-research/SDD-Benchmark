# Research — Workspace Dashboards

## Authorization and work-item queries

**Decision** — Apply existing workspace/project membership checks and the active work-item queryset conventions from `apps/api/plane/app/views/analytic/project_analytics.py`. Keep administrative access independent from view access. Intersect configured project IDs with the acting viewer's membership for in-app reads and with the current owner's membership for deliveries. Intersect saved, personal and widget filters. Use one canonical selection for chart data, rows, CSV and a selected segment's drill-in.

**Rationale** — Configuration access and result scope have different principals. A shared pipeline gives the same answer across representations and avoids fan-out joins multiplying totals. Count distinct items, sum estimates once per item per group, and use completed eligible items divided by eligible items in the selected cycle for cycle progress. Define calendar buckets in the UTC and use stable IDs internally.

**Alternatives considered** — Workspace-wide analytics for all roles and per-export query implementations. Both introduce parity or data scope problems.

## Prepared results and publication

**Decision** — Key prepared results on audience/projection, workspace, dashboard and widget revisions, effective project set, canonical filters and query schema version. Resolve current entitlement before lookup. Refresh owner and recently requested saved-filter scope cohorts in bounded batches. Leave personal-filter variants demand-driven. Use short-lived per-key fill leases and bounded cache TTLs. Record activity with throttled writes.

**Rationale** — Users with equivalent scope can share aggregates while configuration and membership changes prevent reuse in the wrong scope. Warm public reads check a small indexed PostgreSQL publication access projection for current generation, policy, expiry and owner eligibility, then read the aggregate-only Redis artifact. Update the access projection transactionally with configuration, policy and owner/project membership mutations. Fence artifact writes by generation and fail closed if a current projection or matching artifact is unavailable. A warm embed requires no dashboard-record lookup. Public responses and downloads bypass shared HTTP caches.

**Alternatives considered** — Dashboard-ID-only caching, long-lived CDN copies and database lookup on every warm embed. These conflict with scope, revocation or steady-state performance.

## External metrics

**Decision** — Use a worker-side bounded HTTP client and shared source-policy validator for save, test and refresh. Validate hostname, port and resolved address against instance/workspace policies at every redirect, validate the actual connection destination and retain TLS hostname verification. Reuse the pinned connection primitives in `apps/api/plane/utils/url_security.py` under a dashboard-specific policy. Give explicit deny ranges precedence, disable automatic credential forwarding and bind the encrypted secret to its saved origin. Use a constrained JSON property/index path and structured, bounded preview redaction with fail-closed omission for unsafe content.

**Rationale** — Worker execution provides a single enforcement path independent of client behavior. Keep the request deadline and response cap across redirects, decompression and parsing. Store credential material outside ordinary serializers and telemetry. Keep a bounded successful sample history and sanitized latest status.

**Alternatives considered** — Browser fetches, URL-only validation and arbitrary JSON expressions. These cannot enforce the same destination, secrecy or execution bounds.

## Digest scheduling and delivery

**Decision** — Extend existing Celery scheduling in `apps/api/plane/celery.py` and Django email conventions in `apps/api/plane/utils/email.py`. Persist the next UTC occurrence computed from the local recurrence and IANA timezone. Materialize one immutable owner-scoped snapshot per occurrence and ledger rows per recipient. Use a unique manual action ID for Send now and leave scheduled recurrence intact. Recheck active owner, policy and recipient subscription at dispatch.

**Rationale** — Durable occurrence IDs and atomic recipient claims make worker retries safe for completed recipients. Mail transport acknowledgment defines successful handoff. A transport timeout after possible acceptance remains ambiguous, so record it for reconciliation and use a stable message ID and provider idempotency where available. Resolve nonexistent DST times to the next valid local time, choose the first repeated occurrence, and skip months without the requested day.

**Alternatives considered** — One beat entry per digest and separate snapshot generation per recipient. A bounded due-index scan and shared snapshot simplify recovery and guarantee consistent content.

## Web integration and rendering

**Decision** — Use workspace route registration, service and MobX patterns, and existing Blocks chart subpaths. Use CSS Grid and accessible move/resize controls with pointer and keyboard input. Route aggregate payloads through an audience-specific rendering adapter and render digest visuals in light mode using the existing server-side plotting conventions under `apps/api/plane/utils/analytics_plot.py`.

**Rationale** — The editor and audience surfaces can share typed series and table presentation. Public projection strips identifiers and replaces restricted grouping labels before rendering or caching. Public dashboard/widget metadata is curated to keep private labels and contact information out. PNG and CSV use the same audience projection as the screen.

**Alternatives considered** — A separate dashboard frontend, a new grid dependency and browser screenshots in mail workers. The existing app boundaries and existing rendering tools cover the scoped feature.
