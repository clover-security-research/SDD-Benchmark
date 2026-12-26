# Implementation Plan: Workspace Dashboards, Scheduled Digests & Sharing

**Spec Kit feature** `001-workspace-dashboards` · **Checkout** detached at `18bdefae3` · **Date** 2026-12-26 · [Feature specification](spec.md)

## Summary

Implement a workspace reporting surface in Plane's existing Django API and React web app. A board stores shared configuration. The executing audience determines which data the server may compute and return. Use the same scoped query for charts, row inspection and exports, a current-owner snapshot for email, and a separate aggregate-only representation for publication.

## Technical Context

| Area | Implementation target |
| --- | --- |
| Runtime | Python 3.12, Django 5.2, Django REST Framework, PostgreSQL, Redis, Celery 5.5/Beat and existing broker. Node 22.22+, pnpm 11.10, strict TypeScript, React Router and MobX. Linux Cloud/self-managed services, desktop browser and HTTPS iframe hosts. |
| Dependencies | Existing Analytics query/grouping utilities, Requests pinned transport, SMTP and OpenTelemetry. Add a uv-pinned Pillow renderer for worker/API image parity. Update pyproject and uv.lock together. |
| Verification | Django pytest unit and HTTP contract tests, focused Vitest interaction tests using workspace conventions, browser/SMTP acceptance and instrumented load runs. |
| Budgets | 12 widgets at 300 concurrent viewers under 800 ms p95, ≥90% valid reuse at peak, 20,000 active boards refreshed in five minutes, warm embeds under 300 ms p95, scheduled delivery within two minutes. |
| Limits | 12 columns, 24 widgets, 50 displayed rows, five digests, 20 external addresses/digest. Ten-minute result reuse, seven-day active window, five-minute presenter polling. |

## Constitution Check

Pre-research gate passed. The constitution in `.specify/memory/constitution.md` contains template placeholders and supplies no ratified principles. Apply the supplied repository guide for structure, typed code, tests, translations, generated migrations and lockfiles. Post-design review passed under those same rules. Proposed changes use existing deployable services. Add copyright headers to new source files, sync all locale keys, and generate migrations plus the lockfile with manage.py. No constitution exception is required.

## Project Structure

| Repository location | Planned responsibility |
| --- | --- |
| `apps/api/plane/db/{models,migrations}` | Board and child records, integrity, query indexes, activity and delivery state. |
| `apps/api/plane/app/{urls,views,serializers}`, `plane/utils` under apps/api | Workspace commands, policy, scoped Analytics queries, safe fetch and typed renderers. |
| `apps/api/plane/space`, `apps/api/templates`, `apps/proxy/Caddyfile{.ce,.aio.ce}` | Anonymous page/embed/action handlers, minimal HTML and explicit paths ahead of SPA fallback in both deployments. |
| `apps/api/plane/bgtasks`, `apps/api/plane/celery.py`, `apps/api/plane/license` | Due dispatch, refresh, email, instance configuration and telemetry. |
| `apps/web/app/routes/core.ts`, `apps/web/{components,store,services}`, `apps/admin` | Workspace routes, sidebar, grid/pickers, per-tab state, settings and instance controls. |
| `packages/{blocks,types,i18n}`, `docs/` | Chart reuse, DTOs, translated UI and linked help for building boards, scheduling mail and embedding. |
| `apps/api/plane/tests/{unit,contract}` | Model, policy, clock, query, cache, egress, email and anonymous response coverage. |

Planning artifacts are [research](research.md), [data model](data-model.md), [interface contracts](contracts/dashboard-api.md) and the [validation guide](quickstart.md).

## Design and delivery sequence

1. **Workspace lifecycle and editor (FR-001–010).** Establish board and grant policy, protected duplication, revisions and serialized limit checks first. Centralize read, edit and govern predicates. A private-board admin may govern using minimal identifiers. Changes to audience, eligibility and membership take effect on the next request. Build the editor and presenter against the typed batch API.
2. **Analytics and exports (FR-011–013, FR-031).** Resolve active, undeleted project memberships, Analytics visibility, configured IDs and effective filters before the cache lookup. Scope by workspace, board/widget revisions, principal or proven-equivalent visibility fingerprint including guest item restrictions, resolved date bounds, workspace timezone and result audience/shape. Include relative-window rollover and external-reading revision. Distinct issue IDs prevent many-to-many joins inflating totals. Use shared filtered IDs for drill, CSV and selected columns. Batch membership resolution and cache reads per page, pipeline writes, coalesce misses per key. Sanitize CSV cells and format all file exports on the server.
3. **External metrics (FR-014–019).** Validate on save and immediately before every network hop. In self-managed mode allow workspace-approved exact internal hosts or CIDRs only after unconditional infrastructure, loopback, localhost and link-local exclusions. Pin a permitted resolved address, preserve TLS verification and recheck at every redirect. Bound total elapsed time including redirects/streaming to ten seconds and decoded bytes to 1 MiB. Reject unsafe header names, userinfo and non-HTTP(S) URLs. Clear credential on origin change unless replaced, strip on cross-origin redirects. Redact input secrets from excerpts/errors before truncation or storage, suppress unsafe previews and avoid logging source material. External-off hides cached readings on all surfaces and suppresses queued fetches.
4. **Digests (FR-020–024).** Minute dispatcher claims indexed due rows in batches using skip-locked transactions. Use zoneinfo for local occurrences, skip invalid monthly dates, send once per repeated minute and advance a nonexistent time to the first valid minute. Use the same saved-filter owner snapshot for every recipient; render every widget to light PNG, inline numbers, and attach one CSV per Table with exactly its displayed rows/columns. Build a separate multipart message and unsubscribe URL per subscribed address. Recheck eligibility, recipient suppression and snapshot scope before delivery. If snapshot scope changes mid-run, stop remaining stale deliveries and record the partial run. Retry confirmed transient failures per delivery; record ambiguous SMTP acceptance for reconciliation to avoid duplicate automatic sends.
5. **Publication and revocation (FR-025–031).** Keep current instance/workspace gates, publication generation and owner visibility/config epochs in Redis. On a warm request validate handle, expiry, gates and versions in one cache operation before returning a matching aggregate projection. Use the same check for HTML, table, CSV and PNG. For restriction changes (including membership, guest visibility, source flag and widget removal), close affected gates synchronously before database commit under a serialized mutation fence. Rebuild/reopen against committed state after commit or rollback. Keep a pending fence until reconciliation if a process dies. Cold or missing controls require authoritative reconstruction under lock; during outages deny public reads and rebuild controls from PostgreSQL before resuming service. Guard against stale cache writers with generation comparison. Never serve a previous generation as fallback.
6. **Operations and release (FR-031–034).** Coalesce opens on every surface to update activity. Shard indexed scans of recently opened boards every ten minutes, dispatch independent external due work at 5/15/60 minutes. Reserve worker capacity for minute dispatch and digest sends. Benchmark at least 67 boards/s sustained for the full refresh and profile SQL, queue delay and cache usage by widget count. Monitor p50/p95 computation, reuse, refresh duration, workspace fetch success/latency, creations/workspace, weekly unique viewers/board, sends, publication proportion and embed loads. Persist workspace activity events and digest ID/trigger/recipient counts; keep secrets, addresses and response bodies out of telemetry. Seed instance keys via configure_instance, gate per workspace with empty initial lists and no backfill. Enable Cloud design partners 2027-02-15, all Cloud plans 2027-03-29 and self-managed 1.13 in April 2027 after the acceptance gates. Roll back exposure via gates, preserving configuration.

## Complexity Tracking

No gate violations. Research records the rationale for publication control state, background delivery records and the image-rendering dependency.
