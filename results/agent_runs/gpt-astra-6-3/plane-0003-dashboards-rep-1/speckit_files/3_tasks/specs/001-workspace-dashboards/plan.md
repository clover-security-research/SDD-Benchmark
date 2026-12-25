# Implementation Plan: Workspace dashboards

**Branch** `001-workspace-dashboards` (Spec Kit identifier, detached checkout) | **Date** 2026-12-24 | **Spec** [spec.md](spec.md)

**Input** [Custom workspace dashboards, scheduled digests and sharing](spec.md)

## Summary

Build a workspace reporting surface backed by one permission-aware Django calculation service. Web requests use the actual reader. Email and publication use a saved owner snapshot, with a separate aggregate projection for anonymous access. Keep external retrieval independent of page requests.

## Technical Context

| Area | Choice |
|---|---|
| Language/version | Python 3.12, TypeScript 5.8 strict |
| Primary dependencies | Django 5.2, DRF, Celery 5.5 and Beat, React 19, React Router 8, MobX 6, Recharts 2, Propel, Blocks, proposed Pillow for PNG |
| Storage | PostgreSQL authoritative state, Redis expiring results, private temporary report files |
| Testing | Docker pytest, Vitest unit and DOM, browser acceptance and concurrent load runs |
| Platform/type | Plane monorepo, Cloud and self-managed Linux services, browser web/admin and Space SSR |
| Performance | 300 concurrent readers, 12 widgets complete p95 <800 ms, Monday peak ≥90% reuse, embeds p95 <300 ms, 20,000 refreshes within 300 s, delivery within 120 s |
| Constraints | 24 widgets, 12 columns, 50 table rows, five digests, 20 external addresses per digest. Immediate revocation, no cross-workspace data. |

## Constitution Check

Before research — pass. The constitution contains unfilled template examples and no adopted gates. Apply AGENTS.md conventions for dependencies, testing, localization, migrations and copyright.

After design — pass. Existing apps own all runtime changes. Plan unit and integration coverage, generated migrations with generated lockfile, uv-managed dependencies, catalog and workspace imports, copyright headers and synchronized locales. No constitutional exceptions or open decisions.

## Project Structure

### Documentation (this feature)

- [Research](research.md)
- [Data model](data-model.md)
- [API and UI contracts](contracts/api.md)
- [Validation guide](quickstart.md)

### Source code (repository root)

```text
apps/api/plane/
  db/models/ and db/migrations/       dashboard records and change generations
  app/urls/, app/views/, app/serializers/   workspace API
  app/services/dashboards/           proposed policy, calculation, rendering and delivery
  space/ and license/                anonymous endpoints and instance configuration
  utils/url_security.py              pinned transport extension
  celery.py and bgtasks/             scans and workers
  tests/                             policy, API and job tests
apps/api/templates/emails/           digest template
apps/web/app/routes.ts and apps/web/app/(all)/[workspaceSlug]/   routes
apps/web/components/, apps/web/store/, apps/web/services/       workspace UI
apps/admin/                          instance switches
apps/space/app/routes.ts and apps/space/components/              page and embed
apps/proxy/                          public path routing
packages/{types,blocks,i18n}/        contracts, chart views and translations
```

**Structure decision** — Extend Plane's applications and existing workers. Keep authorized queries server-side and share only typed display primitives between clients.

## Implementation sequence

1. **Foundation and builder (FR-01–10)**. Introduce additive schema and default-off workspace availability. Wire policy, management, transactional layout and clone operations before exposing the sidebar. Implement typed controls and isolated personal state per [contract](contracts/api.md). Keep one dashboard per view.
2. **Reader calculations (FR-11–13, 31)**. Resolve effective visibility before lookup. Within a consistent database snapshot batch-read generations and memberships, then key results by workspace, dashboard/widget revisions, effective scope, data and permission versions, normalized filters, date bounds, local day and zone. Invalidate on issue, relation, project, role, settings or source changes in the same transaction. Recheck versions before returning, retry changed snapshots and fail closed on repeated churn. Cache successful results ≤600 seconds with single-flight fills and bounded concurrency. Never cache authorization. Use fresh scoped queries for rows and exports. Update last opening on authenticated and anonymous opens only. Every ten minutes shard recent seven-day owner refreshes by ID, deduplicate overlapping jobs and target ≥67 dashboards/s with headroom.
3. **External metrics (FR-14–19)**. Enforce switches on every operation including copy. Validate HTTP(S) URLs on save and use, reject userinfo, local names, loopback, link-local and reserved addresses. Require exact approved host or matching CIDR for private addresses on self-managed only. Normalize IPv4/IPv6, validate all DNS answers and pin the selected address with hostname TLS verification. Recheck approvals each hop, bound redirects to five, strip credentials permanently on origin change and reject transport-control headers. Enforce one ten-second wall deadline including DNS and a 1 MB decoded and wire cap. Mask configured secrets and sensitive fields before truncating diagnostics, omit unsafe excerpts. Parse finite numbers by restricted JSON path. Minute scan claims due sources independently of dashboard activity, drops obsolete writes and invalidates result versions. Disabled sources return unavailable without retrieval.
4. **Delivery (FR-20–24)**. Minute scan indexed due rows with skip-locked claims and enqueue after commit. Isolate mail capacity from warming and fetch work. Build one consistent owner snapshot per run, using saved defaults and current readings. Render light PNGs once, inline numbers and attach each Table's displayed CSV. Send separate multipart messages with configured display name and personal opt-out. Recheck subscriptions, member status, owner scope and deletion before each handoff. Cancel outdated runs and rebuild before first delivery if needed. Retry known transient failures within budget.
5. **Publication (FR-25–30)**. Wire Space and proxy routes to the anonymous contract. Apply a positive field allowlist before any serialization or rendering. Check live epochs before all cache reads and responses. Exercise iframe compatibility with Confluence, Notion and Google Sites.
6. **Operations (FR-32–34)**. Record workspace activity for creation, deletion, sharing, transfer and publication. Log run ID, digest ID, trigger and recipient count. Aggregate workspace creations, distinct weekly dashboard viewers (pseudonymous session for anonymous), weekly sends and embed loads, published/active fraction, calculation median/p95, hit ratio, warm duration and per-workspace source latency/success. Keep sensitive fields out of telemetry. Alert on validation thresholds and queue age.

Start empty. Gate design-partner Cloud beta on acceptance by 2027-02-15, expand to all Cloud plans 2027-03-29 and self-managed 1.13 in April 2027. Publish building, digest and embedding help before beta. Roll back by disabling workspace availability, blocking queued work and revoking publication epochs while retaining saved definitions. Defer all exclusions in the specification.

## Complexity Tracking

No gate violations.
