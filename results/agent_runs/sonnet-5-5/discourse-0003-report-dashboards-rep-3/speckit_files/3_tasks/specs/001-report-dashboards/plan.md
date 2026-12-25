# Implementation Plan: Report Dashboards

**Branch**: `001-report-dashboards` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-report-dashboards/spec.md`

## Summary

Add team dashboards, subscriptions, share links, embeds and export/import to the bundled
`plugins/discourse-data-explorer` plugin, behind a new off-by-default site setting.

Technical approach (details in [research.md](./research.md)):

- **Stored results, never live runs.** A `Tile` points at a `Query` plus saved parameters. A scheduled
  dispatcher enqueues per-tile refresh jobs (oldest first, capped at 200 per cycle). Each job runs the
  query through the existing `DataExplorer.run_query` path (10 s timeout, read-only) as the tile's
  refreshing user and stores one `TileResult` row per tile. Every channel reads only this row.
- **One access gate for every read.** A single `Dashboards::Access` policy object is used by the dashboard
  API, subscription delivery, share links, embeds and CSV download, and re-checks current access at read
  time (FR-020). Nothing caches an "allowed" decision.
- **Per-viewer cards.** The stored result holds raw columns and rows only. Related-object cards (users,
  topics, posts, badges, groups) are resolved at read time with the existing
  `DataExplorer.add_extra_data`, using the viewer's guardian, or an anonymous guardian for outside
  channels (FR-007).
- **Outside channels are server-rendered, standalone pages.** Share, embed and manage pages are ERB
  views with a minimal layout and no Ember boot, so they work for signed-out visitors, on
  `login_required` sites, and inside frames.
- **Unguessable addresses.** Share links use a 256-bit random secret (stored as a digest). Manage links use
  a stable random per-recipient secret in the URL path. Embeds use a random non-sequential `public_id`.
  No address contains a sequential number.
- **No JSON:API Kit change.** The new endpoints are plain Rails controllers, like the plugin's
  existing `QueryController`. The Kit (owned by `@discourse/dev-xp`) is used as-is and not modified.
  See "JSON:API Kit" in `CLAUDE.md` and `CODEOWNERS`.

## Technical Context

**Language/Version**: Ruby (Rails, as pinned in the repo `Gemfile`); JavaScript/Glimmer `.gjs` for the
group Reports UI (`.ts` only for platform-level code, so none is planned); SCSS with BEM.

**Primary Dependencies**: Existing in-repo only: `DiscourseDataExplorer` (`QueryRunner`, `DataExplorer`,
`ResultFormatConverter`, `ResultToMarkdown`, `ReportGenerator`), `EmbeddableHost`, `GroupHistory`,
`RateLimiter`, `PostCreator`/`SystemMessage`, `Email::Sender` via `UserNotifications`-style mailers, `Jobs`
scheduler, `Service::Base`, existing `d-*` ui-kit and `data-explorer-chart.gjs`. Drag-to-arrange uses
what the ui-kit already offers; if it offers nothing, tiles get keyboard-operable "move earlier/later"
controls and drag is added only with an existing in-repo dependency (no new npm package; see research R10).

**Storage**: PostgreSQL. New plugin tables `data_explorer_dashboards`, `_dashboard_report_managers`,
`_dashboard_tiles`, `_dashboard_tile_results`, `_dashboard_subscriptions`,
`_dashboard_subscription_recipients`, `_dashboard_share_links` (see [data-model.md](./data-model.md)). Plugin
migrations in `plugins/discourse-data-explorer/db/migrate`. No Redis state except `RateLimiter` buckets.

**Testing**: RSpec (`bin/rspec`) — model, service, job, request and system specs with page objects;
QUnit (`bin/qunit`) for components/acceptance. Skills: `discourse-writing-rspec-tests`,
`discourse-writing-js-tests`, `discourse-service-authoring`, `discourse-migration`.

**Target Platform**: Discourse server (Linux, multisite capable) plus the Ember client; mobile and desktop.

**Project Type**: Web application — a Discourse plugin (Rails backend + Ember frontend).

**Performance Goals**: 12-tile dashboard load p95 < 400 ms (SC-001) with no query execution; tile results
at most ~20 min old at/below the cap (SC-008); delivery dispatch within 1 min of due time.

**Constraints**: Existing 10 s query timeout and read-only execution unchanged (FR-011); result payload cap
per tile (research R4); max 24 tiles (setting); max 10 email-only recipients (setting); share/manage/embed
responses must be indistinguishable for invalid/expired/revoked/missing (FR-019, FR-024).

**Scale/Scope**: Tens to low thousands of tiles per site; 200 refreshes per 5-minute cycle per site;
about 7 tables, ~6 controllers, ~8 services, 4 jobs, ~12 components, 3 standalone page templates.

## Constitution Check

`.specify/memory/constitution.md` is the **unfilled template** (placeholders only), so it defines no
project-specific gates. Rather than invent gates, this plan treats the repository's checked-in rules in
`CLAUDE.md` and `.skills/` as the governing standard and checks against them:

| Rule (source) | Status | How the plan complies |
|---|---|---|
| JSON:API Kit is owner-controlled (`CLAUDE.md`, `CODEOWNERS`) | PASS | No Kit changes; plain controllers. |
| Business logic in `Service::Base` services, not controllers | PASS | One service per command (see structure). |
| Guardian-based authorization, `user.guardian` shorthand | PASS | Guardian extensions in the plugin plus `Dashboards::Access`. |
| Plugin work stays inside the plugin; core files not edited | PASS | Only reuses core APIs (`EmbeddableHost`, `GroupHistory`). See note below. |
| Site settings via plugin `config/settings.yml` | PASS | Three settings; `discourse-site-settings` skill. |
| Migrations per `discourse-migration` skill | PASS | Additive migrations only; no post-migrate needed. |
| Security rules (XSS, CSRF, SSRF, rate limits) | PASS | No `innerHTML`; escaped output; POST for state changes; no outbound HTTP. |
| Frontend conventions (ui-kit, FormKit, BEM, i18n, sentence case) | PASS | See structure. |
| Tests required (RSpec + QUnit) | PASS | Planned per story. |

Note: `GroupHistory.actions` is a core enum. The plugin must not edit core, so history entries use the
existing `change_group_setting` action with a distinct `subject` string per event and the details in
`prev_value`/`new_value` (research R9).

**Post-design re-check**: PASS. No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-report-dashboards/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-api.md             # authenticated JSON endpoints
│   ├── public-pages.md         # share / embed / manage pages
│   └── dashboard-export.schema.json
└── tasks.md                    # created later by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/discourse-data-explorer/
├── plugin.rb                         # register setting-gated hooks, guardian helpers, group_show serializer flag
├── config/
│   ├── settings.yml                  # + 3 settings
│   ├── routes.rb                     # + dashboard, public page routes
│   └── locales/{server,client}.en.yml
├── db/migrate/                       # one migration per table group
├── app/
│   ├── models/discourse_data_explorer/dashboard*.rb      # Dashboard, ReportManager, Tile, TileResult,
│   │                                                      # Subscription, SubscriptionRecipient, ShareLink
│   ├── controllers/discourse_data_explorer/
│   │   ├── dashboards_controller.rb  # show, export, import
│   │   ├── dashboard_tiles_controller.rb
│   │   ├── dashboard_report_managers_controller.rb
│   │   ├── dashboard_subscriptions_controller.rb
│   │   ├── dashboard_share_links_controller.rb
│   │   ├── shared_tiles_controller.rb       # public, no login
│   │   ├── embedded_tiles_controller.rb     # public, host-checked
│   │   └── subscription_manage_controller.rb # public, secret in path
│   ├── services/discourse_data_explorer/dashboards/     # CreateTile, UpdateTile, DeleteTile, ReorderTiles,
│   │                                                     # RefreshTile, SetReportManager, CreateSubscription,
│   │                                                     # UpdateRecipient, AddColleague, CreateShareLink,
│   │                                                     # RevokeShareLink, SetEmbedding, ExportDashboard,
│   │                                                     # ImportDashboard
│   ├── jobs/scheduled/               # dispatch_dashboard_refreshes, dispatch_dashboard_deliveries
│   ├── jobs/regular/                 # refresh_dashboard_tile, deliver_dashboard_subscription
│   ├── mailers/discourse_data_explorer/dashboard_mailer.rb
│   ├── serializers/discourse_data_explorer/dashboard_*.rb
│   └── views/discourse_data_explorer/{shared_tiles,embedded_tiles,subscription_manage}/ + layouts/
├── lib/discourse_data_explorer/dashboards/
│   ├── access.rb                     # the single read-time gate
│   ├── stored_result.rb              # duck-typed pg_result over stored rows for add_extra_data
│   ├── parameter_validator.rb        # reuse Query#cast_params, name the failing parameter
│   ├── result_renderer.rb            # viewer-filtered result -> table/number/chart-svg/markdown/csv
│   ├── export_file.rb                # build + strictly validate version 1 file
│   └── access_withdrawal.rb          # event hooks: member removed, report unshared, user deleted/suspended
├── assets/javascripts/discourse/
│   ├── components/dashboard/         # dashboard, tile, add-tile modal, sharing panel, subscriptions panel,
│   │                                 # import/export, managers panel (all .gjs)
│   ├── routes|templates/group/reports/  # dashboard tab as default child of group.reports
│   └── lib/dashboard-*.js
├── assets/stylesheets/dashboard.scss # BEM, `d-dashboard*` is avoided; prefix `de-dashboard`
└── spec/ (models, services, jobs, lib, requests, system + page objects) and test/javascripts/
```

**Structure Decision**: Everything lives in the existing Data Explorer plugin, which already owns group
reports, `/g/:group_name/reports` routes and the `group-reports-nav-item` connector. Domain logic is in
`Service::Base` services under `app/services/discourse_data_explorer/dashboards/` and shared read-path
logic is in `lib/discourse_data_explorer/dashboards/`. Public pages are server-rendered controllers rather
than Ember routes (research R6).

## Complexity Tracking

No constitution violations to justify.
