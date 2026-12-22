# Implementation Plan: Report Dashboards

**Branch**: `001-report-dashboards` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-report-dashboards/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Report Dashboards adds team dashboards to the group Reports area of the bundled Data Explorer plugin (`plugins/discourse-data-explorer`). A report manager places reports that are already shared with the group onto tiles (Table, Number, Bar chart, Line chart), each with validated saved parameters. Background jobs refresh tiles into a stored-result table, so a page view never runs SQL. Members and managers subscribe to tiles or whole dashboards (PM for accounts, email for confirmed external addresses). Managers can create public share links and intranet embeds addressed by secret keys, and can export and import dashboards.

The technical approach follows from one rule. **Every surface re-checks tile authority when it reads** (report still shared with the group, report not hidden, creator still a report manager or admin) through a single `TileAuthority` object. Because of this, access removal takes effect at once without any event plumbing. Event hooks are used only to discard stored results and to clean up. Stored rows are filtered for the **viewer** at read time by reusing `DataExplorer.add_extra_data` through a stored-result adapter, so the person who created or refreshed a tile never decides what other viewers see. All secret links (share, embed, manage) are random keys. The database stores only their SHA-256 digests, plus an HMAC nonce so the link can be shown again. The work is built as Rails models, `Service::Base` services, classic controllers and Ember/Glimmer UI in the plugin. Core needs two small changes that do not name the plugin: a `custom` group-history action with a plugin-registered subject allowlist, and an optional `guardian:` argument on `ResultToMarkdown`, which is a plugin file.

## Technical Context

**Language/Version**: Ruby 3.3+ on Rails 8 (Discourse core), JavaScript/Glimmer (`.gjs`) on Ember 6 for the plugin frontend. TypeScript is used only for the plugin's `model-types.ts` additions.

**Primary Dependencies**: Discourse core (`Service::Base`, `Guardian`, `RateLimiter`, `Jobs::Scheduled`/`Jobs::Base`, `Email::Sender`/`EmailLog`, `PostCreator`, `UploadCreator`, `EmbeddableHost`, `GroupHistory`, `DiscourseEvent`), the Data Explorer plugin internals (`Query`, `QueryGroup`, `Parameter`, `DataExplorer.run_query`, `DataExplorer.add_extra_data`, `ResultFormatConverter`, `ResultToMarkdown`, `data-explorer-chart.gjs`, `query-row-content.gjs`, result-type components), the UI kit (`d-*`, `dDragAndDropSource/Target`, `DModal`, `DPageSubheader`, `DEmptyState`), and FormKit. No new gems or npm packages.

**Storage**: PostgreSQL. Nine new plugin tables are described in [data-model.md](./data-model.md). Redis is used only by `RateLimiter` and job locks. Stored tile results live in PostgreSQL, not in the 24-hour Redis `QueryResultCache`, because they must survive restarts and be inspectable.

**Testing**: RSpec (`bin/rspec`) for models, services, jobs, request specs, security specs and system specs (Capybara page objects). QUnit (`bin/qunit`) for components and acceptance tests. `bin/lint` for both.

**Target Platform**: Linux server (Discourse standard deployment). Evergreen browsers for the Ember UI. Public pages (share, embed, manage) are server-rendered HTML that works without JavaScript.

**Project Type**: Web application. It is a plugin inside the Discourse monorepo, with a Rails backend and an Ember frontend.

**Performance Goals**: The dashboard JSON for 12 tiles takes under 400 ms at p95 (SC-001), with zero `DataExplorer.run_query` calls on a view. Refresh throughput is up to 200 tile refreshes per site per 15-minute cycle (FR-012). 99% of deliveries are sent within 10 minutes of the scheduled local time (SC-004).

**Constraints**: A page view never runs a report. Each refresh runs under the existing read-only, 10-second statement timeout. Stored result payloads are capped at `data_explorer_query_result_limit` rows and 1 MB. No N+1: a dashboard load uses a fixed number of queries regardless of tile count. Public endpoints are rate-limited per IP. All secrets are at least 256-bit random. No core change to the JSON:API Kit (see research R-02).

**Scale/Scope**: Hundreds of groups per site, up to 24 tiles per dashboard (configurable), up to 10 external addresses per subscription, and 50 new external addresses per group per day. The work covers 8 user stories, 48 functional requirements, about 9 new tables, about 30 JSON endpoints, 3 public HTML surfaces, 7 scheduled or regular jobs and about 20 frontend components.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template and has no ratified principles. Gates are therefore taken from the repository's binding project instructions (`CLAUDE.md`) and `.skills/*`. This decision is recorded in [research.md](./research.md), R-00.

| # | Gate (source) | Pre-design | Post-design | Evidence |
|---|---------------|------------|-------------|----------|
| G1 | Business logic lives in `Service::Base` services, not controllers (CLAUDE.md "Services") | PASS | PASS | Every mutation maps to a service in `app/services/discourse_data_explorer/dashboards/` (see contracts/http-api.md, "Service" column) |
| G2 | Authorization through Guardian, `user.guardian` shorthand, POST/PUT/DELETE for state changes, CSRF (CLAUDE.md "Security") | PASS | PASS | New guardian methods are added via `add_to_class(:guardian, …)`. Manage-page changes are CSRF-protected POSTs, and GET is side-effect free (FR-024) |
| G3 | XSS: escaped output only, no `{{{ }}}`/`htmlSafe` of user or report text (CLAUDE.md "Security") | PASS | PASS | ERB uses `<%= %>` only. SVG charts are built with escaped text nodes. Glimmer uses `{{}}` (research R-11) |
| G4 | No JSON:API Kit framework change without owner approval (CLAUDE.md "JSON:API Kit") | PASS | PASS | The feature uses classic controllers. The Kit is neither used nor modified (R-02) |
| G5 | UI built from ui-kit primitives and FormKit forms, BEM CSS, translatable sentence-case strings (CLAUDE.md "JavaScript and UI") | PASS | PASS | Tile editor, subscription and sharing forms use FormKit. Layout uses `dDragAndDrop*`. CSS block `report-dashboard` (R-13) |
| G6 | Migrations follow `.skills/discourse-migration` (CLAUDE.md "Migrations") | PASS | PASS | Only additive `create_table` migrations, with no data backfill. Indexes are created with the tables (data-model.md "Migrations") |
| G7 | N+1 avoidance, `exists?`, bulk ops, `find_each` (CLAUDE.md "Database & Performance") | PASS | PASS | `TileAuthority.for_tiles` preloads in bulk. Jobs use `find_each`/`in_batches`. Discard uses `delete_all` |
| G8 | Response codes: 204 for no-body success, 201 for creates (CLAUDE.md "HTTP Response Codes") | PASS | PASS | Applied throughout contracts/http-api.md |
| G9 | Site settings follow `.skills/discourse-site-settings` | PASS | PASS | Seven settings, all prefixed `data_explorer_dashboards_`/`data_explorer_dashboard_` (contracts/site-settings.md) |
| G10 | Core comments and docs never name plugin features (CLAUDE.md "Comments & Types") | PASS | PASS | Core changes are generic: the `GroupHistory` `custom` action and the subject-allowlist registry (R-09) |
| G11 | Model types follow the server (CLAUDE.md "Comments & Types") | PASS | PASS | New serialized shapes are added to the plugin's `model-types.ts` with a type test (R-14) |
| G12 | Spec security decisions preserved: no non-admin SQL, no cross-group tiles, viewer-scoped cards, secret keys (spec Clarifications) | PASS | PASS | R-03 to R-08, contracts/security-matrix.md |

No violations, so Complexity Tracking lists only the justified additions.

## Project Structure

### Documentation (this feature)

```text
specs/001-report-dashboards/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md            # Authenticated JSON endpoints
│   ├── public-pages.md        # Share link, embed and manage-link surfaces
│   ├── dashboard-export-v1.schema.json  # .dcdashboard.json format
│   ├── deliveries.md          # PM and email delivery content contract
│   ├── site-settings.md       # New settings
│   └── security-matrix.md     # Who can do what, per surface
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
plugins/discourse-data-explorer/
├── plugin.rb                                   # guardian methods, events, svg icons, settings wiring
├── config/
│   ├── settings.yml                            # + dashboard settings
│   ├── routes.rb                               # + /g/:group_name/reports/dashboard/*, /data-explorer/{s,embed,subscriptions}
│   └── locales/{client,server}.en.yml          # + strings (sentence case)
├── db/migrate/2026121200000{1..9}_create_data_explorer_dashboard_*.rb
├── app/
│   ├── models/discourse_data_explorer/
│   │   ├── dashboard.rb  report_manager.rb  dashboard_tile.rb  tile_result.rb
│   │   ├── dashboard_subscription.rb  subscription_recipient.rb
│   │   ├── share_link.rb  dashboard_delivery.rb  dashboard_view.rb
│   ├── services/discourse_data_explorer/dashboards/
│   │   ├── create_tile.rb  update_tile.rb  destroy_tile.rb  update_layout.rb  take_over_tile.rb
│   │   ├── refresh_tile_now.rb  request_report_access.rb
│   │   ├── appoint_report_manager.rb  remove_report_manager.rb
│   │   ├── create_subscription.rb  update_subscription.rb  destroy_subscription.rb
│   │   ├── remove_recipient.rb  take_over_subscription.rb
│   │   ├── create_share_link.rb  revoke_share_link.rb  take_over_share_link.rb
│   │   ├── update_embedding.rb  regenerate_embed_key.rb  take_over_embed.rb
│   │   ├── preview_import.rb  import_dashboard.rb  request_import_reports.rb
│   │   └── manage_link/{confirm,pause,resume,update_preferences,unsubscribe,add_colleague}.rb
│   ├── controllers/discourse_data_explorer/
│   │   ├── dashboards_controller.rb  dashboard_tiles_controller.rb  report_managers_controller.rb
│   │   ├── dashboard_subscriptions_controller.rb  tile_sharing_controller.rb  dashboard_transfers_controller.rb
│   │   └── public/{share_links_controller,embeds_controller,manage_links_controller}.rb
│   ├── serializers/discourse_data_explorer/
│   │   ├── dashboard_serializer.rb  dashboard_tile_serializer.rb  tile_result_serializer.rb
│   │   ├── dashboard_subscription_serializer.rb  subscription_recipient_serializer.rb  share_link_serializer.rb
│   ├── views/discourse_data_explorer/public/   # ERB: share, embed, manage, unavailable
│   ├── views/layouts/discourse_data_explorer/public.html.erb
│   ├── mailers/discourse_data_explorer/dashboard_mailer.rb
│   └── jobs/
│       ├── scheduled/refresh_dashboard_tiles.rb        # every 1 min, 200 / 15 min budget
│       ├── scheduled/deliver_dashboard_subscriptions.rb # every 1 min, enqueues per-recipient
│       ├── scheduled/prune_dashboard_records.rb         # daily
│       ├── regular/refresh_dashboard_tile.rb
│       ├── regular/deliver_dashboard_subscription.rb
│       ├── regular/discard_tile_results_for_query.rb
│       └── regular/destroy_group_dashboard.rb
├── lib/discourse_data_explorer/dashboards/
│   ├── tile_authority.rb       # FR-013 evaluator (bulk)
│   ├── tile_refresher.rb       # runs report, stores rows + column OIDs
│   ├── stored_result.rb        # PG::Result-compatible adapter for add_extra_data
│   ├── result_presenter.rb     # viewer-scoped JSON / markdown / HTML table
│   ├── svg_chart.rb            # static bar/line SVG for public pages
│   ├── schedule.rb             # next_delivery_at (DST, weekdays, month end)
│   ├── secret_key.rb           # random key + HMAC derivation + digest lookup
│   ├── export_file.rb          # v1 serializer/parser/validator
│   ├── delivery_builder.rb     # PM raw + email bodies, CSV
│   ├── group_logger.rb         # GroupHistory(custom) writer
│   └── public_rate_limiter.rb
├── assets/javascripts/discourse/
│   ├── group-reports-route-map.js              # + reports.dashboard (index), reports.list
│   ├── routes/group/reports/{dashboard,list}.js
│   ├── templates/group/reports/{dashboard,list}.gjs  # tabs via DPageSubheader/d-nav-item
│   ├── components/report-dashboard/
│   │   ├── dashboard.gjs  tile.gjs  tile-visualization.gjs  tile-number.gjs  tile-table.gjs
│   │   ├── tile-status.gjs  tile-editor-modal.gjs  report-picker.gjs
│   │   ├── subscribe-modal.gjs  subscriptions-panel.gjs  sharing-modal.gjs
│   │   ├── report-managers-modal.gjs  import-modal.gjs
│   ├── lib/report-dashboard-api.js             # ajax wrappers
│   └── model-types.ts                           # + dashboard field types
├── assets/stylesheets/report-dashboard.scss    # BEM: .report-dashboard, .report-dashboard-tile
├── spec/  (models/, services/dashboards/, requests/dashboards/, requests/public/, jobs/, lib/dashboards/, system/ + page objects, fabricators/)
└── test/javascripts/ (integration/components/report-dashboard/, acceptance/report-dashboard-test.js)

# Core (generic, no plugin naming)
app/models/group_history.rb                      # + custom: 6 action
app/serializers/basic_group_history_serializer.rb # + registry-driven allowlist for custom subjects
lib/discourse_plugin_registry.rb, lib/plugin/instance.rb  # + register_group_history_custom_subjects
config/locales/client.en.yml                     # + group_histories.actions.custom
```

**Structure Decision**: Everything feature-specific lives in the existing `plugins/discourse-data-explorer` plugin and follows its current layout (`app/models/discourse_data_explorer`, `app/services/discourse_data_explorer`, `lib/discourse_data_explorer`, Glimmer components under `assets/javascripts/discourse/components`). Dashboard code is placed in `dashboards/` and `report-dashboard/` sub-namespaces, so it stays separate from the query editor. Core receives only the generic group-history extension point described in R-09.

## Phase Summary

- **Phase 0**: [research.md](./research.md) resolves every open technical decision (R-00 to R-20). No `NEEDS CLARIFICATION` remains.
- **Phase 1**: [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).
- **Post-design Constitution re-check**: all gates pass (table above, "Post-design" column).

### Suggested delivery slices (input to `/speckit-tasks`)

1. **Foundation**: settings, migrations, models, `TileAuthority`, guardian methods, `custom` group-history action.
2. **US1 + US3 (P1)**: tiles CRUD, refresh jobs, viewer-scoped presenter, dashboard UI, access-removal behaviour and security specs.
3. **US2 (P1)**: self subscriptions, schedule engine, PM delivery, manage link (pause, resume, format, time, unsubscribe).
4. **US8 (P3, small, unblocks non-owner managers)**: report-manager appointment.
5. **US4 (P2)**: manager subscriptions, email recipients, confirmation, colleagues, caps, bounce handling.
6. **US5 / US6 (P2)**: share links, embeds, public-sharing kill switch.
7. **US7 (P3)**: export and import.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. The following additions go beyond the minimum and are listed for reviewers:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|----------|------------|-------------------------------------|
| Core `GroupHistory` `custom` action and subject allowlist registry | FR-046 requires these events in the group's activity log, and `GroupHistory.actions` is a closed core enum | Logging under `change_group_setting` would be redacted for group owners by `BasicGroupHistorySerializer`, and would mislabel the events |
| Stored results in a PostgreSQL table instead of reusing `QueryResultCache` (Redis) | Results must outlive a 24 h TTL and restarts, carry failure state, and be discarded deterministically (FR-013) | The Redis cache is keyed per running user, evicts at 50 entries per query and is not authoritative |
| HMAC-derived secret keys (nonce in DB, digest index) | Links must be re-displayable (embed snippet, identical manage link per delivery) without storing usable secrets | Storing plaintext tokens lets a database or backup leak expose every public link. Storing only a digest makes the links impossible to show again |
| Server-rendered SVG for bar and line charts on public pages | Embeds and share links must render without the Ember app (login-required sites, CSP, third-party frames) | Shipping the Ember chart bundle to anonymous iframes widens the attack surface and fails on login-required sites |
