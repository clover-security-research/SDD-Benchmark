# Implementation Plan: Report Dashboards

**Branch**: `001-report-dashboards` (detached HEAD; no branch created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-report-dashboards/spec.md`

## Summary

Add team dashboards, subscriptions, share links, intranet embeds and export/import to the bundled
`plugins/discourse-data-explorer` plugin, behind `data_explorer_dashboards_enabled` (default off).
Approach: new plugin-namespaced tables and ActiveRecord models; mutations as `Service::Base`
services; plain Rails controllers (not the JSON:API Kit, so no Kit change or owner approval is
needed); background refresh and delivery through Sidekiq jobs reusing `QueryRunner`,
`ResultFormatConverter`, `ResultToMarkdown` and `ReportGenerator`; every serve/deliver path
re-checks authority at request time (Story 3). Frontend: a Dashboard tab beside List in the group
Reports route, tile components built from ui-kit primitives and FormKit, plus signed-out Ember-free
server-rendered pages for share links, embeds and subscription management.

## Technical Context

**Language/Version**: Ruby (Rails, repo version), TypeScript/JavaScript with Glimmer `.gjs` components
**Primary Dependencies**: Discourse core (Guardian, `Service::Base`, `Jobs`, `RateLimiter`, `EmbeddableHost`, `GroupHistory`, `Email::Sender`, `PostCreator`/`SystemMessage`), plugin's `QueryRunner`, `ResultFormatConverter`, `ReportGenerator`, ui-kit, FormKit, existing chart helper (`data-explorer-chart.gjs`)
**Storage**: PostgreSQL; new tables `data_explorer_dashboard_tiles`, `data_explorer_tile_results`, `data_explorer_report_managers`, `data_explorer_subscriptions`, `data_explorer_subscription_recipients`, `data_explorer_share_links` (see [data-model.md](./data-model.md)). No separate "dashboard" table: a dashboard is the group's tile set (decision R1).
**Testing**: RSpec (`bin/rspec plugins/discourse-data-explorer/spec`, model/service/job/request/system with page objects), QUnit (`bin/qunit plugins/discourse-data-explorer/test`)
**Target Platform**: Discourse web (Linux server, evergreen browsers); email via core mailer
**Project Type**: Web application, Rails plugin with Ember frontend
**Performance Goals**: 12-tile dashboard load p95 < 400 ms with zero report executions (one indexed query for tiles joined to stored results; no per-tile N+1); refresh of up to 200 tiles/site/15 min
**Constraints**: Existing 10 s query timeout and read-only execution unchanged; unauthenticated pages rate limited; revocation effective within 1 minute (checked at every serve, so effectively immediate)
**Scale/Scope**: 24 tiles/dashboard (setting), 10 external recipients/subscription (setting), 100 rows in message tables, stored result bounded by `data_explorer_query_result_limit`

No NEEDS CLARIFICATION remain; decisions are in [research.md](./research.md).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so there
are no constitutional gates to fail. The binding rules are `CLAUDE.md`; each is checked below.

| Rule (CLAUDE.md) | Status | How |
|---|---|---|
| JSON:API Kit: do not change the framework without owner approval | PASS | No change under `lib/json_api_kit`, `app/controllers/json_api_kit`, `config/api_changes`; new endpoints are plain controllers under `/g/:group/reports/...` like existing group-report routes |
| Services for business logic | PASS | One `Service::Base` per mutation; controllers only call services |
| Guardian for authorization | PASS | New `add_to_class(:guardian, ...)` helpers in plugin.rb; `user.guardian` shorthand |
| Security (XSS, CSRF, SSRF, input validation) | PASS | Public pages server-rendered with escaped output; tokens via `SecureRandom`; embed frame-ancestors from `EmbeddableHost`; strong params; no outbound fetches |
| Migrations skill | PASS (to apply at implementation) | Plugin `db/migrate`, `data_explorer_` prefixed tables, indexes, no destructive changes |
| Site settings skill | PASS | Three settings in `config/settings.yml` with i18n descriptions |
| UI: ui-kit, FormKit, BEM, translatable sentence-case strings | PASS | See structure; strings in `config/locales/client.en.yml` |
| Core must not name plugins/libraries in comments | PASS | Only plugin code is touched, plus at most generic core hooks if needed (none identified) |
| 204/200/201 response codes | PASS | Documented per endpoint in contracts |
| Tests via rspec/qunit skills | PASS | See structure |

Post-design re-check: still PASS (no violations; Complexity Tracking empty).

## Project Structure

### Documentation (this feature)

```text
specs/001-report-dashboards/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-api.md
│   ├── dashboard-export-v1.md
│   └── public-pages.md
└── tasks.md            # created later by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/discourse-data-explorer/
├── plugin.rb                                   # settings gate, guardian helpers, scheduled jobs, group_show serializer flag, staff-log hooks
├── config/
│   ├── settings.yml                            # + data_explorer_dashboards_enabled, _dashboard_max_tiles, _subscription_max_external_recipients
│   ├── routes.rb                               # + dashboard, tile, subscription, share, embed, manage routes
│   └── locales/{server,client}.en.yml
├── db/migrate/                                 # one migration per table group
├── app/
│   ├── models/discourse_data_explorer/         # dashboard_tile, tile_result, report_manager, subscription, subscription_recipient, share_link
│   ├── services/discourse_data_explorer/dashboards/   # add_tile, update_tile, remove_tile, reorder_tiles, refresh_tile, set_report_manager, create_subscription, update_recipient, add_colleague, delete_subscription, create_share_link, revoke_share_link, set_embedding, export_dashboard, import_dashboard
│   ├── controllers/discourse_data_explorer/    # dashboards, tiles, subscriptions, share_links, public_tiles (share/embed), subscription_manage
│   ├── serializers/discourse_data_explorer/    # dashboard, tile, subscription, share_link serializers
│   ├── views/discourse_data_explorer/          # server-rendered public share, embed and manage pages (layout without Ember)
│   ├── mailers/discourse_data_explorer/        # subscription email for email-only recipients
│   └── jobs/{regular,scheduled}/               # refresh_dashboard_tile, deliver_subscription; scheduled: enqueue_tile_refreshes, enqueue_subscription_deliveries, revoke_orphaned_authority
├── lib/discourse_data_explorer/dashboards/     # authority check, visibility filter, public-safe result sanitizer, schedule calculator, manage-token, export/import schema
├── assets/javascripts/discourse/
│   ├── components/dashboard/                   # dashboard, tile, tile-form, tile-visualization, sharing-panel, subscription-form, report-managers
│   ├── routes|controllers|templates/group/reports/  # dashboard route as default child, list kept
│   └── connectors/group-reports-nav-item/      # Dashboard tab
├── assets/stylesheets/dashboards.scss          # BEM
└── spec/{models,services,jobs,lib,requests,system}/ , test/javascripts/
```

**Structure Decision**: Everything lives in the existing bundled plugin; core is untouched. Public
pages are server-rendered ERB (small, no JS bundle, safe for signed-out and framed use).

## Complexity Tracking

No constitution violations to justify.
