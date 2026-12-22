# Implementation Plan for Custom Workspace Dashboards

**Feature branch identifier** `001-custom-workspace-dashboards` · **Date** 2026-12-08 · [Specification](spec.md)

## Summary

Add configurable workspace dashboards to Plane web, with viewer-scoped work-item reporting, private duplication and fullscreen presentation. Use separate owner-scoped paths for scheduled email and anonymous publication. Support external JSON metrics with encrypted credential references and policy-controlled fetching.

## Technical Context

- **Languages and runtime** — Python 3.12 with uv, strict TypeScript, Node 22.22+ and pnpm 11 as pinned by the repository.
- **Dependencies and storage** — Django REST Framework, PostgreSQL, Django Redis cache, Celery and Beat, existing email integration, React Router, MobX, Recharts and Propel.
- **Testing** — Django/pytest unit and API contract suites in the repo's Docker test stack, frontend checks and unit coverage using the repo's Vitest convention, browser acceptance and representative load runs.
- **Platform and scope** — Cloud and self-managed Linux deployments and browser clients. Up to 24 widgets on a 12-column grid, 50 displayed table rows, five digests per dashboard and 20 external addresses per digest.
- **Performance** — p95 under 800 ms for 12 widgets at 300 concurrent viewers, at least 90% eligible peak requests prepared, refresh 20,000 active dashboards in under five minutes per ten-minute cycle, embed p95 under 300 ms and normal digest handoff within two minutes.

## Constitution Check

**Before research** — The constitution file is an unfilled template. There are no ratified gates to apply. The repository development guide supplies stack, test, migration, translation and copyright conventions.

**After design** — The design follows the existing web, space, admin and Django boundaries, includes unit and contract validation, and plans generated migrations with a regenerated migration lockfile. Frontend strings follow the English source locale and translation sync workflow. Platform settings and external network policy stay on the server. No gate violations require complexity tracking.

## Project Structure

| Repository path | Planned change |
|---|---|
| `apps/api/plane/db/models`, `apps/api/plane/db/migrations` | Dashboard persistence, indexes and constraints |
| `apps/api/plane/app/{urls,views,serializers,permissions}` | Workspace dashboard endpoints, authorization, queries and exports. Share Analytics eligibility with `views/analytic` |
| `apps/api/plane/space`, `apps/api/plane/license` | Anonymous read and unsubscribe endpoints, instance controls |
| `apps/api/plane/bgtasks`, `apps/api/templates/emails` | Prepared results, metric polling, digest rendering and delivery |
| `apps/web/app/routes.ts`, `apps/web/{components,services,store}` | Sidebar, dashboard editor and viewer, workspace settings and presentation |
| `apps/space/app/routes.ts`, `apps/space/components`, `apps/admin` | Public and iframe UI, instance policy controls |
| `packages/types/src`, `packages/i18n/src/locales`, `apps/api/plane/tests` | Shared response types, UI strings and backend coverage |

## Phases 0 and 1

[Research decisions](research.md), [data model](data-model.md), [HTTP and UI contracts](contracts/interfaces.md) and [validation guide](quickstart.md) define the design.

## Implementation approach

1. **Dashboard editing and access (FR-001–010).** Add feature-gated workspace routes, lifecycle and sharing operations. Centralize authorization for each action, including admin management without implicit read access. Use a dashboard revision and one transaction for layout and widget mutations. Provide grid editing, chart and table configuration, a current owner project picker and private duplication, including limited guest ownership.
2. **Reporting and preparation (FR-005, FR-007–013, FR-032).** Resolve visibility and current effective projects before every cache lookup, query, export or drill-in. Build a common filtered queryset and explicit response projections. Return all widget display results in a single read. Bind drill-in to validated buckets and reuse the same filters for source CSV. Cache saved-filter results by workspace, dashboard revision, projection, widget and exact effective project scope. Keep owner and viewer projections separate, canonicalize filters and include the resolved window when dates are relative. Bound cache entries to ten minutes, coalesce concurrent misses and reject mismatched revisions on the next read. Batch refresh for dashboard contexts opened within seven days and refresh fullscreen every five minutes. Use current authorization again for any generated asset retrieval.
3. **Digests (FR-020–024).** Calculate the next UTC occurrence transactionally and dispatch scheduled runs through Celery. Capture saved filters and the active owner's scope once per run. Render light-theme widget images, include inline numbers and attach each table's scoped CSV. Capture target subscriptions and recheck subscription status immediately before handoff. Recheck current owner and scope before queued handoffs, aborting the remaining run if the snapshot no longer qualifies. Record each scheduled occurrence once and deduplicate delivery by recipient. Send now takes the same pipeline and all currently subscribed recipients. Cover DST gaps, overlaps and short months.
4. **Public sharing (FR-025–031).** Serve the public page and framed view through Space. Require current instance and workspace permission, active owner and current tokens at every request, including exports. Publish projected charts, aggregate labels and table row counts. Keep token-bearing responses out of shared caches and validate tokens again at widget actions. Rotate or revoke the publication generation atomically. Permit framing only on the dedicated embed route using the existing deployment's response-header configuration.
5. **External metrics (FR-014–019, FR-031–032).** Add source authorization, encrypted optional header, controlled connection test and scheduled polling. Route all attempts through one destination-policy client. Scope credential use to the approved origin and enforce current instance policy, workspace authorization and limits on each attempt. Isolate polling by worker workload, keep last good readings, and project detailed sanitized diagnostics only to qualified editors. Disabling fetches takes effect for queued work before network access.
6. **Instrumentation and rollout (FR-031–034, SC-001–006).** Record workspace activity for lifecycle and sharing changes. Emit creation counts by workspace, deduplicated weekly viewers, weekly digest and embed counts, publication share, widget latency percentiles, peak reuse, refresh duration and external fetch success and latency by workspace. Log digest ID, trigger and recipient count. Keep credentials, recipients, source bodies, access tokens and issue contents out of telemetry. Roll out via workspace feature flag for design partners on 2027-02-15, all Cloud plans on 2027-03-29, and self-managed 1.13 in April 2027. New tables begin empty. Deliver help for building, scheduling and embedding. Use [validation scenarios](quickstart.md) for release evidence.
