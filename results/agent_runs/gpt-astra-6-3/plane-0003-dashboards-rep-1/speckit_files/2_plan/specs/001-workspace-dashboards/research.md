# Phase 0 research

## Access and calculations

**Decision** — Follow apps/api/plane/app/urls/analytic.py and app/views/analytic/base.py for workspace routes. Build a dashboard policy and a shared issue query using Issue.issue_objects, active ProjectMember rows and the per-project guest predicate in app/views/issue/base.py. Apply compatible utils/issue_filters.py and utils/analytics_plot.py logic after scoping.

**Rationale** — Analytics excludes guests at entry. An editor may configure projects outside their own readable set. Separate minimal owner project choices from reader data. A guest copy owner retains owner controls while active, with guest work visibility. Suspend owner-dependent operations on loss of eligibility until admin transfer.

**Alternatives considered** — Reusing Analytics permissions excludes legitimate readers. Filtering finished totals cannot remove hidden work.

## Reuse and scale

**Decision** — Batch a dashboard read, group compatible ORM queries and cache per widget in Redis. Use transactionally maintained PostgreSQL workspace data and permission generations, including bulk writes through database triggers on relevant tables. Compute equivalent scopes from sorted project IDs and visibility predicates, including actor ID for creator-only or other personal restrictions. Include effective identity whenever equivalence is uncertain.

**Rationale** — This permits identical unrestricted readers to share warmed aggregates while preserving immediate invalidation. Benchmark generation contention and hit rates under writes. Partition generations by project if broad invalidation misses SC-01.

**Alternatives considered** — TTL alone leaves revoked work visible. Per-user warming multiplies the seven-day workload.

## Presentation and public hosting

**Decision** — Share typed Recharts display components via packages/blocks with separate web and Space adapters. Use existing pragmatic drag-and-drop plus CSS grid and keyboard resize controls. Route exact public paths through apps/proxy Caddy configurations to Space, accounting for its /spaces base in SSR and hydration. Reserve /dashboards/<anchor> for issued anchor syntax to avoid workspace collisions.

**Rationale** — apps/space/app/routes.ts handles generic paths. Explicit routes before catchalls and a public-only response type keep authenticated data out of SSR. Use browser SVG/canvas for private PNG and Pillow in Python for deterministic email and public PNG from typed chart primitives. Add Pillow via uv with lock update and package a Unicode font. Test equivalent values and labels across renderers.

**Alternatives considered** — A browser worker adds a runtime. Capturing the dashboard DOM risks including controls or diagnostics.

## Sources

**Decision** — Extend apps/api/plane/utils/url_security.py with an opt-in destination policy for pinned_fetch, leaving existing callers unchanged. Control redirects one hop at a time. Encrypt headers with a versioned server-managed key via cryptography and bind to workspace and canonical origin. Expose only header presence and name.

**Rationale** — Revalidating actual connections permits self-managed internal sources without relaxing global defaults. Separate protected records support independent copies.

**Alternatives considered** — Automatic redirects cannot enforce per-hop credentials. Client fetches expose credentials and depend on client networking.

## Delivery and revocation

**Decision** — Use plane/celery.py Beat, bgtasks workers, zoneinfo local calendar calculations and durable per-slot claims. Follow bgtasks/analytic_plot_export.py and templates/emails/exports for multipart mail. Use database-backed publication generations with signed embed and unsubscribe tokens. Read current instance flags through license configuration with durable disable epochs.

**Rationale** — Queued tasks and signed URLs can outlive permissions. Validate against live state at use. Record ambiguous SMTP outcomes for reconciliation without blind retries. SMTP cannot guarantee exactly-once receipt after a worker crash.

**Alternatives considered** — Per-schedule cron entries complicate DST and edits. Stateless links survive revocation. One email with multiple recipients cannot provide personal opt-outs.
