# Implementation Plan: Report Dashboards

**Branch**: `001-report-dashboards` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-report-dashboards/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Report Dashboards adds team dashboards to the bundled Data Explorer plugin, behind the `data_explorer_dashboards_enabled` setting, which is off by default. A group's report managers can do the following with reports an admin has shared with the group:

- arrange them as tiles (table, number, bar or line chart) with fixed parameters
- schedule PM or email subscriptions
- publish single tiles through revocable share links and allowed-host intranet embeds
- move dashboards between sites with a versioned export file

Admins remain the only people who can write SQL or decide which groups get which reports. The spec's deviations D1–D8 are implemented as written.

The technical approach is as follows:

- **Durable stored results.** Each tile has one stored result in Postgres. A background scheduler refreshes it about every 15 minutes, oldest first, with a cap per site. Each refresh runs as the tile's refresh identity inside the existing read-only Data Explorer runner. No surface ever runs a report when it is opened.
- **Access checked on every read.** Each request or delivery re-derives eligibility: shared with the group, not hidden, the identity is still a manager, and the link creator is still a manager. Taking access away therefore works on the very next request (G5, SC-008).
- **Opaque tokens on public surfaces.** Share pages, manage pages and embeds are server-rendered, no-Ember pages addressed by opaque HMAC-derived tokens or random keys. Embeds also get a dedicated `frame-ancestors` policy built from an admin-only host list.
- **Admin review for missing reports.** Non-admin imports never create SQL. Missing reports go to an admin-only reviewable for one-click approval.
- **Group activity log.** Audit entries go to the group's existing activity log through one small, generic core extension point for plugin group-history actions.

Phase 0 decisions are in [research.md](./research.md) (R1–R18). The Phase 1 design is in [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: Ruby 3.3+ on Rails (as pinned in the repo `Gemfile`/`.ruby-version`); JavaScript (Glimmer `.gjs`, Ember Octane) for the frontend; ERB for the server-rendered public pages

**Primary Dependencies**:
- Discourse core: `Service::Base`, `Guardian`, `RateLimiter`, `DistributedMutex`, `Email::Sender`, `EmailLog`, `PostCreator`, `UploadCreator`, `Reviewable`, `GroupActionLogger`/`GroupHistory`, `ContentSecurityPolicy`, `DiscourseEvent`, Sidekiq scheduled jobs, `JSONSchemer`, and `TZInfo`/`ActiveSupport::TimeZone`.
- Data Explorer: `Query`, `QueryGroup`, `Parameter`, `DataExplorer.run_query`/`add_extra_data`, `ResultToMarkdown`, `ResultFormatConverter`, `QueryErrorFormatter`, and the `CreateQuery` service.
- Frontend: ui-kit (`discourse/ui-kit` components, helpers, and the `dDragAndDropSource`/`dDragAndDropTarget` modifiers), FormKit, `DModal`, and the plugin's `data-explorer-chart.gjs` and `query-result.gjs`.

**Storage**: PostgreSQL. There are 7 new plugin tables (see [data-model.md](./data-model.md)), the core `reviewables` table is reused for approvals, and the core `group_histories` table is reused for audit. Redis is used only for rate limits and mutexes.

**Testing**:
- RSpec through `bin/rspec`: models, services, request, jobs, security and system specs with page objects.
- QUnit through `bin/qunit`: component and acceptance tests.
- Lint through `bin/lint --fix`.

**Target Platform**: The Discourse web application (a Linux server running Unicorn/Puma and Sidekiq), in modern evergreen browsers. Public pages also need to work inside third-party iframes and on `login_required` sites.

**Project Type**: A web application feature in a bundled plugin (Rails backend plus Ember frontend) inside the Discourse monorepo.

**Performance Goals**:
- Dashboard load: p95 under 400 ms for 12 tiles, with zero report executions (SC-001).
- Freshness: 95% of tiles refreshed within 15 minutes (SC-002).
- Delivery: 99% of deliveries within 10 minutes of the scheduled time (SC-004).

**Constraints**:
- Report execution stays read-only, with a 10 s statement timeout and `data_explorer_query_result_limit` rows.
- At most 200 tile refreshes per 15 minutes per site (hidden setting).
- Surfaces display at most 100 rows.
- Public endpoints are rate limited per IP.
- Import files are limited to 512 KB, and the JSON is parsed as data only.
- There are no Kit changes (the `CODEOWNERS` approval rule) and no new npm dependencies.

**Scale/Scope**: Up to 24 tiles per dashboard (configurable to 100), one dashboard per group, up to 10 outside recipients per subscription, and sites with hundreds of groups or dashboards. Eight user stories. About 7 tables, 6 settings, around 15 endpoints, 4 Sidekiq jobs and around 12 Glimmer components.

No NEEDS CLARIFICATION items remain. Every unknown was resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template; it has placeholder principles and no ratified content. Following the instruction to decide rather than ask, the gates below come from the project's binding rules in `CLAUDE.md` and the repository guides it references. The missing constitution is recorded here; ratifying one is a separate `/speckit-constitution` step.

| # | Gate (source) | Pre-design | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Understand context before changes; follow existing conventions (`CLAUDE.md` Development Rules) | PASS | PASS | The design extends existing plugin patterns: `group_reports_*` endpoints, `add_to_class(:guardian)`, `Service::Base` services, `ReportGenerator` PMs and `EmailController` no-Ember pages ([R1](./research.md#r1-where-the-code-lives-and-whether-to-use-the-jsonapi-kit), [R9](./research.md#r9-public-page-rendering-share-links-embeds-manage-pages)). |
| G2 | No JSON:API Kit changes without owner approval (`CLAUDE.md`, `CODEOWNERS`) | PASS | PASS | No file under `lib/json_api_kit`, `app/controllers/json_api_kit` or `config/api_changes` is changed, and the new endpoints are classic controllers. The one core change ([R12](./research.md#r12-group-activity-log-entries-fr-042)) is in `GroupHistory` and the plugin API, outside the Kit's ownership. |
| G3 | Business logic in `Service::Base` services, not controllers (`CLAUDE.md` Services) | PASS | PASS | Every mutation is a service under `app/services/discourse_data_explorer/dashboards/`; see Project Structure. |
| G4 | Authorization through Guardian, POST/PUT/DELETE for state changes, CSRF (`CLAUDE.md` Security) | PASS | PASS | `DashboardGuardian` methods; manage-page GETs have no side effects; only RFC 8058 one-click unsubscribe skips CSRF, which mirrors core ([contracts/http-api.md](./contracts/http-api.md#manage-pages)). |
| G5 | XSS safety: escaped output, no `{{{ }}}` or `innerHTML` (`CLAUDE.md` Security) | PASS | PASS | ERB auto-escaping, Glimmer `{{}}`, SVG charts built from escaped values, and HTML-escaped snippets. Result HTML columns keep going through the existing `result-types/html.gjs` sanitization path. |
| G6 | Input validation and length limits on the server (`CLAUDE.md` Security) | PASS | PASS | Title ≤ 120 characters, typed params validated against declared params, JSON Schema for imports, email validation, recipient limits ([data-model.md](./data-model.md), [dcdashboard-file.md](./contracts/dcdashboard-file.md)). |
| G7 | N+1 avoidance and performance (`CLAUDE.md` Database & Performance) | PASS | PASS | A constant query count for the dashboard, `includes`, `find_each` in jobs, `update_counters` and partial indexes ([R17](./research.md#r17-performance-approach-sc-001-g6)). |
| G8 | Migrations follow the `discourse-migration` skill | PASS | PASS | Additive tables only, no FKs (core convention), indexes created with the tables. Migrations are written and reviewed with the skill during implementation. |
| G9 | Site settings conventions (`discourse-site-settings` skill) | PASS | PASS | [R16](./research.md#r16-site-settings-fr-043): `data_explorer_dashboards_*` names, client exposure only where the UI needs it, descriptions in `server.en.yml`. |
| G10 | UI from ui-kit primitives, FormKit for forms, BEM CSS, sentence-case translatable strings, no empty backing classes (`CLAUDE.md` JavaScript and UI) | PASS | PASS | [R15](./research.md#r15-frontend-architecture): ui-kit drag and drop, FormKit modals, `.report-dashboard__*` BEM, all strings in `client.en.yml`/`server.en.yml`. Template-only components stay template-only. |
| G11 | Plugins can't import npm modules (`CLAUDE.md`) | PASS | PASS | No new npm dependencies. Charts reuse the existing `data-explorer-chart.gjs`; public pages use server SVG. |
| G12 | Core never names plugin features in comments or docs (`CLAUDE.md` Comments) | PASS | PASS | The core `register_group_history_action` API and its docs describe only the mechanism (plugin-registered group-history action types). |
| G13 | Model `Fields` types follow server changes (`CLAUDE.md` Comments & Types) | N/A | N/A | No existing typed model's serializer changes. The new frontend data is plain JS from the ajax endpoints, and no WarpDrive model is introduced ([R15](./research.md#r15-frontend-architecture)). |
| G14 | Testing per the skills; lint before handoff (`CLAUDE.md` Testing/Commands) | PASS | PASS | [R18](./research.md#r18-testing-strategy) and [quickstart.md](./quickstart.md). |
| G15 | Outbound HTTP/TLS/SSRF rules (`CLAUDE.md` Security) | N/A | N/A | The feature makes no outbound HTTP requests. Embed hosts are only matched against the `Referer` and emitted in CSP; they are never fetched. |
| G16 | Response codes (`CLAUDE.md` HTTP Response Codes) | PASS | PASS | 201 for creates, 204 for deletes and no-body actions, 200 when data is returned, 202 for an enqueued refresh ([contracts/http-api.md](./contracts/http-api.md)). |

**Result**: every gate passes before and after design, and no violation needs justifying. The only change outside the plugin is the core extension point in R12, which is justified in research and recorded under Complexity Tracking for visibility.

## Project Structure

### Documentation (this feature)

```text
specs/001-report-dashboards/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md
│   └── dcdashboard-file.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# Core (generic extension point only — R12)
app/models/group_history.rb                       # merge plugin-registered actions into GroupHistory.actions
lib/discourse_plugin_registry.rb                  # new registry set: group_history_actions
lib/plugin/instance.rb                            # register_group_history_action(name, id) (ids ≥ 1000)
spec/models/group_history_spec.rb                 # extension point coverage
spec/lib/plugin/instance_spec.rb

# Plugin
plugins/discourse-data-explorer/
├── plugin.rb                                     # settings guard, guardian mixin, event handlers, reviewable type,
│                                                 # group history actions, stylesheet, svg icons
├── config/
│   ├── settings.yml                              # data_explorer_dashboards_* (R16)
│   ├── routes.rb                                 # routes in contracts/http-api.md
│   └── locales/{client,server}.en.yml            # all new strings (sentence case)
├── db/migrate/2026121xxxxxxx_create_data_explorer_dashboards.rb   # 7 tables (data-model.md)
├── app/
│   ├── models/discourse_data_explorer/
│   │   ├── report_manager.rb
│   │   ├── dashboard.rb
│   │   ├── dashboard_tile.rb
│   │   ├── dashboard_tile_result.rb
│   │   ├── dashboard_share_link.rb
│   │   ├── dashboard_subscription.rb
│   │   ├── dashboard_subscription_recipient.rb
│   │   └── reviewable_dashboard_imported_report.rb
│   ├── controllers/discourse_data_explorer/dashboards/
│   │   ├── dashboards_controller.rb              # show, available_reports, layout, export, import(+preview), report_requests
│   │   ├── tiles_controller.rb                   # create, update, destroy, refresh, csv
│   │   ├── report_managers_controller.rb
│   │   ├── sharing_controller.rb                 # sharing panel, share links, embedding toggles
│   │   ├── subscriptions_controller.rb           # authenticated subscription CRUD
│   │   ├── share_links_controller.rb             # PUBLIC /reports/share/:token
│   │   ├── embeds_controller.rb                  # PUBLIC /reports/embed/tiles/:embed_key
│   │   └── manage_subscriptions_controller.rb    # PUBLIC /reports/subscriptions/manage/:token
│   ├── services/discourse_data_explorer/dashboards/
│   │   ├── create_tile.rb  update_tile.rb  destroy_tile.rb  save_layout.rb  refresh_tile_now.rb
│   │   ├── designate_report_manager.rb  remove_report_manager.rb
│   │   ├── create_share_link.rb  revoke_share_link.rb  toggle_embedding.rb  regenerate_embed_key.rb
│   │   ├── create_subscription.rb  update_subscription.rb  destroy_subscription.rb  remove_recipient.rb
│   │   ├── manage_recipient.rb  add_colleague.rb
│   │   ├── import_dashboard.rb  request_report.rb
│   │   └── approve_imported_report.rb  reject_imported_report.rb
│   ├── serializers/discourse_data_explorer/dashboards/
│   │   ├── dashboard_serializer.rb  tile_serializer.rb  share_link_serializer.rb
│   │   ├── subscription_serializer.rb  recipient_serializer.rb
│   │   └── reviewable_dashboard_imported_report_serializer.rb
│   ├── mailers/discourse_data_explorer/dashboard_subscription_mailer.rb
│   ├── views/discourse_data_explorer/dashboards/  # ERB: share, embed, manage, unavailable, _tile partials
│   └── jobs/
│       ├── scheduled/data_explorer/schedule_dashboard_tile_refreshes.rb   # every 1.minute (R3)
│       ├── scheduled/data_explorer/deliver_due_subscriptions.rb           # every 1.minute (R10)
│       └── regular/data_explorer/{refresh_dashboard_tile,deliver_subscription,purge_group_dashboard}.rb
├── lib/discourse_data_explorer/dashboards/
│   ├── guardian_extension.rb                     # can_see/manage dashboard, designate managers (R14)
│   ├── tile_eligibility.rb                       # derived availability + public eligibility (data-model)
│   ├── tile_params_validator.rb                  # FR-008
│   ├── tile_refresher.rb                         # runs query as refresh identity, writes TileResult (R2, R4)
│   ├── stored_result.rb                          # PG::Result-compatible adapter (R5)
│   ├── token.rb                                  # HMAC token derivation + digest lookup (R6)
│   ├── next_delivery_calculator.rb               # TZ/DST rules (R10)
│   ├── delivery_renderer.rb                      # PM markdown / email HTML + CSV (R11)
│   ├── embed_policy.rb                           # referer/host check + CSP frame-ancestors (R8)
│   ├── svg_chart.rb                              # server-side bar/line SVG for public pages (R9)
│   ├── export_file.rb  import_file_schema.rb     # contracts/dcdashboard-file.md
│   └── bounce_handler.rb                         # :email_bounce listener (R11)
├── assets/
│   ├── javascripts/discourse/
│   │   ├── group-reports-route-map.js            # + list route; index becomes dashboard when enabled
│   │   ├── routes/group/reports/{index,list}.js
│   │   ├── templates/group/reports/{index,list}.gjs
│   │   ├── lib/dashboard-api.js
│   │   └── components/dashboard/
│   │       ├── dashboard-grid.gjs  dashboard-tile.gjs  tile-body.gjs  tile-status.gjs  refresh-age.gjs
│   │       └── modal/{tile-editor,subscribe,sharing,import-dashboard,report-managers,request-report}.gjs
│   └── stylesheets/report-dashboards.scss        # BEM .report-dashboard
├── spec/
│   ├── fabricators/dashboard_fabricator.rb
│   ├── models/dashboard_*_spec.rb
│   ├── lib/dashboards/*_spec.rb                  # eligibility, params validator, calculator, token, stored_result, embed_policy
│   ├── services/dashboards/*_spec.rb
│   ├── jobs/dashboards/*_spec.rb
│   ├── requests/dashboards/*_spec.rb             # incl. security_spec.rb (SC-008, SC-009) and perf query-count spec
│   └── system/dashboards/*_spec.rb + page_objects/pages/group_dashboard.rb
└── test/javascripts/
    ├── integration/components/dashboard/*-test.gjs
    └── acceptance/group-dashboard-test.js
```

**Structure Decision**: The feature lives in the existing bundled plugin `plugins/discourse-data-explorer`, following its current layout:
- models, controllers, services and serializers go under `app/…/discourse_data_explorer/`
- non-ActiveRecord domain logic goes under `lib/discourse_data_explorer/`, which is autoloaded by the engine
- Glimmer code goes under `assets/javascripts/discourse/`
- specs go under `spec/` and QUnit tests under `test/javascripts/`

Dashboard-specific code is grouped in `dashboards/` subnamespaces so it stays separate from the existing query code. Core changes are limited to the generic group-history extension point (R12).

## Implementation phasing (guidance for `/speckit-tasks`)

These phases follow the spec's story priorities, so each phase ends with an independently testable story.

1. **Foundation**:
   - settings, migration and models
   - guardian extension and `TileEligibility`
   - the core group-history extension point and plugin action registration
   - feature-flag guards
2. **P1: US1 + US2**:
   - tiles CRUD, layout and params validation
   - `TileRefresher`, the scheduler and **Refresh now**
   - dashboard JSON with relations, the Dashboard and List tabs, grid, tile and editor
   - member read path, perf and query-count spec
3. **P2: US8**:
   - report managers API and modal
   - lapse on leave
4. **P2: US3 + US4**:
   - subscriptions, the next-delivery calculator, the delivery scheduler and job
   - PM and email rendering, manage pages, add a colleague, bounces
5. **P2: US5**: share links (sharing panel, public page, CSV, rate limits).
6. **P3: US6**: embeds (host setting, embed policy, CSP, regenerate).
7. **P3: US7**: export, import preview and confirm, reviewable approval.
8. **Hardening**: the security spec (enumeration, revocation, framing, the non-admin-never-creates-SQL invariant), system specs, lint, and translations review.

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| Referer can be forged by non-browser clients, so embeds are effectively public to anyone holding the key | The key is unguessable and can be regenerated, the host list is admin-only, the Sharing panel shows a publication warning (D5), and requests are rate limited. |
| Refresh backlog on large sites leaves tiles stale | The per-run slice is configurable (hidden cap), refreshes go oldest first, and the UI shows true ages. Monitoring uses the existing Sidekiq metrics. |
| Large stored results inflate the table | Rows are capped by `data_explorer_query_result_limit` (max 10k), there is one row per tile, and results are deleted with their tile. |
| Duplicate deliveries after a job retry | Due recipients are claimed atomically with `UPDATE … RETURNING` before sending ([R10](./research.md#r10-subscription-scheduling-timezones-and-dst-fr-017-fr-025-d8)). |
| CSV PM attachments fail when `csv` is not an authorized extension | The message is still delivered without the attachment and says so. The manager UI shows a hint (mirrors the existing automation validator). |
| The core extension point collides with future core action ids | Plugin ids must be ≥ 1000, and a duplicate registration raises at boot. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

There are no Constitution Check violations. The following entry is recorded for reviewer visibility only:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| (Not a violation) Generic core change: plugin-registrable `GroupHistory` actions | FR-042 requires entries in the group's activity log, and `GroupHistory.actions` is a closed core enum | Reusing `change_group_setting` with a custom subject mislabels the entries and makes them unfilterable. A plugin-only audit table would not appear in the group's logs ([R12](./research.md#r12-group-activity-log-entries-fr-042)). |
