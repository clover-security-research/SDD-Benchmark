# Implementation Plan: Workspace Dashboards, Scheduled Digests & Sharing

**Branch** `001-workspace-dashboards` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Feature specification](spec.md)

**Input** `specs/001-workspace-dashboards/spec.md`

## Summary

Build a saved workspace report with separate reader, owner-delivery and anonymous projections. Establish authorization and the shared Analytics query first. Connect the editor, exports and presentation to that query. Add independent external readings, scheduled owner reports and revocable Space summaries behind effective settings. Leave existing Analytics and email exports intact.

## Technical Context

| Area | Choice |
|---|---|
| Language/version | Python 3.12, strict catalog TypeScript, Node ≥22.22.0, pnpm 11.10.0 |
| Primary dependencies | Django 5.2.17, DRF 3.18.3, Celery 5.5.3, Beat, React Router, React, MobX, Recharts, Propel, proposed Pillow |
| Storage | PostgreSQL authority, Redis results and locks, private file storage for short-lived email artifacts |
| Testing | Docker pytest unit and contract, Vitest unit and DOM, controlled SMTP and browser/load trials |
| Target platform and project type | Plane monorepo web application, Linux API and workers, Cloud and self-managed browsers and embeds |
| Performance goals | 300 concurrent viewers × 12 widgets, p95 below 800 ms, embed p95 below 300 ms, Monday 09:00 reuse ≥90%, delivery within two minutes |
| Constraints and scale | 20,000 active dashboards per five-minute refresh window, 24 widgets on 12 columns, five digests, ten-minute maximum Plane reuse, independent external intervals |

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md contains only unratified placeholders. No additional gates apply. Follow AGENTS.md for repository conventions, unit tests, localization and generated migrations.

**After design — pass.** Existing apps own all surfaces. Use workspace:* internal and catalog: external JS dependencies, typed services, Propel primitives and Blocks composites. Add copyright headers to new source files. Use the translate skill for locale changes, English first with key parity. Pin new Python dependencies with uv 0.12.21 and commit pyproject.toml and uv.lock together. Generate migrations and migrations_lockfile.txt together. No governance exceptions.

## Project Structure

### Documentation (this feature)

- [Phase 0 research](research.md)
- [Phase 1 data model](data-model.md)
- [HTTP and UI contracts](contracts/http.md)
- [Quickstart and acceptance](quickstart.md)

### Source Code (repository root)

```text
apps/api/plane/
  db/models/ and db/migrations/       persistence
  app/{urls,views,serializers}/       workspace dashboard endpoints
  app/services/dashboards/            proposed policy, queries, projections and rendering
  utils/url_security.py               optional per-hop destination policy
  celery.py and bgtasks/              dispatch, snapshot, delivery and polling
  space/ and license/                 public routes and instance settings
  tests/{unit,contract}/              policy, query and worker coverage
apps/web/
  app/(all)/[workspaceSlug]/(projects)/dashboards/
  components/workspace/sidebar/ and components/dashboards/
  store/                              dashboard state
apps/space/app/routes.ts               page, embed and unsubscribe
apps/admin/app/(all)/(dashboard)/      instance controls
packages/{types,services,blocks,i18n}/ shared contracts, clients, charts and strings
```

**Structure decision** — Keep mutations and visibility decisions in Django. Web owns authenticated interaction. Space consumes only public projections. Use the existing workspace settings navigation for Dashboards and Internal sources.

## Delivery design

### Collaboration and reporting (FR-001–012)

Use additive migrations with no seeded reports. Implement action-specific capabilities and scoped child queries per contract. Bind sidebar, empty list, create, share, transfer and duplicate flows to server capabilities. Use a route-scoped MobX store for draft grid, revision and transient selections. Cancel outdated requests, clear results on access loss and dispose timers on navigation. Support keyboard move/resize alongside dragging. Presentation hides chrome and reloads every five minutes.

Batch widget reads with one scope resolution and Redis multi-get. Key by workspace, dashboard revision, widget definition, normalized filters, resolved bounds, workspace timezone and full current Analytics visibility fingerprint. Recompute membership and role predicates from database before lookup. Include principal where predicates depend on identity. Never reuse a broader result. Use distinct projection keys, short per-key computation locks and a hard 600-second TTL. Recheck revision and scope before releasing long-running results. Keep external samples outside Plane cache.

Every ten minutes scan indexed openings within seven days across authenticated, public, embed and digest viewing channels. Background warming itself never updates recency. Partition by dashboard ID and force fresh saved owner calculations. Target at least 67 dashboards/s sustained, 800 widget computations/s at 12 each, benchmark at 24 and size worker concurrency from measured batch latency. Isolate refresh capacity from minute dispatch and interactive reads. Measure queue lag and cache misses before expanding rollout.

### External metrics (FR-013–016)

Use a single test and worker retrieval service with DNS validation and pinned connections on every hop. Reject loopback, link-local and unsafe reserved addresses even for approvals. Allow private unicast only for current self-managed admin host/CIDR grants. Validate all resolved addresses, preserve TLS hostname checks, strip credentials permanently on origin change and disable ambient auth. Bound redirects to five, total elapsed time including DNS and streaming to ten seconds and decoded body to 1 MiB. Poll due connections each minute independently, with per-slot claims. Suppress disabled readings across all channels, including existing snapshots.

### Delivery and publication (FR-017–022)

Dispatch due digests every minute using the [occurrence lifecycle](data-model.md). Build one complete owner report from saved settings in a consistent database snapshot, freeze samples and render once. Retry failed preparation as a unit. Check live gates before delivery. Use configured sender display name and existing outbound mail backend. Serve only allowlisted Space payloads after token validation. Keep embed framing policy isolated from authenticated routes and test all three named hosts.

### Administration and measurement (FR-023–026)

Write workspace activity events in the mutation transaction for creation including copies, deletion, sharing, transfer and publication changes. Surface events through workspace activity and finalize one digest event per occurrence. Aggregate workspace creations, weekly distinct authenticated viewers per board, separate anonymous loads, weekly sends and embed loads, and enabled publications divided by live boards. Record calculation histograms (median/p95), hits/eligible reads, cycle duration, and external successes/attempts and latency by workspace. Exclude secrets, response bodies and recipient identities.

Ship linked help articles for building, digest audiences and embedding. Validate partner beta by 2027-02-15, Cloud rollout by 2027-03-29 and self-managed 1.13 in April. Gate expansion on [acceptance results](quickstart.md). Roll back via workspace disable and worker drain, retaining additive schema and unsubscribe handling.

## Complexity Tracking

No constitution violations.
