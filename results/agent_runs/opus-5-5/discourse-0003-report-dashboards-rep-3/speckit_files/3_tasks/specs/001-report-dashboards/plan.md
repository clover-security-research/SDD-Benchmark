# Implementation Plan: Report Dashboards

**Branch**: `001-report-dashboards` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-report-dashboards/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add team dashboards to the bundled Data Explorer plugin, behind a new site setting, `data_explorer_dashboards_enabled`, which is off by default. Report managers are group owners plus members appointed by an owner or admin. They arrange the group's reports as tiles: table, number, bar or line, with saved parameters. Background jobs run each tile as its last saver and store the result in Postgres, so opening a dashboard never runs SQL.

Members can subscribe to a tile or a whole dashboard and receive a PM. Managers add teammates and external addresses, who receive email with a personal, unguessable manage link. Managers also create expiring share links and referer-restricted, frame-ancestor-restricted intranet embeds, and export or import dashboards as `.dcdashboard.json`.

Security relies on three choices:

- Access is computed at use time rather than cascaded.
- Every public token is a 256-bit random value, never a sequential ID.
- Non-admin import never creates or shares SQL. It raises an admin-only Reviewable instead.

Details and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Ruby 3.3+ on Rails (the Discourse monolith), and JavaScript (Ember Octane / Glimmer `.gjs`) for the plugin frontend. Any core plugin-API addition is in Ruby, with existing TypeScript untouched.

**Primary Dependencies**:

- Existing Data Explorer internals: `DataExplorer.run_query`, `Parameter`, `ResultFormatConverter`, `ResultToMarkdown`, `QueryErrorFormatter`, `CreateQuery`, `QueryTag`.
- Core building blocks:
  - `Service::Base`, `Guardian` (via `add_to_class`), `Jobs::Scheduled` and `Jobs::Base`, `DistributedMutex`, `RateLimiter`, `MessageBus`.
  - `PostCreator`, `UploadCreator`, `Email::Sender`, `EmailLog`, `ScreenedEmail`.
  - `EmbeddableHost`, `Reviewable`, `GroupHistory`, `TimezoneValidator`, `ActiveSupport::TimeZone`.
- Frontend: FormKit, ui-kit `d-*` primitives (`DModal`, `DButton`, `DReorderableList`, `DEmptyState`, `DCopyButton`, `DPickFilesButton`), and the existing `DataExplorerChart` (Chart.js via `load-chart-js`) and `QueryResult` / `result-types/*`.

**Storage**: PostgreSQL, with six new plugin tables (see [data-model.md](./data-model.md)). It also uses core `reviewables` (STI) and `group_histories`. Redis is used only for rate limiters and mutexes, and stored results are not kept in Redis.

**Testing**: RSpec (models, services, jobs, requests, system specs with page objects) and QUnit (component, unit). Linting runs through `bin/lint`.

**Target Platform**: The Discourse server (Linux; Puma plus Sidekiq) and modern browsers. Public pages are server-rendered HTML with no JavaScript.

**Project Type**: A web application feature inside a bundled plugin of a Rails and Ember monolith.

**Performance Goals**:

- Dashboard with 12 tiles: p95 under 400 ms, with zero report runs on view (SC-001).
- Up to 200 tile refreshes per site per 15 minutes (FR-015, SC-002).
- 99% of deliveries within 10 minutes of schedule (SC-006). The one-minute tick gives ample headroom.

**Constraints**:

- Report SQL keeps its existing read-only and timeout limits.
- Access removal takes effect at once (SC-007).
- Tokens are not enumerable (SC-008).
- No non-admin path writes or shares SQL (SC-009).
- The import file is at most 1 MB, and only version 1 is accepted.
- Tables in deliveries hold at most 100 rows, and CSVs hold the full stored result.

**Scale/Scope**:

- At most 24 tiles per dashboard by default.
- Up to 10 email-only recipients per subscription by default.
- Dozens to hundreds of groups per site.
- 7 user stories and 47 functional requirements.
- About 6 tables, 19 services, 4 jobs, 7 controllers, 3 server-rendered pages, 1 Reviewable, about 12 Glimmer components and 1 small core plugin API.

No **NEEDS CLARIFICATION** items remain. All unknowns were resolved in [research.md](./research.md) (R1–R19).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, with placeholder principles only. Nobody was available to ratify a constitution. **Decision**: use the repository's binding rules in `CLAUDE.md` and the referenced `.skills/*` as the gates. The table below records how the design satisfies each one.

| Gate (source) | Status | How the design complies |
|---|---|---|
| Understand context before changes (CLAUDE.md, Development rules) | ✅ | The plan builds on the existing group reports routes, `QueryRunner` / `DataExplorer.run_query`, `ReportGenerator` and `EmailController` precedents (research R2, R6, R9, R11) |
| JSON:API Kit: no framework change without owner approval (CLAUDE.md, CODEOWNERS) | ✅ | No Kit changes and no new Kit resources. Classic controllers are used (R2). `QueryResource` output is unchanged. |
| Use `pnpm` / `bin/*` tooling | ✅ | [quickstart.md](./quickstart.md) uses `bin/rspec`, `bin/qunit`, `bin/lint` |
| UI from ui-kit primitives, FormKit for forms, BEM CSS, no empty backing classes, translatable sentence-case strings (CLAUDE.md) | ✅ | R16. All forms use FormKit, ordering uses `DReorderableList`, and new BEM blocks live in `dashboards.scss`. All strings go through `client.en.yml` / `server.en.yml`. |
| Plugins cannot import npm modules directly | ✅ | Charts reuse `discourse/lib/load-chart-js`, and drag ordering reuses `DReorderableList`. No new npm dependency is added. |
| WarpDrive and model-types rules (CLAUDE.md) | ✅ N/A | No WarpDrive model is added and no Kit or serializer output of an existing typed model changes (R2) |
| Services: business logic in `Service::Base` (CLAUDE.md, `.skills/discourse-service-authoring`) | ✅ | Every write is a service (see the Project Structure section). Controllers only map outcomes. |
| Migrations per `.skills/discourse-migration` | ✅ | Additive `db/migrate` only, with named indexes (unique and partial), a CHECK constraint on recipients and no application code in migrations |
| Site settings per `.skills/discourse-site-settings` | ✅ | Four settings in the plugin `config/settings.yml`, with i18n descriptions. Only `enabled` and `max_tiles` are `client: true`. |
| Security: XSS escaping, Guardian authorization, POST for state changes, CSRF, input validation, `user.guardian` (CLAUDE.md, Security) | ✅ | FR-013 is met by escaping everywhere, with `html` colrender ignored on public pages. Guardian methods are added through `add_to_class`. Manage-page changes are POST-only with CSRF, and the only exception is RFC 8058 one-click. Contracts validate on the server. |
| SSRF / TLS rules | ✅ N/A | There is no outbound HTTP. The embed check reads the `Referer` only. |
| HTTP response codes (CLAUDE.md) | ✅ | Creates return 201, deletes 204, refresh 202, and the rate limit 429 (contracts/http-api.md) |
| Core must not name plugin features in comments or docs | ✅ | The core addition is a generic `register_group_history_action` (R15) |
| DB performance: `includes` / `preload`, `find_each`, `update_all` | ✅ | R18 keeps the dashboard query count constant. Jobs use batched claims (`UPDATE ... RETURNING`) and `find_each`. |
| Testing skills (RSpec, QUnit) | ✅ | R19, plus the security matrix specs for SC-007 to SC-009 |
| Knowledge sharing: persist information for all developers | ✅ | Decisions are recorded in `specs/001-report-dashboards/*`. The plugin README gets a Dashboards section during implementation. |

**Result (pre-research)**: PASS. **Result (post-design re-check)**: PASS. The Phase 1 artifacts introduce no violations. One item needs reviewer attention but is not a violation: a small **core** change (the plugin API for group history actions). It is generic, outside the JSON:API Kit's CODEOWNERS scope, and justified in R15 and in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-report-dashboards/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md          # Authenticated JSON endpoints + core plugin API
│   ├── public-pages.md      # Share, embed, manage pages (signed out)
│   ├── deliveries.md        # Jobs, PM/email content, headers
│   └── dcdashboard-file.md  # Export/import file format v1
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
plugins/discourse-data-explorer/
├── plugin.rb                                   # settings gate, guardian methods, event handlers,
│                                               # register_reviewable_type, register_group_history_action,
│                                               # register_asset dashboards.scss, svg icons
├── config/
│   ├── settings.yml                            # + 4 dashboard settings
│   ├── routes.rb                               # + /g/:group_name/reports/dashboard/**, /managers,
│   │                                           #   /data-explorer/s, /embed, /subscriptions/manage|unsubscribe
│   └── locales/{client,server}.en.yml          # strings, group_histories.actions.*, mailer/PM templates
├── db/migrate/2026121212xxxx_create_data_explorer_dashboards.rb   # all six tables (see data-model.md)
├── app/
│   ├── models/discourse_data_explorer/
│   │   ├── dashboard.rb  tile.rb  tile_result.rb  report_manager.rb
│   │   ├── subscription.rb  subscription_recipient.rb  share_link.rb
│   │   └── reviewable_dashboard_report.rb
│   ├── services/discourse_data_explorer/dashboards/
│   │   ├── create_tile.rb  update_tile.rb  destroy_tile.rb  update_layout.rb  request_tile_refresh.rb
│   │   ├── add_report_manager.rb  remove_report_manager.rb
│   │   ├── create_subscription.rb  update_subscription.rb  destroy_subscription.rb
│   │   ├── add_subscription_recipients.rb  remove_subscription_recipient.rb  take_subscription_ownership.rb
│   │   ├── manage_recipient.rb                  # pause/resume/format/schedule/unsubscribe/add_colleague
│   │   ├── create_share_link.rb  revoke_share_link.rb  toggle_tile_embedding.rb
│   │   └── preview_import.rb  import_dashboard.rb
│   ├── controllers/discourse_data_explorer/
│   │   ├── dashboards_controller.rb             # show, picker, export, import(preview), layout
│   │   ├── dashboard_tiles_controller.rb        # CRUD, refresh, result.csv, sharing, share-links, embedding
│   │   ├── dashboard_subscriptions_controller.rb
│   │   ├── report_managers_controller.rb
│   │   ├── shared_tiles_controller.rb           # public share page + csv
│   │   ├── embed_tiles_controller.rb            # public embed page (CSP frame-ancestors)
│   │   └── subscription_manage_controller.rb    # public manage page + one-click unsubscribe
│   ├── serializers/discourse_data_explorer/
│   │   ├── dashboard_serializer.rb  dashboard_tile_serializer.rb  tile_manager_info_serializer.rb
│   │   ├── dashboard_subscription_serializer.rb  subscription_recipient_serializer.rb
│   │   ├── share_link_serializer.rb  reviewable_dashboard_report_serializer.rb
│   ├── mailers/discourse_data_explorer/dashboard_mailer.rb
│   ├── views/
│   │   ├── layouts/data_explorer_embed.html.erb
│   │   ├── discourse_data_explorer/shared_tiles/show.html.erb, unavailable.html.erb
│   │   ├── discourse_data_explorer/embed_tiles/show.html.erb
│   │   ├── discourse_data_explorer/subscription_manage/show.html.erb, unsubscribed.html.erb
│   │   └── discourse_data_explorer/_tile_body.html.erb   # number / svg chart / table, escaped
│   └── jobs/
│       ├── scheduled/enqueue_dashboard_tile_refreshes.rb  enqueue_dashboard_deliveries.rb
│       └── regular/refresh_dashboard_tile.rb  deliver_dashboard_subscription.rb
├── lib/discourse_data_explorer/
│   ├── dashboards.rb                            # enabled?, constants
│   ├── report_managers.rb                       # manager?(user, group), batch lookup
│   ├── dashboard_tile_refresher.rb              # run as refresh_user, store result/error
│   ├── delivery_schedule.rb                     # pure next_run_at (DST rules)
│   ├── dashboard_delivery.rb                    # per-run algorithm (contracts/deliveries.md)
│   ├── stored_result_to_markdown.rb  stored_result_to_csv.rb  # escaping, 100-row cap, formula guard
│   ├── tile_svg_chart.rb                        # server SVG for public pages
│   ├── dashboard_exporter.rb
│   └── dashboard_import/plan.rb                 # parse/validate/classify (attach|create|review)
├── assets/
│   ├── stylesheets/dashboards.scss              # BEM: .report-dashboard, .dashboard-tile, ...
│   └── javascripts/discourse/
│       ├── group-reports-route-map.js           # + "list" route
│       ├── routes/group/reports/{index,list}.js
│       ├── templates/group/reports/{index,list}.gjs
│       ├── templates/group/reports.gjs          # Dashboard/List nav
│       ├── components/dashboard/
│       │   ├── report-dashboard.gjs  dashboard-tile.gjs  tile-number.gjs  tile-arrange.gjs
│       │   ├── refreshed-label.gjs  dashboard-empty-state.gjs
│       │   └── modal/{tile-form,subscription-form,sharing-panel,import-dashboard,report-managers}.gjs
│       ├── components/reviewable-dashboard-report.gjs  # reviewable body (name, description, SQL)
│       └── lib/dashboard-schedule.js            # describe schedule for UI preview
├── spec/
│   ├── fabricators/dashboard_fabricator.rb (+ tile, subscription, recipient, share_link)
│   ├── models/…  services/dashboards/…  jobs/…  lib/delivery_schedule_spec.rb …
│   ├── requests/dashboards/…  (permission matrices per endpoint)
│   ├── integration/dashboard_access_removal_spec.rb  dashboard_token_security_spec.rb
│   │               dashboard_import_permissions_spec.rb
│   ├── mailers/dashboard_mailer_spec.rb
│   └── system/dashboard_*_spec.rb + page_objects/pages/report_dashboard.rb, …
└── test/javascripts/
    ├── integration/components/dashboard/{dashboard-tile,tile-form}-test.gjs
    └── unit/lib/dashboard-schedule-test.js

# Core (small, generic — research R15)
lib/plugin/instance.rb                            # + register_group_history_action(name, id)
lib/discourse_plugin_registry.rb                  # + group_history_actions registry
app/models/group_history.rb                       # actions merge registered entries
app/serializers/basic_group_history_serializer.rb # no redaction for registered actions
spec/lib/plugin/instance_spec.rb, spec/models/group_history_spec.rb,
spec/serializers/basic_group_history_serializer_spec.rb
```

**Structure Decision**: Everything lives in `plugins/discourse-data-explorer` and follows its existing layout (`app/{models,services,controllers,serializers,jobs}`, `lib/discourse_data_explorer`, `assets/javascripts/discourse/{routes,templates,components}`, `spec/`, `test/javascripts/`). New services are namespaced under `Dashboards::`. New additions are `app/views` (public pages), `app/mailers`, and the plugin layout. The only core change is the generic group-history-action registration API.

## Implementation phasing (input for /speckit-tasks)

Phases follow the spec priorities. Each one can be shipped and tested on its own.

1. **Foundation**: settings, migration, models, `Dashboards.enabled?`, `ReportManagers`, guardian methods, the core group history API plus plugin actions, and event handlers.
2. **US1 (P1)**: tiles CRUD, layout, picker, refresher and jobs, the dashboard endpoint, Ember dashboard and list routes, tile components, and Refresh now.
3. **US2 (P1)**: personal subscriptions, `DeliverySchedule`, delivery jobs, PM delivery, the manage page (signed out) and one-click unsubscribe.
4. **US7 (P2)**: appointing managers (the UI and endpoints), plus the access-removal matrix specs across the surfaces built so far.
5. **US3 (P2)**: team subscriptions, email recipients, the mailer, bounce and suppression handling, Add a colleague, and take ownership.
6. **US4 (P2)**: share links, the public share page and CSV.
7. **US5 (P3)**: embedding toggle, embed page with CSP and referer check, and SVG charts.
8. **US6 (P3)**: export, import preview and confirm, `ReviewableDashboardReport`, and the admin import path.
9. **Polish**: README section, performance assertion (SC-001), the security specs for SC-008 and SC-009, and `bin/lint --fix`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

There are no constitution violations. The items below are deliberate extra complexity, recorded for reviewers.

| Item | Why needed | Simpler alternative rejected because |
|---|---|---|
| Core API `register_group_history_action` | FR-046 requires entries in the group activity log. `GroupHistory.actions` is a closed enum, and values are redacted for owners. | Reusing `change_group_setting` with custom subjects would redact values for group owners and mislabel entries (R15) |
| Server-rendered public pages plus a server SVG chart | They must work signed out on login-required sites, inside intranet iframes, under a strict CSP with no script | An Ember route would boot the full app in an iframe and need script in the CSP. Chart.js would need script (R11). |
| Access predicates computed at use time, plus housekeeping events | SC-007 requires immediate effect. Core has no event for owner demotion, and un-sharing happens through several code paths. | Cascades driven only by events miss paths (R4) |
| An admin Reviewable for imported reports | FR-043 and SC-009: non-admins must never create SQL, yet import should be one-click for admins | Letting non-admins create reports breaks G3. A PM to admins has no approve or reject state (R14). |
| Plaintext 256-bit tokens | The manage link must be identical in every delivery, and share links must be re-copyable | Storing digests only would make that impossible. HMAC of IDs is still derived from sequential numbers (R10). |
