# Implementation Plan: Workspace Dashboards (Custom Dashboards, Scheduled Digests & Sharing)

**Branch**: `001-workspace-dashboards` (name recorded by setup-plan; no branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workspace-dashboards/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a workspace-scoped **Dashboards** feature to Plane: named dashboards built from Plane-data widgets (Number, Bar, Line, Pie/Donut, Table) and one External metric widget, shared with workspace members and guests, with scheduled email digests (including external recipients), and with optional public pages and wiki embeds that show charts only.

Technical approach, grounded in the existing repository:

- **Backend (`apps/api`, Django 5.2 + DRF, Celery)**: new `dashboard` models in `plane/db/models/dashboard.py`, a `plane/app` REST surface under `/api/workspaces/<slug>/dashboards/...`, and anonymous read endpoints for public pages and embeds served from the existing `plane/space` surface. Widget data is computed by reusing the Analytics query builders (`plane/utils/build_chart.py`) over a per-viewer project set derived from `ProjectMember`, exactly as `DefaultAnalyticsEndpoint` does today.
- **Caching**: in-app results cached in Redis (`django_redis`, already configured) for 10 minutes, keyed by widget version, settings, date range, time zone and viewer project scope. Public pages, embeds and digests read an owner-view snapshot stored in PostgreSQL and refreshed by a Celery beat job, so the public hot path does not compute on request (FR-042).
- **Outbound HTTP for External metric widgets**: reuse `plane/utils/url_security.py` (`pinned_fetch_following_redirects`, `read_capped_body`) and `plane/utils/ip_address.py` (`validate_url`, `resolve_and_validate`). One deviation is required: `resolve_and_validate` lets an `allowed_ips` entry override the block check, which would let an admin reach loopback or link-local addresses. The dashboard fetch wrapper therefore rejects loopback, link-local, unspecified and multicast addresses before consulting Internal sources (FR-022 and the "never reachable" assumption).
- **Digests**: a Celery beat job dispatches due digests every minute; a per-recipient email task renders an HTML email with light-theme chart images and CSV attachments. Chart images are rendered server-side with **matplotlib (Agg)**, a new pinned dependency, because the repository has no server-side chart renderer (see research.md, R-4).
- **Frontend**: dashboard list, builder and viewer in `apps/web` (React Router, MobX store in `apps/web/store/`, recharts already used in `apps/web` and `packages/blocks`). Reusable Plane-specific widget renderers go in `packages/blocks` (subpath import `@plane/blocks/dashboards`); primitives come from `@makeplane/propel`. The public page and embed route live in `apps/space`.
- **Feature flag**: a workspace-level `dashboards` flag stored in a small `WorkspaceFeatureFlag` table, plus two instance-level switches (public dashboards, external metric widgets) added to `plane/utils/instance_config_variables`, both default on (research.md, R-6).

Decisions taken without a stakeholder (the spec is marked as decided-without-answer): all are recorded in research.md under "Decisions taken in planning" and are reversible.

## Technical Context

**Language/Version**: Python 3.12 (`requires-python >=3.12,<3.13`) for `apps/api`; TypeScript with React 18+ / React Router for `apps/web` and `apps/space`.

**Primary Dependencies**: Backend: Django 5.2.17, Django REST Framework 3.18.3, Celery 5.5.3, django_celery_beat 2.9.0, django_redis, cryptography 50.0.0 (existing), requests with the existing `PinnedIPAdapter`; **new**: `matplotlib` (pinned via `uv add matplotlib==<version>`, Agg backend only). Frontend: MobX stores, recharts (existing), `@makeplane/propel` primitives, `@plane/blocks` composites, `@plane/i18n` strings.

**Storage**: PostgreSQL (new `dashboard_*` tables, see data-model.md); Redis (existing cache backend) for the 10-minute in-app result cache; no object storage needed (digest CSV attachments and PNGs are generated per send and not persisted).

**Testing**: Backend: pytest in `apps/api`, run through `docker-compose-test.yml` (markers `unit`, `contract`, `integration`; conventions in `apps/api/plane/tests/TESTING_GUIDE.md`). Frontend: the existing per-package test setup of `apps/web`, `apps/space` and `packages/blocks` (confirm the runner per package during implementation). Migrations: `makemigrations` and the `migrations_lockfile.txt` check (`migration-check.yml`).

**Target Platform**: Linux containers (Docker compose: web :3000, admin :3001, space :3002, live :3100, API :8000 with Celery worker and beat).

**Project Type**: Web application (multi-app pnpm/turbo monorepo) with Django API and Celery background workers.

**Performance Goals** (from spec SC-002, SC-003, SC-005, SC-008, SC-010): 12-widget dashboard loads < 800 ms p95 with 300 concurrent openers in one minute; ≥ 90% of Monday 09:00 widget views served from computed results; embedded dashboards < 300 ms p95; Test connection returns within 10 s; 20,000 active dashboards refreshed within 5 minutes.

**Constraints**: Per-widget results reused ≤ 10 min (FR-017); external fetch timeout 10 s and response cap 1 MB (FR-023); redirects re-validated per hop (FR-020); loopback and link-local never reachable (FR-022); digest due within 2 min (FR-030); limits: 24 widgets per dashboard, 5 digests per dashboard, 20 external recipients per digest, 50 Table rows, 4 KB Test-connection excerpt; embed codes valid 365 days; public pages never expose work-item titles, comments or contact details (FR-038); header values never returned to viewers (FR-025); migrations must not change existing Analytics data (spec Assumptions).

**Scale/Scope**: Up to 20,000 active dashboards platform-wide (SC-010); up to 24 widgets and 5 digests per dashboard; digests up to 20 external plus workspace recipients each; six user stories, 48 functional requirements, 7 success criteria with measurable targets.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders such as `[PRINCIPLE_1_NAME]` are present, and no version is ratified). No principle or governance rule can therefore be enforced as a gate.

Practical gates taken from `AGENTS.md`, which is the repository's enforced guide, are evaluated below:

| Gate (AGENTS.md) | Status | How this plan satisfies it |
|---|---|---|
| Use `workspace:*` / `catalog:` for internal and external JS deps | PASS | No new JS dependency is planned; recharts and propel are reused. |
| Primitives from `@makeplane/propel`; Plane-specific composites in `@plane/blocks` (subpath imports) | PASS | Widget renderers go to `packages/blocks` under `@plane/blocks/dashboards`. |
| MobX stores in `apps/web/store` (and `apps/space/store` for public) | PASS | `dashboard.store.ts` in `apps/web/store`; public view state in `apps/space/store`. |
| Backend deps via uv: declared in `pyproject.toml`, pinned in `uv.lock`, both committed; uv version unchanged | PASS (planned) | Only `matplotlib` is added, with `uv add matplotlib==<v>` and the lock committed. `required-version` stays `0.12.21`. |
| Migrations generated with `makemigrations -n <name>`; `migrations_lockfile.txt` committed, never hand-edited | PASS (planned) | One migration set in the `db` app, lockfile updated by the command. |
| Every feature has unit tests; use each package's test framework | PASS (planned) | Test plan in quickstart.md and the test-first tasks to follow in tasks.md. |
| i18n: `en` is source of truth; every locale has the same keys; `pnpm --filter=@plane/i18n sync:check` | PASS (planned) | New `dashboards` namespace added via the `translate` skill. |
| New `.py`, `.ts`, `.tsx` files carry the `COPYRIGHT.txt` header | PASS (planned) | Applied to every new source file. |
| Open PRs against `preview` | N/A at this step | Not part of planning. |
| Spec security rules: SSRF, public data boundary, secret handling | PASS (planned, with one flagged risk) | See Risks in research.md (R-9): digest CSVs to external recipients contain work-item titles, as FR-029 requires. |

**Result**: No gate failed. No Complexity Tracking entry is required, except as noted below.

**Post-design re-check**: Same result. The design adds 11 models (data-model.md), one module per concern, and no new service or process beyond the existing Celery worker and beat. Matplotlib is the only new runtime dependency, and it is justified in research.md R-4.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-dashboards/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/               # Phase 1 output
│   ├── app-api.md           # Workspace/app REST contract (authenticated)
│   ├── public-and-embed.md  # Anonymous public page and embed contract
│   └── digest-email.md      # Digest email and unsubscribe contract
├── checklists/
│   └── requirements.md      # Spec quality checklist (from /speckit-specify)
└── tasks.md                 # Phase 2 output (/speckit-tasks; NOT created here)
```

### Source Code (repository root)

```text
apps/api/
├── plane/
│   ├── db/
│   │   ├── models/dashboard.py                  # Dashboard, DashboardMember, DashboardWidget,
│   │   │                                        # DashboardSnapshot, DashboardDigest,
│   │   │                                        # DashboardDigestRecipient, DashboardDigestDelivery,
│   │   │                                        # DashboardPublicLink, DashboardActivity,
│   │   │                                        # DashboardWorkspaceSettings, WorkspaceFeatureFlag
│   │   │                                        # (11 models; see data-model.md)
│   │   └── migrations/                          # one new migration set (makemigrations -n dashboards_init)
│   ├── utils/
│   │   ├── dashboards/
│   │   │   ├── policy.py                        # access + role matrix (FR-043, FR-044); visible project set
│   │   │   ├── query.py                         # Plane-data widget compute; reuses build_chart.py
│   │   │   ├── cache.py                         # 10-minute Redis result cache keyed by scope (FR-017)
│   │   │   ├── snapshot.py                      # owner-view snapshot read/write for public, embed, digest
│   │   │   ├── external_fetch.py                # External metric fetch: pinned, capped, redirect-checked
│   │   │   ├── embed_token.py                   # signed embed codes, 365 days, link_version check
│   │   │   ├── charts_png.py                    # matplotlib Agg light-theme PNG rendering
│   │   │   └── csv_export.py                    # ID, title, state, assignee, due date (FR-015)
│   │   ├── build_chart.py                       # existing; reused (may need measure/field extension)
│   │   ├── url_security.py                      # existing; reused for external fetch
│   │   └── ip_address.py                        # existing; reused (validate_url, is_blocked_ip)
│   ├── app/
│   │   ├── serializers/dashboard.py
│   │   ├── views/dashboard/
│   │   │   ├── dashboard.py                     # CRUD, duplicate, transfer, delete
│   │   │   ├── members.py                       # editors/viewers, access setting
│   │   │   ├── widget.py                        # widget CRUD, reorder, layout, run
│   │   │   ├── external.py                      # Test connection, external metric value
│   │   │   ├── digest.py                        # digests, Send now, delivery records
│   │   │   ├── public.py                        # enable/disable/rotate public link, copy embed
│   │   │   └── settings.py                      # Internal sources, Allow public dashboards, flag
│   │   └── urls/dashboard.py                    # registered under workspace URLs
│   ├── space/
│   │   ├── views/dashboard.py                   # anonymous public page + embed read endpoints
│   │   └── urls/dashboard.py
│   ├── bgtasks/
│   │   ├── dashboard_digest_task.py             # dispatch_due_digests + send_digest_to_recipient
│   │   ├── dashboard_refresh_task.py            # refresh snapshots and widget results (batched)
│   │   ├── dashboard_external_task.py           # refresh due External metric widgets
│   │   └── dashboard_activity_task.py           # activity records (optional async)
│   ├── celery.py                                # beat_schedule entries added (digest, refresh, external)
│   ├── templates/emails/dashboards/
│   │   ├── digest.html                          # digest body (+ unsubscribe link)
│   │   └── digest.txt
│   ├── utils/instance_config_variables/core.py  # ENABLE_PUBLIC_DASHBOARDS, ENABLE_EXTERNAL_METRIC_WIDGETS
│   └── tests/
│       ├── unit/dashboards/                     # policy, query, cache, url guards, token, csv, png
│       ├── contract/dashboards/                 # REST and public response shapes (no titles in public)
│       └── integration/dashboards/              # end-to-end compute with guests, digests, public
apps/web/
├── app/(all)/[workspaceSlug]/(projects)/dashboards/   # list, builder, viewer, presentation mode
├── store/dashboard.store.ts                          # MobX store (list, detail, widgets, filters)
├── components/dashboards/                            # page-level composition
└── i18n usage via @plane/i18n namespace `dashboards`
apps/space/
├── app/dashboards/[publicSlug]/                      # read-only public page (no chrome, no drill-in)
└── app/embed/dashboards/[embedToken]/                # iframe embed route
packages/blocks/src/dashboards/                        # NumberWidget, BarWidget, LineWidget,
                                                       # PieWidget, TableWidget, ExternalMetricWidget
                                                       # (subpath export @plane/blocks/dashboards)
packages/i18n/src/locales/<lang>/dashboards.json   # new namespace; en is source of truth
```

**Structure Decision**: Follow the existing Plane layering. Models in `plane/db/models`, authenticated endpoints in `plane/app` (the same place as Analytics), anonymous read endpoints in `plane/space` (the same place as deploy boards), background work in `plane/bgtasks` with schedules in `plane/celery.py`, shared logic in `plane/utils/dashboards/`, and UI in `apps/web` with reusable widgets in `packages/blocks`. No new service, process or container is added. Public and embed pages live in `apps/space`, which already serves anonymous deploy boards.

## Phasing (for tasks.md; not a task list)

1. **Foundation**: models and migration, workspace feature flag, instance switches, policy module, project-visibility helper extracted from the Analytics rule, dashboard CRUD and access settings, activity records. Covers FR-001–FR-004, FR-043–FR-047.
2. **Plane-data widgets and in-app viewing**: widget CRUD and layout (12-column grid, ≤ 24 widgets), query over Analytics builders, Redis result cache with widget-version invalidation, widget renderers, dashboard and widget filters, drill-in, Table limit 50, CSV and PNG download. Covers US1, FR-005–FR-017.
3. **Sharing and guests**: Private, Specific people, Workspace access; guest visibility; editor and viewer roles; ownership transfer and removal handoff. Covers US2.
4. **External metric widget**: fetch module, Internal sources, Test connection, last-good-value badge, header secrecy. Covers US3, FR-018–FR-025.
5. **Digests**: schedule evaluation with DST handling, recipient model, CSV and PNG generation, per-recipient send, Send now, unsubscribe, delivery records. Covers US4, FR-026–FR-033.
6. **Public page and embeds**: public link lifecycle (enable, disable, rotate), signed embed codes with 365-day expiry, owner-view snapshots, anonymous read endpoints, no-title data boundary. Covers US5, FR-034–FR-041.
7. **Duplicate and presentation mode**: duplicate with the copy rules; presentation mode with 5-minute refresh. Covers US6, FR-008, FR-009.
8. **Hardening and rollout**: metrics (FR-048), help-center articles, i18n sync, load test against SC-002, SC-003, SC-005, SC-010; security review of the digest CSV decision (R-9) before GA.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violation of an enforced gate. Two deliberate departures from existing patterns are recorded here for review:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New Python dependency `matplotlib` | Digest pictures need server-side rendering (FR-028) and the repo has no renderer | A headless browser (Playwright/Chromium) would add a large runtime to the worker image and is slower; client-side capture needs a browser, which a scheduled job does not have |
| A dedicated `DashboardActivity` table instead of an existing feed | The spec requires dashboard events in "the workspace activity feed" (FR-010, FR-045), but the repo only records per-issue activity and page versions | Writing dashboard events into `IssueActivity` would require a fake issue; the per-issue model is not workspace-scoped |
