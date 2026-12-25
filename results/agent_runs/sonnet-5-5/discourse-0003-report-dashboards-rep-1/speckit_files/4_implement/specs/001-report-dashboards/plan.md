# Implementation Plan: Report Dashboards

**Branch**: `001-report-dashboards` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-report-dashboards/spec.md`

## Summary

Add team dashboards, subscriptions, share links, intranet embeds and export/import to the bundled **Data Explorer plugin** (`plugins/discourse-data-explorer`), behind `data_explorer_dashboards_enabled` (default off).

Technical approach (details in [research.md](./research.md)):

- **Stored results, never live runs.** A tile owns one row of stored result data. A scheduled job picks stale live tiles (oldest first, max 200/cycle) and enqueues one refresh job per tile, which runs the report through the existing `DataExplorer.run_query` as the tile creator. Controllers only read stored rows (FR-010, FR-054).
- **One entitlement choke point.** A single plain-Ruby object, `DashboardTiles::Access`, answers "may this audience see this tile's data?" for the four channels (dashboard, subscription delivery, share link/embed, CSV). It is evaluated at read/send time from current data and never cached in a flag, so revocation is immediate (G5, FR-012, FR-055, SC-003).
- **Entitlement rules reuse existing code.** Members use `guardian.user_can_access_query?`; adding a tile never touches `data_explorer_query_groups` (FR-007, FR-016).
- **Group-scoped HTTP API** as plain Rails controllers next to the existing `group_reports_*` actions, plus unauthenticated share/embed/manage endpoints with their own controllers, rate limits and headers. **JSON:API Kit is used for nothing new and is not modified** (see Constitution Check).
- **Frontend** adds a Dashboard tab to the existing group Reports route (Glimmer `.gjs`, ui-kit and FormKit, BEM CSS), and three signed-out Ember routes (share, embed, manage).
- **Persistence**: six additive tables in the plugin's migration directory; no changes to `data_explorer_queries`.
- Core gets one small additive change: new `GroupHistory` actions for the activity log (FR-049).

## Technical Context

**Language/Version**: Ruby 3.3 / Rails 8 (repo `Gemfile`), JavaScript + Glimmer `.gjs` (Ember, pnpm workspace), SCSS

**Primary Dependencies**: Discourse core (Guardian, `Service::Base`, `Jobs`, `RateLimiter`, `EmbeddableHost`, `GroupHistory`, `PostCreator`/`SystemMessage`, `Email::Sender`), Data Explorer plugin internals (`DataExplorer.run_query`, `ResultFormatConverter`, `ResultToMarkdown`, `QueryResultDownloader`, `Parameter`), `discourse-automation` is untouched. Frontend: existing `data-explorer-chart` component (Chart.js loader), ui-kit `d-*` components, FormKit

**Storage**: PostgreSQL (six new `data_explorer_dashboard_*` tables, jsonb for parameters and stored results); Redis only through `RateLimiter` and `DistributedMutex`

**Testing**: RSpec (`bin/rspec`: service, model, job, lib, request and system specs with page objects), QUnit (`bin/qunit`), `bin/lint --fix`

**Target Platform**: Linux server running Discourse; desktop and mobile browsers; email clients (PM/email delivery)

**Project Type**: Web application, delivered as a bundled plugin (server + Ember client)

**Performance Goals**: dashboard of 12 tiles < 400 ms p95 (SC-001; constant query count, no N+1, no report execution); share/embed < 2 s (SC-007); deliveries within 10 min of due time for 99% (SC-006)

**Constraints**: refresh ≤ 200 tiles per 15-min cycle per site; table slices of 100 rows; CSV cap = stored result cap (decision D-04, 10,000 rows); public pages rate limited; no report SQL authoring by non-admins (SC-005)

**Scale/Scope**: groups with up to 24 tiles by default, up to ~10 external recipients per subscription, a few hundred subscriptions per site; sites up to a few thousand tiles total

No `NEEDS CLARIFICATION` remain; every open point was decided in research.md.

## Constitution Check

`.specify/memory/constitution.md` is still the **unfilled template** (placeholder principles, no ratified version). There are therefore no ratified gates to violate; this is recorded rather than treated as a pass-by-default. The binding rules for this repository are in `CLAUDE.md` and the skills it names, so the gates below are taken from there.

| Gate (source) | Status | How the plan satisfies it |
|---|---|---|
| JSON:API Kit is not modified without the owner's approval (CLAUDE.md, CODEOWNERS `@Flink`) | PASS | No file under `lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb`, `config/api_changes/` or the Kit specs is touched. New endpoints do not need Kit features: they are group-scoped UI endpoints, unauthenticated pages, and file import/export, which the plugin already serves with plain controllers (`query#group_reports_*`). If implementation finds a Kit gap, it must stop and ask the engineer to contact `@discourse/dev-xp` instead of changing the Kit. |
| Business logic in services (CLAUDE.md, `discourse-service-authoring`) | PASS | Tile, subscription, share link, embed, manager, import/export mutations are `Service::Base` classes under `app/services/discourse_data_explorer/dashboards/`; controllers only call them. |
| Authorization via Guardian (CLAUDE.md Security) | PASS | New `guardian` methods registered with `add_to_class(:guardian, …)` in `plugin.rb`; entitlement object delegates to them. |
| Admin-only SQL and sharing (FR-016, SC-005) | PASS | No new write path to `data_explorer_queries` / `query_groups` except admin-run import, which reuses `CreateQuery`/`AddQueryGroups` under an admin guardian. |
| Migrations skill, site-settings skill (CLAUDE.md) | PASS (to follow) | Tasks load `discourse-migration` and `discourse-site-settings` before writing them. |
| Frontend: ui-kit, FormKit, BEM, translations, sentence case, no empty backing classes (CLAUDE.md) | PASS (to follow) | See Project Structure; strings via `client.en.yml` with placeholders. |
| Security: XSS, SSRF, TLS (CLAUDE.md) | PASS | No outbound HTTP; import never executes file content; imported text is rendered escaped; email/PM bodies built from stored data via existing markdown/escaping helpers. |
| HTTP codes (CLAUDE.md) | PASS | `204` for deletes/pause/unsubscribe, `201` for creates, `200` with body for reads/updates. |
| Typed models follow the server (CLAUDE.md, `discourse-writing-typescript`) | PASS | Plugin already has `model-types.ts`; tile/subscription `Fields` interfaces and type tests are updated with the serializers. No core model's serialization changes. |
| Core is plugin-agnostic in comments/docs | PASS | The `GroupHistory` addition in core uses generic action names and comments. |

**Post-design re-check (after Phase 1)**: unchanged. The one core touch (`GroupHistory` actions) is additive and needs a core reviewer, noted under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-report-dashboards/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── http-api.md                 # Authenticated group-scoped endpoints
│   ├── public-endpoints.md         # Share, embed and manage endpoints
│   ├── delivery-content.md         # PM/email content contract
│   └── dashboard-export.schema.json # `.dcdashboard.json` version 1
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

Existing plugin layout, extended. Everything lives under `plugins/discourse-data-explorer/` except the two core files marked (core).

```text
plugins/discourse-data-explorer/
├── plugin.rb                                  # settings gate, guardian methods, jobs/hooks wiring, group_show serializer flags
├── config/
│   ├── settings.yml                           # data_explorer_dashboards_enabled, ..._max_tiles, ..._max_external_recipients
│   ├── routes.rb                              # dashboard, public, manage routes
│   └── locales/{server,client}.en.yml         # all strings (other locales via translation pipeline)
├── db/migrate/                                # 6 create_table migrations (one per table)
├── app/
│   ├── models/discourse_data_explorer/
│   │   ├── dashboard_tile.rb  dashboard_tile_result.rb  report_manager.rb
│   │   └── dashboard_subscription.rb  dashboard_subscription_recipient.rb  dashboard_share_link.rb
│   ├── services/discourse_data_explorer/dashboards/
│   │   ├── create_tile.rb  update_tile.rb  destroy_tile.rb  arrange_tiles.rb  refresh_tile.rb
│   │   ├── set_report_manager.rb  remove_report_manager.rb
│   │   ├── create_subscription.rb  update_subscription.rb  destroy_subscription.rb
│   │   ├── manage_recipient.rb  add_colleague.rb  subscribe_self.rb
│   │   ├── create_share_link.rb  revoke_share_link.rb  set_embedding.rb
│   │   └── export_dashboard.rb  import_dashboard.rb
│   ├── controllers/discourse_data_explorer/
│   │   ├── dashboards_controller.rb           # show, tiles, arrange, managers, export, import
│   │   ├── dashboard_subscriptions_controller.rb
│   │   ├── dashboard_sharing_controller.rb    # share links + embed toggle (manager side)
│   │   ├── public_dashboard_tiles_controller.rb # share page, embed page, CSV (signed out)
│   │   └── subscription_manage_controller.rb  # signed-out manage page
│   ├── jobs/
│   │   ├── scheduled/enqueue_dashboard_tile_refreshes.rb   # every 5 min, picks ≤200 stale tiles
│   │   ├── scheduled/enqueue_dashboard_deliveries.rb       # every 5 min, claims due recipients
│   │   └── regular/refresh_dashboard_tile.rb  deliver_dashboard_subscription.rb
│   ├── mailers/discourse_data_explorer/dashboard_subscription_mailer.rb (or Email::Sender usage, see research D-09)
│   └── serializers/discourse_data_explorer/dashboard_*_serializer.rb
├── lib/discourse_data_explorer/dashboards/
│   ├── access.rb              # the single entitlement choke point (live? / viewer_can_see?)
│   ├── tile_result_presenter.rb   # slice rows, resolve related cards per audience
│   ├── schedule.rb            # next_run_at with timezone, DST, month-end
│   ├── manage_token.rb        # derive / digest / verify
│   ├── delivery_content.rb    # table + CSV + footer for PM and email
│   └── export_file.rb         # build / parse / validate version 1 file
├── assets/javascripts/discourse/
│   ├── group-reports-route-map.js             # + dashboard, share, embed, manage routes
│   ├── routes/ templates/                     # group.reports index → Dashboard | List tabs
│   ├── components/dashboard/                  # dashboard, tile, tile-editor, sharing-panel, subscribe-modal, import-modal, managers
│   ├── lib/dashboard-tile-visualization.js    # table/number/bar/line selection and fallback
│   └── model-types.ts                         # Fields interfaces for new payloads (+ type tests)
├── assets/stylesheets/dashboards.scss         # BEM
├── spec/                                      # models, services, jobs, lib, requests, system (+ page objects)
└── test/javascripts/                          # QUnit integration + acceptance

app/models/group_history.rb                    # (core) additive action enum values
config/locales/{server,client}.en.yml          # (core) labels for the new group history actions
```

**Structure Decision**: Bundled-plugin web application. Server code follows the plugin's namespaced `DiscourseDataExplorer::` layout; mutations use services; read/serve paths use plain controllers consistent with `query#group_reports_*`. No new top-level directories.

## Complexity Tracking

| Item | Why needed | Simpler alternative rejected because |
|---|---|---|
| Touching core `GroupHistory` | FR-049 requires the group's existing activity log | Plugin-private log would not appear in the group's log UI, contradicting FR-049 |
| Public Ember routes + server-side headers for share/embed/manage | Charts need the existing client chart component; headers (robots, referrer policy, framing) must be per-response | A separate server-rendered page would duplicate chart rendering and still need the same headers |
| Derived (HMAC) manage tokens with stored digest | FR-029 needs byte-identical links across deliveries without storing plaintext | Random token stored in plaintext is simpler but exposes every manage link on a DB read |
| Six tables | Subscriptions, recipients, links and results have different lifecycles and access patterns | Putting results on the tile row bloats the hot listing query (SC-001) |
