# Implementation Plan: Report Dashboards

**Branch**: `001-report-dashboards` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-report-dashboards/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Report Dashboards adds, inside the bundled Data Explorer plugin and behind `data_explorer_dashboards_enabled` (off by default), a per-group dashboard of **tiles** built from admin-authored reports, kept fresh by background jobs, plus four ways for a tile's stored result to travel: scheduled **subscriptions** (personal message or email), **share links**, **intranet embeds** and dashboard **export / import**.

Technical approach, in one paragraph: eight new plugin tables hold dashboards, tiles, one stored result per tile, manager designations, subscriptions, recipients, share links and pending report requests. Stored results contain raw values only and are produced by running the report with no user, through the existing read-only, time- and row-limited runner. A single policy object (`TileAvailability`) decides at every view and delivery whether a tile may be served, from the report's *current* sharing; related-object cards are computed per audience at view time. New endpoints are classic controllers and `Service::Base` services under the existing `/g/:group_name/reports` prefix; sign-in-free pages (share, embed, manage, confirm) are server-rendered, script-free and addressed by unguessable tokens. A reconciler job makes withdrawals durable within minutes. The frontend adds a `group.reports.dashboard` route built from ui-kit primitives and FormKit.

Design detail: [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: Ruby (version pinned by the repository; Rails application) for the backend; JavaScript with Ember/Glimmer (`.gjs`) for the frontend; SCSS

**Primary Dependencies**: Existing only — Discourse core (Guardian, `Service::Base`, `ApplicationSerializer`, `RateLimiter`, `DistributedMutex`, Sidekiq jobs via `Jobs::Scheduled` / `Jobs::Base`, `PostCreator`, `Email::Sender`, `EmbeddableHost`, `GroupHistory`, `UploadCreator`), the Data Explorer plugin (`DataExplorer.run_query`, `Parameter`, `add_extra_data`, `CreateQuery`), ui-kit, FormKit, Chart.js through the existing `DataExplorerChart`. No new gems or npm packages

**Storage**: PostgreSQL (eight new `data_explorer_*` tables, jsonb for stored results and saved parameters); Redis for rate limits, refresh budget counter, per-tile mutex and usage counters

**Testing**: RSpec (`bin/rspec`: model, service, job, request and system specs with page objects), QUnit (`bin/qunit`: component and acceptance tests), `bin/lint`

**Target Platform**: Discourse server (Linux, multisite-capable) and the browsers Discourse supports; sign-in-free pages work without JavaScript

**Project Type**: Bundled plugin of a web application (Rails backend + Ember frontend in one repository)

**Performance Goals**: Dashboard with 12 tiles served in < 400 ms p95 with zero report executions (SC-001); results no older than ~15 minutes within a capacity of 200 refreshes per 15 minutes per site (FR-014); 95% of deliveries within 10 minutes of their slot (SC-009); stored results discarded within 5 minutes of access being withdrawn (FR-017; design target 2 minutes)

**Constraints**: Feature off ⇒ no new behaviour and no new address responds (FR-001); only admins author or share reports (FR-005); access evaluated at every view and delivery (FR-020); report runs keep today's read-only / 10 s timeout / row-limit safeguards (FR-016); existing report pages, List tab, admin Data Explorer and automations unchanged (FR-049); **no change to the JSON:API Kit** (repository rule); no core file changes planned

**Scale/Scope**: One dashboard per group, up to 24 tiles each by default (max 100); hundreds of tiles per site; up to 10 email-only recipients per subscription by default; 7 user stories, 49 functional requirements; roughly 8 models, ~25 services, 5 jobs, 6 controllers, 1 mailer, ~20 frontend components

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates below are taken from the repository's binding guidance (`CLAUDE.md`) and from the spec's two non-negotiable goals. If a constitution is ratified later, this section must be re-evaluated.

| # | Gate | Source | Pre-research | Post-design |
|---|------|--------|--------------|-------------|
| G1 | JSON:API Kit is not changed without its owner's request or approval | `CLAUDE.md`, `CODEOWNERS` | PASS | PASS — no Kit code or Kit resources are added or changed; new endpoints are classic controllers (research R2) |
| G2 | Business logic lives in `Service::Base` services, not controllers | `CLAUDE.md` Services | PASS | PASS — one service per write action; controllers only map outcomes to responses |
| G3 | Authorization through Guardian, checked per route and action, with scope limiting; state changes only by POST/PUT/DELETE with CSRF | `CLAUDE.md` Security | PASS | PASS — guardian methods for member / manager / owner; `TileAvailability` at every surface; manage-page changes are CSRF-protected POSTs |
| G4 | No XSS: escaped output, no raw HTML from data | `CLAUDE.md` Security | PASS | PASS — result cells are text on every surface; public pages are script-free server templates |
| G5 | Input validated server-side with length limits | `CLAUDE.md` Security | PASS | PASS — contracts with limits on titles, params, emails, import files |
| G6 | UI from ui-kit primitives, FormKit for forms, BEM CSS, translatable sentence-case strings, no empty backing classes | `CLAUDE.md` JavaScript and UI | PASS | PASS — see research R20 |
| G7 | Migrations follow the migration skill; queries avoid N+1 and are indexed | `CLAUDE.md` Database, Migrations | PASS | PASS — indexes listed in the data model; dashboard load preloads tiles + results |
| G8 | HTTP status conventions (204 / 200 / 201) | `CLAUDE.md` HTTP Response Codes | PASS | PASS — see contracts |
| G9 | Tests written with the RSpec and QUnit skills; lint run before hand-off | `CLAUDE.md` Testing, Commands | PASS | PASS — test layout below, commands in quickstart |
| G10 | Only admins author or share reports (spec G3 / FR-005) | spec | PASS | PASS — the only code paths that create a `Query` are the existing `CreateQuery` service called with an admin guardian (admin import, admin approval) |
| G11 | Withdrawing access works everywhere at once (spec G5 / FR-017–FR-020) | spec | PASS | PASS — view-time policy plus reconciler; no cached access decisions |
| G12 | Model types follow the server | `CLAUDE.md` Comments & Types | PASS | PASS — no existing serialized model gains attributes; contract notes the obligation if that changes |

No gate is violated; Complexity Tracking lists the deliberate deviations from the simplest design.

## Project Structure

### Documentation (this feature)

```text
specs/001-report-dashboards/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── member-api.md
│   ├── public-endpoints.md
│   └── dashboard-file-format.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

Everything is inside the existing plugin. New files unless marked *(edit)*.

```text
plugins/discourse-data-explorer/
├── plugin.rb                                   # (edit) guardian methods, event hooks, stats, stylesheet
├── config/
│   ├── settings.yml                            # (edit) three settings
│   ├── routes.rb                               # (edit) dashboard routes BEFORE /g/:group_name/reports/:id; public + admin routes
│   └── locales/{server,client}.en.yml          # (edit) strings
├── db/migrate/                                 # one migration per table
├── app/
│   ├── models/discourse_data_explorer/
│   │   ├── dashboard.rb
│   │   ├── dashboard_tile.rb
│   │   ├── dashboard_tile_result.rb
│   │   ├── report_manager.rb
│   │   ├── dashboard_subscription.rb
│   │   ├── dashboard_subscription_recipient.rb
│   │   ├── dashboard_share_link.rb
│   │   └── pending_report_request.rb
│   ├── controllers/discourse_data_explorer/
│   │   ├── dashboards_controller.rb            # show, layout, available reports, export, import
│   │   ├── dashboard_tiles_controller.rb       # CRUD, refresh, sharing, share links, embed
│   │   ├── dashboard_managers_controller.rb
│   │   ├── dashboard_subscriptions_controller.rb
│   │   ├── report_requests_controller.rb       # admin: list, approve, reject
│   │   └── public/                             # sign-in-free
│   │       ├── base_controller.rb              # headers, rate limits, generic not-available
│   │       ├── share_links_controller.rb
│   │       ├── embeds_controller.rb
│   │       └── subscription_management_controller.rb
│   ├── services/discourse_data_explorer/dashboards/
│   │   ├── create_tile.rb, update_tile.rb, destroy_tile.rb, reorder_tiles.rb, request_tile_refresh.rb
│   │   ├── designate_manager.rb, remove_manager.rb
│   │   ├── create_subscription.rb, update_subscription.rb, destroy_subscription.rb
│   │   ├── add_recipients.rb, update_recipient.rb, remove_recipient.rb
│   │   ├── request_colleague.rb, confirm_colleague.rb
│   │   ├── create_share_link.rb, revoke_share_link.rb
│   │   ├── enable_embed.rb, disable_embed.rb
│   │   ├── export.rb, preview_import.rb, apply_import.rb
│   │   └── approve_report_request.rb, reject_report_request.rb
│   ├── serializers/discourse_data_explorer/    # dashboard, tile, tile result, subscription, recipient, share link, report request
│   ├── jobs/
│   │   ├── scheduled/schedule_dashboard_tile_refreshes.rb    # every minute
│   │   ├── scheduled/reconcile_report_dashboards.rb          # every 2 minutes
│   │   ├── scheduled/deliver_due_dashboard_subscriptions.rb  # every 5 minutes
│   │   ├── regular/refresh_dashboard_tile.rb
│   │   └── regular/deliver_dashboard_subscription.rb
│   ├── mailers/discourse_data_explorer/subscription_mailer.rb
│   └── views/
│       ├── layouts/discourse_data_explorer/public.html.erb
│       └── discourse_data_explorer/public/     # share, embed, manage, confirm, not_available; mailer templates
├── lib/discourse_data_explorer/dashboards/
│   ├── tile_availability.rb                    # the one access/eligibility policy
│   ├── report_managers.rb                      # effective-manager check
│   ├── tile_parameters.rb                      # validation keyed by parameter
│   ├── tile_refresher.rb                       # run with no user, store raw result
│   ├── tile_result/rowset.rb                   # reading interface over a stored result
│   ├── audience_relations.rb, public_relations.rb
│   ├── safe_csv.rb, chart_svg.rb
│   ├── schedule.rb                             # next delivery time
│   ├── delivery_builder.rb                     # per-recipient content
│   ├── secret_token.rb                         # generate / digest
│   ├── file_format.rb                          # export/import schema v1
│   ├── publisher_cascade.rb                    # manager-loss rule
│   └── activity_log.rb                         # group history entries
├── assets/
│   ├── javascripts/discourse/
│   │   ├── group-reports-route-map.js          # (edit) dashboard route
│   │   ├── routes/group/reports/{index.js (edit), dashboard.js}
│   │   ├── templates/group/{reports.gjs (edit), reports/dashboard.gjs}
│   │   ├── components/report-dashboard/        # grid, tile, tile-number, tile-table, tile-chart, tile-placeholder,
│   │   │                                       # tile-form (FormKit), report-picker, subscription-form, recipients-list,
│   │   │                                       # sharing-panel, managers-panel, import-modal, tabs
│   │   ├── components/admin-report-requests.gjs
│   │   └── lib/report-dashboard-api.js         # ajax wrappers
│   └── stylesheets/report-dashboard.scss       # BEM block `report-dashboard`
├── admin/assets/javascripts/admin/templates/admin-plugins/show/explorer/requests.gjs
├── spec/
│   ├── fabricators/                            # dashboard, tile, result, subscription, recipient, share link, request
│   ├── models/, services/dashboards/, jobs/, lib/dashboards/
│   ├── requests/dashboards/                    # member API incl. role matrix
│   ├── requests/public/                        # share, embed, manage, confirm; indistinguishable responses; rate limits
│   ├── requests/dashboards_access_withdrawal_spec.rb   # User Story 2 across all four routes
│   └── system/report_dashboard_spec.rb (+ page_objects/)
└── test/javascripts/                           # component tests; acceptance: report-dashboard-test.js
```

**Structure Decision**: Single bundled plugin, following the layout the Data Explorer plugin already uses (`app/` autoloaded through the plugin engine, `lib/discourse_data_explorer/` for plain objects, `assets/javascripts/discourse/` for the frontend, `spec/` and `test/javascripts/` for tests). Dashboard code is grouped under a `dashboards/` sub-namespace in `lib/` and `app/services/` so the existing report code stays untouched and the feature can be reviewed, disabled or removed as a unit.

## Design overview

### Roles and authorization

Guardian additions in `plugin.rb` (thin wrappers over `Dashboards::ReportManagers`):

| Method | True when |
|--------|-----------|
| `can_see_report_dashboard?(group)` | existing `user_is_a_member_of_group?(group)` (member or admin) |
| `can_manage_report_dashboard?(group)` | effective report manager (data model) |
| `can_designate_report_managers?(group)` | admin or current group owner |

Controllers resolve the group, return 404 for a missing group or a non-member (never 403, so group existence is not disclosed), then pass the guardian to a service whose first step is a `policy`. The existing behaviour where a `nil` group reaches the guardian must not be copied.

### How a tile's data reaches anyone

```text
            ┌──────────── report's current state (hidden? shared with which groups? params?) ───────────┐
            ▼                                                                                            ▼
 scheduler ─▶ RefreshDashboardTile ─▶ TileRefresher (no user, read-only, 10 s, row limit) ─▶ TileResult (raw values)
                                                                                                   │
 every view / delivery ─▶ TileAvailability (state, visible_to?, public?) ─▶ AudienceRelations ─────┤
                                                                                                   ▼
   dashboard JSON (member guardian) │ PM (recipient guardian) │ share / embed / email (anonymous rules)
```

Nothing on the right-hand side is cached per person, and nothing depends on who built the tile (FR-010, FR-011, FR-015, FR-020).

### Withdrawal (User Story 2)

| Trigger | Immediate (view-time policy) | Durable (reconciler ≤ 2 min, or event fast path) |
|---------|------------------------------|--------------------------------------------------|
| Report unshared from group / hidden / deleted | Tile hidden from members; share, embed, CSV → generic; deliveries omit it | Stored result deleted |
| Saved params stop validating | Tile hidden; public routes → generic | Result deleted; `params_error` set |
| Person leaves group / suspended / deactivated / deleted | Dashboard 404; delivery skipped | Recipient rows and designation removed |
| Person stops being a manager | Manager endpoints 403; their links, embeds → generic; their email-only recipients skipped | Links revoked, embeds off, recipients paused, managers notified |
| Tile removed | — | Result, links, embed, tile subscriptions removed in the same transaction |

### Sign-in-free surfaces

Share page, embed, manage page and confirmation page share one base controller that sets the headers, applies rate limits and renders the single generic response; details in [contracts/public-endpoints.md](./contracts/public-endpoints.md). Token handling is in research R11.

### Import and report authorship

`PreviewImport` and `ApplyImport` share one planner. The only two places that turn file content into a report are `ApplyImport` when `guardian.is_admin?` and `ApproveReportRequest` (admin policy); both call the existing `CreateQuery` service. A spec asserts that a non-admin import leaves `Query.count` and the count of report executions unchanged (SC-006).

## Implementation phases

Ordered so each phase is independently testable and maps to the spec's priorities. Task breakdown is left to `/speckit-tasks`.

| Phase | Scope | Stories | Exit check |
|-------|-------|---------|------------|
| A. Foundations | Settings; migrations and models for dashboard, tile, result, manager; `ReportManagers`, `TileAvailability`, `TileParameters`, guardian methods; feature gate on every route | — | Model/lib specs; routes 404 with the flag off |
| B. Dashboard | Tile services and endpoints, layout, picker, refresh scheduler + job, refresh now, manager designation, activity log; frontend route, tabs, grid, tile renderers, tile form | US1 | Quickstart 1–3; SC-001 measurement |
| C. Withdrawal | Reconciler, event fast paths, publisher cascade skeleton; cross-surface withdrawal request spec (extended as later phases add surfaces) | US2 | Quickstart 4 for the dashboard surface |
| D. Member subscriptions | Subscription + recipient models, schedule, due-delivery job, PM delivery, manage link for account holders | US3 | Quickstart 5 |
| E. Manager subscriptions | Add recipients, email-only delivery through the mailer, manage page actions, Add a colleague + confirmation, recipient management UI | US4 | Quickstart 6; SC-005 manage-link tests |
| F. Share links | Share link model, services, public page, safe CSV, SVG charts, Sharing panel | US5 | Quickstart 7 |
| G. Embeds | Enable/disable, embed page, frame-ancestors, snippet UI | US6 | Quickstart 8 |
| H. Export / import | File format, export, preview/apply, pending requests, admin approval UI | US7 | Quickstart 9; SC-006 test |
| I. Hardening | Rate limits on every public route, indistinguishable-response tests, usage counters, system specs, lint | all | Full quickstart; `bin/lint --fix` clean |

Phase C is scheduled right after B on purpose: every later phase adds an outward route, and each must plug into the withdrawal spec in the same change that introduces it.

## Risks

| Risk | Mitigation |
|------|------------|
| A new surface forgets the availability check | One policy object; a shared request-spec example group that every surface must include; no serializer reads `TileResult` directly |
| Stored results linger after sharing is removed by a code path nobody thought of | Reconciler compares against live state rather than relying on callbacks |
| Embed CSP header overridden by middleware | Verified by request spec before the embed UI is built (research R13) |
| Refresh load on large sites | Budget counter, low-priority queue, 10 s statement timeout, per-tile mutex; capacity is a constant that can become a hidden setting |
| Add a colleague used to send unsolicited mail | Generic answer, 3 per recipient per day, per-IP limit, pending rows count toward the limit, managers notified |
| Token columns readable through a report | Columns added to Data Explorer's sensitive list; share-link tokens stored as digests only |
| Spec decisions 1–8 and the items in research "Decisions needing sign-off" are reversed after review | Each is isolated behind one service or policy method; noted in research |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. The entries below record where the design is deliberately more than the simplest thing that could work.

| Deviation from simplest design | Why Needed | Simpler Alternative Rejected Because |
|--------------------------------|------------|-------------------------------------|
| New PostgreSQL result table instead of the existing Redis result cache | Results must persist, be discardable on demand and be independent of any person's permissions (FR-013, FR-015, FR-017) | The Redis cache is keyed and rendered per user, expires, and is only written when a person runs a report |
| Related-object cards computed per audience on every view | FR-011 forbids showing a viewer more than they would see themselves | Storing rendered cards once would bake in one person's permissions |
| View-time policy **and** a reconciler job | Immediate cut-off plus guaranteed deletion of data at rest within 5 minutes | Callbacks alone miss write paths; a job alone is not immediate |
| Server-rendered, script-free public pages with SVG charts | FR-034 (no other part of the forum exposed) and sites that require sign-in | An anonymous Ember route would ship the application shell and redirect to login on private sites |
| Classic controllers beside the plugin's JSON:API admin endpoints | Non-CRUD actions and token pages are outside what the Kit provides, and the Kit may not be changed without its owner | Extending the Kit is not permitted here; see research R2 for how to request it |
| Two-step import (preview, then apply with the same file) | FR-041 requires a confirmation that lists effects before anything changes | A single-step import cannot show the plan first; server-side staging adds state to clean up |
