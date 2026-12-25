# Implementation Plan: Report Dashboards

**Branch**: `001-report-dashboards` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-report-dashboards/spec.md`

**Note**: Research decisions are in [research.md](./research.md). Entities and indexes are in [data-model.md](./data-model.md). HTTP and file contracts are in [contracts/](./contracts/). The validation guide is [quickstart.md](./quickstart.md).

## Summary

Report Dashboards turns the Data Explorer reports a group has been given into one dashboard that members read without running any report. Managers arrange tiles (a report, saved parameters, a visualization, a size). Results are refreshed in the background, oldest first, within a per-site capacity. Members and external addresses receive tiles by private message or email on a schedule. Share links and host-restricted intranet embeds show a tile without a forum account. Dashboards can be exported and imported as a versioned file.

**Technical approach**: Build it inside the existing `plugins/discourse-data-explorer` plugin, reusing its report model, parameter parsing, query execution, result converter, CSV upload, PM path, and group Reports pages. Store one shared result per tile in Postgres. Run two scheduled jobs: a 5-minute refresh queue and a 1-minute subscription delivery queue. Serve share links and embeds as small server-rendered pages, not the Ember app. Keep all new endpoints as plain Rails controllers, so no JSON:API Kit change is needed. Writes go through `Service::Base` services.

## Technical Context

**Language/Version**: Ruby (Rails 8.0 ActiveRecord migrations, per existing plugin migrations) for the server; JavaScript and `.gjs` templates (Ember, Glimmer) for the client.

**Primary Dependencies**: Discourse core (`Service::Base`, `Guardian`, `PostCreator`, `Email::Sender`, `DiscourseEvent`, `RateLimiter`, `Jobs::Base`/`Jobs::Scheduled`, `EmbeddableHost`, `ActiveSupport::TimeZone`). Within the plugin: `DiscourseDataExplorer::Query`, `Parameter`, `DataExplorer.run_query`, `ResultFormatConverter`, `ReportGenerator` (CSV upload, PM builder), `data-explorer-chart.gjs`, `result-types/*`. Frontend: `frontend/discourse/app/ui-kit` (`d-*`), FormKit, `discourse/lib/ajax`. No new npm package and no new gem.

**Storage**: Postgres, six new `data_explorer_*` tables (report managers, dashboards, tiles, tile results, share links, subscriptions and recipients), described in [data-model.md](./data-model.md). Redis for `RateLimiter` counters only.

**Testing**: RSpec (`bin/rspec`) for models, services, jobs, requests, public controllers and system tests. QUnit (`bin/qunit`) for the dashboard components. Patterns from `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.

**Target Platform**: Discourse server (Linux, Sidekiq workers, Postgres, Redis) and the browser clients that load the group Reports page, public share pages, and intranet embeds.

**Project Type**: Web application feature inside an existing Discourse plugin (server plus Ember client).

**Performance Goals**: Dashboard page for 12 tiles under 400 ms at p95 with stored results (SC-001). Zero report runs on dashboard open (SC-002). Subscription delivery within 5 minutes for 99% of deliveries (SC-005), so the delivery queue polls every minute.

**Constraints**:
- Opening a dashboard runs no report (FR-012).
- At most `data_explorer_dashboard_refresh_capacity` refreshes per 15 minutes per site (default 200) (FR-013).
- Tile results are read-only for every viewer (FR-015).
- Share links and embeds never reveal the report id or other site data (FR-028, FR-038).
- Embeds are shown only on hosts in the `EmbeddableHost` list (FR-034, FR-035).
- Import is all-or-nothing (FR-043).
- No JSON:API Kit change (CODEOWNERS `@Flink`).
- Core stays unchanged apart from the hook points the plugin already uses (no new core schema, no core `GroupHistory` enum change).

**Scale/Scope**: Up to 24 tiles per dashboard (configurable, max 100), 10 external recipients per subscription, 200 refreshes per 15 minutes per site by default. Sites with many groups each have one dashboard.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder principles, no ratified version). It sets no gates. The gates below are the repository's own rules from `CLAUDE.md`, which apply in its place.

| Rule (CLAUDE.md) | How this plan meets it | Status |
|---|---|---|
| Understand context before changing Discourse | Reuse of existing plugin pieces is listed above and documented in research §3, §4, §10, §13, §14 | Pass |
| JSON:API Kit changes need owner approval | No Kit change. New endpoints are plain controllers (research §19) | Pass |
| Business logic in services, controllers thin | Every write goes through `Service::Base` in `app/services/discourse_data_explorer/dashboards/` (research §20) | Pass |
| Migrations use the migration skill | Migrations are listed in data-model.md; `.skills/discourse-migration` loaded before writing | Pass (action) |
| Site settings in plugin `config/settings.yml` | Four settings in research §18, with i18n and area | Pass (action) |
| Eager loading, no N+1 | Dashboard read preloads tiles, results, query names and group membership in fixed queries | Pass (design) |
| HTTP codes: 201 create, 204 no body, 200 data | Contract follows this; manual refresh returns 202, which CLAUDE.md does not cover (research §6). Noted as a deliberate choice | Pass with note |
| Guardian for authorization; `user.guardian` form | New `Guardian#can_manage_dashboard?` and member checks; no bare `Guardian.new` | Pass (design) |
| POST/PUT/DELETE for state changes, CSRF | All writes are non-GET; public manage-page POSTs keep CSRF protection | Pass |
| XSS: escaped output, no `innerHTML`, no `{{{ }}}` | Public pages are escaped ERB; the embed snippet is shown as text (contract) | Pass (design) |
| TLS, SSRF rules for outbound requests | No outbound HTTP. Only internal jobs, mail and PM | Not applicable |
| Strings sentence case, translatable placeholders | Required for all new UI and email strings (i18n in plugin locales) | Pass (action) |
| Model types follow the server (`Fields` interfaces) | Dashboard serializers and any TS models must update `Fields` in the same change | Pass (action) |
| Don't name plugin features in core comments | All changes are in the plugin, so no core comments are added | Pass |
| No empty backing classes for template-only components | Component list in Project Structure avoids them | Pass (design) |
| ui-kit primitives over hand-rolled controls | `d-*` components for buttons, modals, tables, empty states | Pass (design) |
| FormKit for forms | Tile, subscription and import forms | Pass (design) |
| BEM for CSS | Plugin stylesheet classes follow BEM | Pass (action) |
| Tests use the repo's skills | RSpec and QUnit skills named in Testing | Pass (action) |

**Open spec conflicts (not gate failures)**: These are recorded in research §17 and §16 and in the open items list in research.md. Two are blocking for their user stories:
- **Blocking, User Story 6**: FR-046 forbids report managers from writing SQL or sharing reports, while US6 scenario 4 and FR-041 require a non-admin manager to create reports from file SQL. The plan implements the safe reading (non-admins attach only; creation is admin-only in one isolated step). The spec owner must confirm before US6 is built.
- **Non-blocking**: FR-050 "group activity log" (research §8); FR-006 "allowed list" (research §16); FR-035 with `embed_any_origin` (research §10); expired-link wording (research open item 6).

**Result**: Pass for all repository gates. The blocking spec conflict affects only US6 and is flagged, not hidden.

## Phases

The stories are built in priority order so each one is independently testable (the spec's own priorities):

1. **Phase A, foundation and P1 stories (US1, US2)**: migrations; `Dashboard`, `DashboardTile`, `TileResult` models; report-manager table and `Guardian#can_manage_dashboard?`; `Dashboards::AddTile`, `UpdateTile`, `RemoveTile`, `ReplaceLayout`, `RefreshTile`; the member GET; the manager writes; the refresh queue job; the group Dashboard tab and tile UI; the `user_removed_from_group` hook for access loss.
2. **Phase B, subscriptions (US3)**: `Subscription` and `SubscriptionRecipient` models; the schedule calculator; `Dashboards::CreateSubscription`, `ManageRecipients`; the minute delivery job; PM and email delivery; the public manage page and its actions.
3. **Phase C, share links and embeds (US4, US5)**: `TileShareLink`; the public share, CSV and embed controllers; `EmbedController`-style CSP handling for the embed route; the Sharing panel.
4. **Phase D, export and import (US6)**: the export document, the preview and import services, the admin-only report-creation step (pending the spec decision).

Each phase ends with its own specs and a manual check from [quickstart.md](./quickstart.md). Phase A is the minimum that is useful; B to D can be released separately if the spec owner agrees.

## Project Structure

### Documentation (this feature)

```text
specs/001-report-dashboards/
├── spec.md               # Feature specification (input)
├── plan.md               # This file (/speckit-plan output)
├── research.md           # Phase 0 output: decisions and open items
├── data-model.md         # Phase 1 output: tables, states, validation
├── quickstart.md         # Phase 1 output: validation guide
├── contracts/
│   ├── http-api.md       # Endpoints, statuses, public pages
│   └── export-file.md    # Versioned dashboard export format
├── checklists/
│   └── requirements.md   # Spec quality checklist (from the spec step)
└── tasks.md              # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

```text
plugins/discourse-data-explorer/
├── plugin.rb                                   # Guardian#can_manage_dashboard?, user_removed_from_group hook, scheduled jobs, mailer registration
├── config/
│   ├── settings.yml                            # data_explorer_dashboards_enabled, _dashboard_max_tiles, _dashboard_refresh_capacity, _subscription_max_external_recipients
│   ├── routes.rb                               # dashboard JSON routes, public share/embed/manage routes
│   └── locales/                                # server and client strings (plugin locales)
├── db/
│   └── migrate/                                # 20261224000000 onward: managers, dashboards, tiles, tile results, share links, subscriptions, recipients
├── app/
│   ├── models/discourse_data_explorer/
│   │   ├── report_manager.rb
│   │   ├── dashboard.rb
│   │   ├── dashboard_tile.rb
│   │   ├── tile_result.rb
│   │   ├── tile_share_link.rb
│   │   ├── subscription.rb
│   │   └── subscription_recipient.rb
│   ├── services/discourse_data_explorer/dashboards/
│   │   ├── add_tile.rb
│   │   ├── update_tile.rb
│   │   ├── remove_tile.rb
│   │   ├── replace_layout.rb
│   │   ├── refresh_tile.rb
│   │   ├── grant_report_manager.rb
│   │   ├── revoke_report_manager.rb
│   │   ├── set_tile_embed.rb
│   │   ├── create_share_link.rb
│   │   ├── revoke_share_link.rb
│   │   ├── create_subscription.rb
│   │   ├── update_subscription.rb
│   │   ├── manage_recipients.rb
│   │   ├── manage_recipient_settings.rb  # public manage-page actions, token-scoped
│   │   ├── export_dashboard.rb
│   │   ├── preview_import.rb
│   │   ├── import_dashboard.rb
│   │   └── import_missing_report.rb      # admin-only step; see research §17
│   ├── controllers/discourse_data_explorer/
│   │   ├── dashboards_controller.rb              # GET dashboard, layout, export
│   │   ├── dashboard_tiles_controller.rb         # tile CRUD, refresh, embed, share links
│   │   ├── dashboard_subscriptions_controller.rb # subscriptions and recipients
│   │   ├── dashboard_imports_controller.rb       # preview and import
│   │   └── public/
│   │       ├── share_links_controller.rb
│   │       ├── embeds_controller.rb              # host check, CSP frame-ancestors, X-Frame-Options removal
│   │       └── subscription_manage_controller.rb
│   ├── serializers/discourse_data_explorer/
│   │   ├── dashboard_serializer.rb
│   │   ├── dashboard_tile_serializer.rb
│   │   ├── subscription_serializer.rb
│   │   └── share_link_serializer.rb
│   ├── jobs/
│   │   ├── scheduled/
│   │   │   ├── refresh_dashboard_tiles.rb        # every 5 min; capacity budget; lease
│   │   │   └── deliver_due_subscriptions.rb      # every 1 min; next_run_at claim
│   │   └── regular/
│   │       ├── refresh_dashboard_tile.rb         # manual refresh
│   │       └── deliver_dashboard_subscription.rb # per-subscription delivery
│   ├── mailers/discourse_data_explorer/
│   │   └── subscription_mailer.rb
│   ├── views/discourse_data_explorer/
│   │   ├── subscription_mailer/                  # email body (HTML and text)
│   │   └── public/                               # share, expired, not-found, embed, manage pages
│   └── resources/                                # (no new JSON:API resources; see research §19)
├── lib/discourse_data_explorer/
│   ├── dashboards/
│   │   ├── schedule.rb                           # next_run_at for daily, weekdays, weekly, monthly in a time zone
│   │   ├── refresh_budget.rb                     # per-run budget and 15-minute horizon
│   │   ├── access_sweeper.rb                     # pause subscriptions, revoke links on access loss
│   │   ├── tile_renderer.rb                      # stored result → rows (100), CSV
│   │   ├── export_format.rb                      # version 1 document, version gate
│   │   └── embed_host_check.rb                   # EmbeddableHost + Referer + CSP
│   └── ...                                       # existing files unchanged
├── assets/
│   ├── stylesheets/
│   │   └── dashboard.scss                        # BEM; tile sizes; dark scheme for embeds
│   └── javascripts/discourse/
│       ├── routes/group/reports/dashboard.js
│       ├── controllers/group/reports/dashboard.js
│       ├── templates/group/reports/dashboard.gjs
│       ├── connectors/group-reports-nav-item/nav-item.gjs   # adds the Dashboard tab
│       ├── group-reports-route-map.js                       # adds the dashboard child route
│       ├── components/dashboard/
│       │   ├── grid.gjs
│       │   ├── tile-card.gjs
│       │   ├── add-tile-modal.gjs                # two picker sections
│       │   ├── tile-form.gjs                     # FormKit
│       │   ├── subscription-modal.gjs            # FormKit
│       │   ├── sharing-panel.gjs                 # share links, embed snippet
│       │   ├── import-modal.gjs                  # preview, then confirm
│       │   └── empty-state.gjs
│       └── lib/dashboard-schedule.js             # display helpers only; server computes next_run_at
└── spec/
    ├── models/discourse_data_explorer/           # new model specs
    ├── services/discourse_data_explorer/dashboards/
    ├── jobs/regular/ and jobs/scheduled/         # refresh and delivery
    ├── requests/dashboard_*_spec.rb              # JSON API and permissions
    ├── requests/public_*_spec.rb                 # share, embed, manage pages
    ├── lib/discourse_data_explorer/dashboards/   # schedule, budget, sweeper, export
    ├── automation/                               # unchanged; existing automation specs keep passing (FR-053)
    └── system/dashboard_spec.rb                  # Dashboard tab and manage page

plugins/discourse-data-explorer/test/javascript/
└── dashboard/                                    # QUnit: grid, tile-card, schedule helpers, forms
```

**Structure Decision**: Everything is additive inside the Data Explorer plugin. Existing queries, automations, cached results and the admin Reports pages are unchanged. The only edits outside new files are hook registrations in `plugins/discourse-data-explorer/plugin.rb`, routes in `config/routes.rb`, settings in `config/settings.yml`, the nav item connector, and the group reports route map. Core is not changed.

## Complexity Tracking

> Filled only where a Constitution Check item needs justification. The repository gates pass without exceptions, so this section records the design choices that add complexity, with the simpler option that was rejected.

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Native subscriptions, no reuse of the recurring automation | Per-recipient format, pause, manage link, and external email recipients. The automation plugin is absent from this checkout (research §2) | Automation rules cannot express per-recipient state or work without the optional plugin |
| Per-tile stored results in Postgres, not the Redis per-user cache | One shared result per tile, retained until the next refresh (research §3) | The existing cache is per viewer and expires |
| Two scheduled queues (5-min refresh, 1-min delivery) | Bounded refresh capacity (FR-013) and SC-005 delivery timing (research §4, §12) | One combined job cannot meet both bounds with a single schedule |
| Server-rendered public pages instead of the Ember app | Light embeds, strict per-page CSP, no app boot inside third-party pages (research §10) | Reusing the full embed-app route loads the whole client in every tile |
| Separate `data_explorer_report_managers` table | No core `group_users` change (research §7) | A new `group_users` column is a core schema change |
| Admin-only creation of missing reports on import | Non-admin SQL creation conflicts with FR-046 (research §17) | Letting non-admin managers create reports from file SQL is a route to arbitrary SQL. This is the largest risk in the plan |

## Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Blocking spec conflict on US6 (import creating reports) | Implemented as the safe reading and isolated in one service step. Spec owner decides before US6 is built |
| Cross-group visibility: members see results of reports a manager added from another group (spec assumption) | Results are read-only and never run for the viewer. The assumption is flagged for the Data Explorer maintainer before beta |
| Tile results or external emails could expose data to people without accounts | External recipients and share links are created only by managers, capped (10) and revocable; manage page shows no results; the spec's own non-goal list is respected |
| Refresh load spikes | Capacity budget per 5-minute run, lease claim with `SKIP LOCKED`, `RateLimiter` for manual refresh |
| Duplicate deliveries across workers | `next_run_at` claimed in a transaction with `SKIP LOCKED`; advanced before send |
| Embed snippet or Referer spoofing | Referer is a hint; CSP `frame-ancestors` is the browser-enforced check. Missing Referer fails closed |
| Share-link tokens leaking through logs | Tokens are 256-bit random. To do in Phase C: add the token path segments to the request-log filter parameters |
| Core `GroupHistory` gap for FR-050 | v1 uses the staff action log; the spec owner decides on a core enum change |
