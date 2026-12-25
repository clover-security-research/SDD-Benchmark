# Implementation Plan: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Branch**: `001-custom-dashboards` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-custom-dashboards/spec.md`

## Summary

People in a workspace build dashboards from Plane data and external metrics, co-edit them, email them on a schedule, and publish or embed them. The hard part is that one dashboard is seen by people with different access, and by outsiders.

The design rests on four decisions:

1. **Every figure is computed for a data scope.** Stored results are keyed by a fingerprint of what the viewer may see, so equal access shares a result and different access never does.
2. **Each audience has its own output.** Public pages use a separate allow-list serializer and separate routes, not a trimmed app payload.
3. **Public state is checked on every request.** Links and embed codes point at a share record that is replaced, never reactivated.
4. **External fetches extend the existing pinned HTTP client**, adding an address policy, per-hop header control and a total deadline.

Backend work is in `apps/api`. The interface is in `apps/web`, public pages in `apps/space`, instance switches in `apps/admin`, and image rendering in `apps/live`.

## Technical Context

**Language/Version**: Python 3.12, TypeScript (strict), Node 22

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 with django-celery-beat, `requests`, `cryptography`. React 19, React Router 8, MobX, SWR, `@makeplane/propel`, `@plane/blocks` charts (Recharts 2), `sharp`. One new package: `react-grid-layout`. No new Python packages.

**Storage**: PostgreSQL (13 new tables), Redis/Valkey for results, locks, rate limits and digest snapshots. Nothing in object storage.

**Testing**: pytest in Docker (`unit` and `contract`). Vitest in `packages/utils` (added), `packages/blocks` and `apps/live`. `apps/web` and `apps/space` have no test runner, so their logic goes in tested packages.

**Target Platform**: Linux containers; Plane Cloud and self-managed (CLI and all-in-one)

**Project Type**: Web application in a pnpm/Turborepo monorepo with a Django API

**Performance Goals**: 12-widget dashboard p95 under 800 ms with 300 openings per minute; 90% of widget views from storage at peak; embed figures p95 under 300 ms; 20,000 dashboards refreshed within 5 minutes; 99% of digests within 2 minutes

**Constraints**: Figures at most 10 minutes old. Access changes apply on the next request. External fetches limited to 10 seconds and 1 MB. Self-managed workers must need no new process.

**Scale/Scope**: 20,000 active dashboards, 24 widgets and 5 digests each; about 40 API routes, 3 public pages, 22 languages

No open clarifications remain. Decisions are recorded in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The rules in `AGENTS.md` are used instead.

| Rule | Before research | After design |
|---|---|---|
| Existing structure, naming and state conventions | Pass | Pass: models, views, urls, tasks, stores and services go in their usual folders |
| Internal packages `workspace:*`, external `catalog:` | Pass | Pass: `react-grid-layout` is added to the catalog |
| Unit tests for all features, using each package's framework | Pass | Pass: `@plane/utils` gains the catalog's Vitest |
| Primitives from propel, composites in `@plane/blocks` | Pass | Pass |
| Migration generated, lockfile committed with it | Pass | Pass: one migration |
| All locales have the same keys; use the `translate` skill | Pass | Pass: new `dashboard` namespace in all 22 |
| Copyright header on new source files | Pass | Pass |

No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-custom-dashboards/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── app-api.md              # Signed-in API
│   ├── public-api.md           # Public pages, embeds, unsubscribe
│   └── external-metrics.md     # Outbound fetch rules, image rendering
├── checklists/requirements.md
└── tasks.md                    # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/dashboard.py                     # new
├── db/migrations/0126_dashboards.py           # generated, with migrations_lockfile.txt
├── app/
│   ├── permissions/dashboard.py               # new: effective role, required capability
│   ├── serializers/dashboard.py               # new: one serializer per audience
│   ├── views/dashboard/                       # new: base, sharing, public, widget, result,
│   │                                          #      source, digest, settings
│   └── urls/dashboard.py                      # new
├── space/
│   ├── serializer/dashboard.py                # new: public allow-list
│   ├── views/dashboard.py                     # new: public, embed, unsubscribe
│   └── urls/dashboard.py                      # new
├── utils/dashboards/                          # new
│   ├── scope.py                               # DataScope, coverage
│   ├── config.py                              # widget settings and filter validation
│   ├── query.py                               # single query builder
│   ├── results.py                             # stored results, single flight
│   ├── sharing.py                             # share and embed validation
│   ├── source.py                              # external metric fetch, masking, value path
│   ├── schedule.py                            # next digest run
│   └── metrics.py
├── utils/url_security.py, utils/ip_address.py # optional address policy, headers per hop, deadline
├── bgtasks/
│   ├── dashboard_refresh_task.py              # new: warming, owner sweep
│   ├── dashboard_source_task.py               # new
│   ├── dashboard_digest_task.py               # new
│   └── dashboard_notice_task.py               # new: owner and admin emails
├── throttles/dashboard.py                     # new
├── middleware/logger.py                       # redact tokens in public paths
├── celery.py, settings/common.py              # schedule, imports, new settings
├── license/                                   # configuration keys, validation, workspace switch
└── tests/{unit,contract}/                     # new test files
apps/api/templates/emails/dashboards/          # new: digest, notices

apps/web/
├── app/(all)/[workspaceSlug]/(projects)/dashboards/                  # list, detail
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/
├── components/dashboards/                     # grid, widgets, editor, sharing, digests, present
├── store/dashboard.store.ts                   # replaces the unused store
├── hooks/store/use-dashboard.ts
└── services/dashboard.service.ts

apps/space/
├── app/routes.ts                              # instance provider moves to a layout route
├── app/dashboards/, app/embed/, app/digests/  # new
└── components/dashboards/

apps/admin/app/(all)/(dashboard)/dashboards/   # new: switches and ranges
apps/live/src/controllers/widget-image.controller.ts   # new
apps/live/Dockerfile.live                      # fonts

packages/
├── types/src/dashboard.ts                     # replaces unused home-dashboard types
├── constants/src/                             # sidebar, settings, reserved slugs, limits
├── utils/src/dashboards/                      # SVG renderer, layout, formatting; Vitest
├── blocks/src/charts/                         # optional item click
└── i18n/src/locales/*/dashboard.json          # 22 languages, namespace registered

deployments/{cli,aio}/community/               # LIVE_BASE_URL, new settings, fonts for AIO
```

**Structure Decision**: Extend the existing apps and packages. No new app, service or queue is required. Dashboard logic shared by views, public views and tasks lives in `plane/utils/dashboards/`, so all three use the same scope and query code.

## Delivery Order

Each phase can ship behind the per-workspace switch.

| Phase | Content | Depends on |
|---|---|---|
| 0. Foundation | Models, migration, feature switch, effective role, capability declaration and its route test | None |
| 1. Build and view (US1, P1) | Scope, query builder, stored results, grid, widgets, filters, drill-in, CSV, sidebar item | 0 |
| 2. Share and co-edit (US2, P1) | Sharing, coverage rule, transfer, conflict handling, activity | 1 |
| 3. Images and digests (US3, P2) | SVG renderer, `apps/live` endpoint, scheduler, delivery, unsubscribe page | 2 |
| 4. Public and embed (US4, P2) | Share records, public serializer, `apps/space` routes, headers, throttles, log redaction | 2, and the SVG renderer from 3 |
| 5. External metrics (US5, P2) | HTTP client extension, source settings, refresh, internal sources, admin page | 2 |
| 6. Present, duplicate, PNG (US6, P3) | Presentation mode, duplicate, Download PNG | 2, and the SVG renderer from 3 |
| 7. Release | Warming at scale, measurement, load gates, translations, deployment files, security review | All |

Phases 3, 4 and 5 can run in parallel once the SVG renderer is done. If one of them ships before the external widget exists, its output code must already handle the `external` type. Duplicate must handle digests, shares and tokens whichever order they land in.

## Key Risks and Controls

Each control needs an automated test named for the requirement.

| Risk | Control | Requirements |
|---|---|---|
| A viewer gets figures from the owner's stored result | Scope fingerprint in every key; workspace timezone for dates; test opens as owner, then immediately as others | FR-013, FR-014, SC-007 |
| An editor extracts data through digests, public pages or widget settings | Coverage rule on save, filters, digests and payload | FR-015 to FR-017, FR-041 |
| A new route has no permission check | Each view declares a capability; a test walks all routes | FR-004 to FR-006 |
| Owner-only fields changed through the general update | Explicit field list; unknown fields refused | FR-005 |
| Public output leaks content | Separate serializer, exact key-set test, no public routes for other actions, table rows never loaded | FR-050 to FR-052, SC-008 |
| Embeds outlive "public access off" | Share record checked every time; new record on each re-enable | FR-053 to FR-055, SC-009 |
| Tokens recorded in logs or sent as referrer | Path redaction, `no-referrer` | FR-048 |
| Requests reach internal systems | Address policy on every hop, connection to the checked address, always-blocked list | FR-031 to FR-034, SC-010 |
| Stored token sent elsewhere or shown | Header only for the saved origin; masking before cutting; write-only field; failed encryption is an error | FR-028 to FR-030, FR-035 |
| Duplicate or missing digests | Unique run and delivery rows; uncertain sends not repeated | FR-044, SC-006 |
| Former owner's link revives | Eligibility checked per request and made permanent by a sweep | FR-046, FR-055 |
| Limits passed by parallel requests | Count under a lock on the dashboard; atomic rate counters | FR-009, FR-035, FR-038, FR-043 |
| Changes to shared code break webhooks, link previews or published boards | New arguments default to today's behaviour; existing tests stay unmodified; provider move checked on existing boards | Out-of-scope rule |

## Operational Changes

- **New settings**: `DASHBOARDS_DEFAULT_ENABLED` (on), `DASHBOARD_TASK_QUEUE` (existing queue), `DASHBOARD_WARM_SCOPES` (3). `LIVE_SERVER_SECRET_KEY` becomes a Django setting.
- **`LIVE_BASE_URL`** must be set for API and workers. Without it, digests are sent without images.
- **Scheduled tasks**: digests, external sources and metric flush every minute; warming and owner sweep every 5 minutes; delivery clean-up daily.
- **Proxies**: operators who add their own framing headers must exclude `/spaces/embed/`. Document this in the embed help article.
- **Rollback**: turn the feature off per workspace. The migration only adds tables.

## For Review

These were decided without an owner and are cheap to change now:

1. Public pages show no dashboard name, because FR-050 does not list it.
2. Digest CSVs contain the rows the table shows (up to 50), not every matching item.
3. The project picker also leaves out projects where the editor sees less than the owner.
4. An email with an unknown delivery outcome is not resent, so on rare failures someone may miss one.
5. An editor can use a stored token to read other paths on the same server, as US5 scenario 3 allows.
6. Dashboard notices go by email only, because the inbox shows only work-item notifications.
7. SC-002, SC-003 and SC-005 are unproven until the load checks run.

## Complexity Tracking

No constitution violations to justify.
