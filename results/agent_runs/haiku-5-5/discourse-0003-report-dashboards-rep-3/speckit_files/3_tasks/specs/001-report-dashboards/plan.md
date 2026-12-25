# Implementation Plan: Report Dashboards

**Branch**: `001-report-dashboards` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-report-dashboards/spec.md`

**Note**: Produced by `/speckit-plan`. Phase 0 decisions are in [research.md](./research.md), entities in [data-model.md](./data-model.md), HTTP and page contracts in [contracts/](./contracts/), and validation steps in [quickstart.md](./quickstart.md).

## Summary

Report Dashboards adds a per-group dashboard of tiles to the existing Data Explorer (DE) plugin in `plugins/discourse-data-explorer`. Each tile is one saved DE report with saved parameters, a visualization and a size. The dashboard reads **stored tile results** that a background job produces, so opening a dashboard, share link or embed never runs a report (FR-008, SC-002).

The central technical decision is one **tile access rule** (`DiscourseDataExplorer::Dashboards::TileAccess`). Every surface (dashboard, subscription delivery, share link, embed) evaluates it at request or delivery time. Revocation therefore takes effect on the next request without relying on cache invalidation or event timing (FR-012, SC-003). Background events only clean up data and write logs.

The feature is gated by `data_explorer_dashboards_enabled` (default off). Existing DE behaviour, existing recurring-report automations and the existing JSON:API Kit resources are not changed.

Three spec conflicts forced decisions that the PM and security owner must confirm before beta. They are listed in [research.md](./research.md) under *Spec conflicts*. The most important is that a non-admin import **cannot create new reports from file SQL**. That is required by FR-015, which forbids managers from writing SQL or sharing reports with groups.

## Technical Context

**Language/Version**: Ruby (Rails, as used by the repository) for the server; JavaScript and TypeScript-compatible `.gjs` templates for the client (Ember, as used by the repository)

**Primary Dependencies**: Discourse core services (`Service::Base`, `Guardian`, `GroupActionLogger`, `PostCreator`, `Email::Sender`, `RateLimiter`), the existing DE plugin (`QueryRunner`, `ResultFormatConverter`, `Query`, `QueryGroup`, `QueryTag`), the existing JSON:API Kit used by the plugin's controllers, `EmbeddableHost`, and the site-wide frame-ancestors CSP

**Storage**: PostgreSQL. Eight new plugin tables (see [data-model.md](./data-model.md)). One core change: new `GroupHistory` action values. Redis is used only for rate limiting and the refresh budget counter.

**Testing**: RSpec (`bin/rspec`) for models, services, jobs, request specs and system specs. QUnit (`bin/qunit`) for components and acceptance tests. Test layout follows the existing plugin spec directories.

**Target Platform**: Discourse web server (Puma), Sidekiq background jobs, and modern browsers. Public share and embed pages must work without the Ember application or sign-in.

**Project Type**: Web application feature inside an existing plugin (server + Ember client + public server-rendered pages)

**Performance Goals**: A 12-tile dashboard with stored results loads in under 400 ms at p95 (SC-001). Opening a surface runs zero reports (SC-002, verified by test). Tile refresh is capped at 200 per site per 15 minutes (FR edge case), with about 67 scheduled per 5-minute run.

**Constraints**: No report runs on view. Results are at most about 15 minutes old under normal conditions. The DE 10-second query limit applies. Stored tile result payload is capped at 500 KB. Dashboard payload is capped at 24 tiles. Subscription deliveries include at most 100 rows per table. Email-only recipients are at most 10 per subscription. The manage link is a credential and must not be logged or placed in GroupHistory.

**Scale/Scope**: Per site: groups with reports (typically tens to low hundreds), at most 24 tiles per dashboard, subscriptions per dashboard unbounded but recipients bounded per subscription, and refresh throughput capped as above.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` still contains the **unfilled template** (`[PRINCIPLE_1_NAME]` placeholders). It therefore defines no ratified principles and cannot produce hard gates. This check uses the repository's `CLAUDE.md` as the governing standard instead. The plan is recorded in `research.md` under *Constitution status*.

| Gate (source: CLAUDE.md) | Status | How the plan meets it |
|---|---|---|
| Do not change JSON:API Kit without owner approval (CODEOWNERS: `/lib/json_api_kit/` owned by `@Flink`) | PASS | No Kit change. Endpoints use the Kit only where its existing API fits. Anything else uses plain plugin controllers. See research R2. |
| UI from ui-kit primitives (`d-*`), FormKit for forms, BEM CSS | PASS (planned) | Dashboard grid, tile editor, subscription and sharing modals use `d-*`, FormKit and BEM. No hand-rolled controls. |
| Business logic in services, not controllers | PASS (planned) | Every write goes through `Service::Base` services in `app/services/discourse_data_explorer/dashboards/`. |
| Guardian for authorization, no ad hoc checks | PASS (planned) | New `guardian` helpers in `plugin.rb` follow the existing `user_can_access_query?` pattern. `TileAccess` is the single rule for result visibility. |
| Migrations follow `.skills/discourse-migration` | PASS (planned) | Create-table migrations only, with indexes and no table locks on existing core tables. |
| Site settings in `settings.yml` for plugins | PASS | Four settings listed in [data-model.md](./data-model.md#site-settings). |
| HTTP codes: 201 create, 204 delete, 200 confirm | PASS | Specified per endpoint in [contracts/dashboard-api.md](./contracts/dashboard-api.md). |
| XSS: escaped `{{ }}`, no `innerHTML`, sanitized titles | PASS (planned) | Public ERB pages escape all values. Share and embed charts are inline SVG generated from escaped values, not from HTML. |
| Strings in sentence case and translatable | PASS (planned) | All strings go into `client.en.yml` and `server.en.yml`. |
| No plugin names or libraries in core comments | PASS (planned) | The only core change is `GroupHistory` action values. Its comments describe the mechanism. |
| Plugins cannot import npm modules directly | PASS | No new npm dependency. Charts reuse the existing `data-explorer-chart.gjs`. |
| Activity-log writes for auditable actions (FR-044) | PASS (planned) | Writes go through `GroupActionLogger` with the acting user. |

**Result**: No violations that block planning. Three items are carried into *Complexity Tracking* as justified deviations from simpler options.

## Project Structure

### Documentation (this feature)

```text
specs/001-report-dashboards/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions, alternatives, spec conflicts
├── data-model.md        # Phase 1 output: tables, fields, rules, state, settings
├── quickstart.md        # Phase 1 output: runnable validation scenarios
├── contracts/           # Phase 1 output
│   ├── dashboard-api.md          # JSON endpoints for dashboards, tiles, subscriptions, share links, import/export
│   ├── public-pages.md           # Signed-out share page, embed page, manage page
│   └── dashboard-file.md         # <group>.dcdashboard.json format, version 1
├── checklists/
│   └── requirements.md  # Created by /speckit-specify
└── tasks.md             # Created by /speckit-tasks (not created by /speckit-plan)
```

### Source Code (repository root)

The feature lives entirely inside the existing DE plugin, plus one core model change.

```text
plugins/discourse-data-explorer/
├── plugin.rb                                    # Register settings, guardian helpers, jobs, events, GroupHistory hooks
├── config/
│   ├── settings.yml                             # data_explorer_dashboards_enabled and limits
│   ├── routes.rb                                # JSON API routes and public page routes
│   └── locales/{client,server}.en.yml           # Strings
├── db/migrate/                                  # 8 create-table migrations (see data-model.md)
├── app/
│   ├── models/discourse_data_explorer/
│   │   ├── dashboard.rb
│   │   ├── dashboard_tile.rb
│   │   ├── dashboard_tile_result.rb
│   │   ├── report_manager.rb
│   │   ├── dashboard_subscription.rb
│   │   ├── subscription_recipient.rb
│   │   ├── subscription_delivery.rb
│   │   └── share_link.rb
│   ├── controllers/discourse_data_explorer/
│   │   ├── dashboards_controller.rb             # Dashboard read, layout, import/export
│   │   ├── dashboard_tiles_controller.rb        # Create, update, remove, refresh-now
│   │   ├── dashboard_subscriptions_controller.rb
│   │   ├── subscription_recipients_controller.rb
│   │   ├── share_links_controller.rb            # Create and revoke (manager, JSON)
│   │   ├── public_tiles_controller.rb           # Share page, share CSV, embed page (HTML, no sign-in)
│   │   └── subscription_manage_controller.rb    # Manage page (GET) and actions (POST/PATCH by token)
│   ├── services/discourse_data_explorer/dashboards/
│   │   ├── create_tile.rb  update_tile.rb  remove_tile.rb  arrange_tiles.rb
│   │   ├── refresh_tile.rb  refresh_due_tiles.rb
│   │   ├── subscribe.rb  add_recipient.rb  update_recipient.rb  remove_recipient.rb
│   │   ├── create_share_link.rb  revoke_share_link.rb
│   │   ├── preview_import.rb  import_dashboard.rb  export_dashboard.rb
│   │   └── deliver_recipient.rb
│   ├── jobs/
│   │   ├── scheduled/refresh_dashboard_tiles.rb          # Every 5 min, enqueues due tiles within budget
│   │   ├── scheduled/deliver_dashboard_subscriptions.rb  # Every 5 min, enqueues due recipients
│   │   ├── scheduled/sweep_dashboard_access.rb           # Hourly, suspends tiles whose creator lost access
│   │   ├── regular/refresh_dashboard_tile.rb
│   │   └── regular/deliver_subscription_recipient.rb
│   ├── mailers/discourse_data_explorer/dashboard_delivery_mailer.rb  # Email-only deliveries
│   └── views/discourse_data_explorer/
│       ├── public_tiles/{share,expired,embed,not_found}.html.erb
│       └── subscription_manage/show.html.erb
├── lib/discourse_data_explorer/dashboards/
│   ├── tile_access.rb              # THE visibility rule: FR-010, FR-011, FR-012, FR-014
│   ├── recipient_eligibility.rb    # FR-013, FR-024, FR-027 for account and email-only recipients
│   ├── refresh_budget.rb           # 200 per site per 15 min, shared by manual and scheduled refresh
│   ├── schedule.rb                 # Next occurrence per frequency and time zone
│   ├── file_format.rb              # Read, validate and write <group>.dcdashboard.json
│   ├── delivery_renderer.rb        # PM body, email body, CSV attachment, manage-link footer
│   └── svg_chart.rb                # Inline SVG bar and line charts for public pages
├── assets/
│   ├── javascripts/discourse/
│   │   ├── routes/group/reports/{dashboard,list}.js       # Dashboard default; list unchanged
│   │   ├── templates/group/reports/dashboard.gjs
│   │   ├── components/dashboard/                           # grid, tile, tile-editor, tile-picker,
│   │   │                                                   # subscribe-modal, recipients, sharing-panel,
│   │   │                                                   # import-modal, export-button
│   │   ├── data/                                           # builders and schemas for dashboard resources
│   │   └── lib/dashboard-*.js                              # Pure helpers (relative time, size labels)
│   └── stylesheets/dashboard.scss                          # BEM blocks: dashboard, dashboard-tile, ...
└── spec/
    ├── lib/discourse_data_explorer/dashboards/             # TileAccess, schedule, file format, renderer, budget
    ├── services/discourse_data_explorer/dashboards/        # One spec per service
    ├── requests/                                           # JSON API and public pages (incl. SC-002 no-run checks)
    ├── jobs/                                               # Scheduled and regular job specs
    └── system/                                             # Dashboard and manage-page UI flows

plugins/discourse-data-explorer/test/javascripts/
├── components/dashboard/                                   # Tile, grid, editor, subscribe modal
└── acceptance/group-reports-dashboard-test.js              # Routes, tabs, permissions visibility

app/models/group_history.rb                                 # CORE: add nine action values (append only)
config/locales/server.en.yml                                # CORE: group history action labels, if displayed
```

**Structure Decision**: Feature code stays inside `plugins/discourse-data-explorer`, which already owns Query, QueryGroup, the group Reports UI and the recurring Data Explorer PM. A separate plugin would duplicate the access rules and would need to reach into DE internals. The only core change is appending `GroupHistory` action values, which FR-044 requires. The JSON:API Kit is consumed, not changed.

## Implementation Sequencing

The order below is the dependency order that `/speckit-tasks` should follow. Each step is independently testable.

1. **Foundations**: migrations, models, `TileAccess`, `RefreshBudget`, `GroupHistory` values, site settings, feature gate. Tests: access-rule matrix (FR-010 to FR-014) and the no-run guard (SC-002).
2. **Dashboard and tiles**: get-or-create dashboard, tile create/update/remove/arrange with validation against the report's declared parameters (FR-004, FR-016), report-manager role (FR-017), limits (FR-002).
3. **Refresh pipeline**: `RefreshTile` as the creator, scheduled due-tile enqueue within budget, suspension on lost creator access (FR-009, FR-010), refresh-now rate limit (FR-006).
4. **Dashboard UI**: Dashboard tab as default, tile grid, Refreshed N min ago, List tab unchanged.
5. **Share links and embeds**: manager-created links with expiry and revocation (FR-028 to FR-033), embed toggle and snippet (FR-034 to FR-037), public pages with no sign-in.
6. **Subscriptions and delivery**: self and manager subscriptions, recipient rules, PM and email delivery with idempotent delivery records (FR-019 to FR-027, FR-045), manage page with token actions.
7. **Export and import**: export file, preview, all-or-nothing import, admin-only creation of new reports (see research C1) (FR-038 to FR-042).
8. **Hardening**: performance check against SC-001 (query-count and timing spec), security review of public pages, translations, lint.

## Complexity Tracking

> Filled because the plan adds more than the minimum footprint. Each row justifies a deviation from the simplest option.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Eight new database tables in the plugin | Tile results must persist, be shared across viewers, survive restarts and be revocable. Share links, subscriptions and delivery ledgers need stable IDs and audit fields. | The existing `QueryResultCache` is per-user Redis with a 24 h TTL and a 200 KB cap. It cannot serve shared results, cannot mark a tile suspended, and cannot store revocable links or delivery state. |
| Core change: nine `GroupHistory` action values | FR-044 requires these actions in the group's activity log, and the enum is closed in core. | Writing to `StaffActionLogger` or a plugin table would not appear in the group activity log, which FR-044 names. |
| Public share and embed pages are server-rendered ERB with inline SVG charts, not Ember routes | Signed-out and framed visitors need a fixed, small page with no sign-in, no CSRF-dependent state and a stable frame-ancestors policy. Charts must render without a script to keep the CSP and XSS surface small. | Serving these through the Ember app would load the full client, depend on session cookies that cross-site iframes do not send, and make the embed page's CSP harder to reason about. |
