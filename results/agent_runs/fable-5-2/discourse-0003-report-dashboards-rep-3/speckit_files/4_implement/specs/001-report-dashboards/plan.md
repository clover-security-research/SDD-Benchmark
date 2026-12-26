# Implementation Plan: Report Dashboards

**Branch**: `001-report-dashboards` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-report-dashboards/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add team dashboards to the bundled Data Explorer plugin (`plugins/discourse-data-explorer`), behind `data_explorer_dashboards_enabled` (off by default). A group's report managers arrange **tiles** (one report + saved parameter values + visualization). Tiles are refreshed by background jobs and their results are stored in PostgreSQL; every reading surface (dashboard, subscription delivery, share link, embed) serves the stored result and never runs a report.

Technical approach:

- **Everything lives in the plugin.** New tables, models, `Service::Base` services, classic Rails controllers with ActiveModel serializers, Sidekiq jobs, a mailer, and Glimmer components under the existing `group.reports` Ember routes. No core change is required; the JSON:API Kit is not modified (see [research.md](./research.md) R1).
- **One access choke point.** A single `TileAccess` policy decides, for a tile and an *audience* (member, external recipient, anonymous outside viewer), whether the stored result may be shown. It re-checks on every read that the report exists, is not hidden, is still shared with the group, that the tile's definition still matches the stored result, and that the creator of a link/embed/team subscription still holds the role. Dashboard, deliveries, share pages, embeds and CSV download all call it, so revocation holds everywhere at once (FR-022, FR-049, SC-006, SC-007).
- **Results are stored raw; detail cards are built per viewer.** A stored result holds only columns and rows. Related-object cards are computed at read time with the viewer's own guardian, or with an anonymous guardian plus an explicit public-only filter for outside viewers (FR-016, spec D8).
- **Secrets, not numbers, in public addresses.** Share links, embeds, manage links and colleague confirmations use 256-bit random codes; only a SHA-256 digest is indexed (FR-032, FR-038, FR-046, SC-009).
- **Public pages are server-rendered, script-free HTML** outside the Ember app, so they work on login-required sites, leak nothing about the forum, and have a minimal attack surface (FR-040, FR-047).
- **Import never trusts the file.** A non-admin import can only attach tiles to reports already shared with the group; anything else becomes an inert proposal row that an admin approves through the existing `CreateQuery` service (FR-054–FR-056, SC-008).

## Technical Context

**Language/Version**: Ruby (version pinned by the repository's `.ruby-version`), Rails; JavaScript (Ember + Glimmer `.gjs`) for business-logic UI, per repository convention.

**Primary Dependencies**: Existing only — Data Explorer plugin internals (`DataExplorer.run_query`, `Parameter`, `ResultFormatConverter`, `ResultToMarkdown`, `CreateQuery`), `Service::Base`, Sidekiq via `Jobs`, `RateLimiter`, `DistributedMutex`, `Email::Sender` + `Email::BuildEmailHelper`, `PostCreator`, `EmbeddableHost`, `GroupHistory`, ui-kit (`d-*` components, drag-and-drop modifiers), FormKit, the plugin's existing chart component (Chart.js through `discourse/lib/load-chart-js`). No new gems or npm packages.

**Storage**: PostgreSQL — eight new plugin tables (see [data-model.md](./data-model.md)); stored results as `jsonb`. Redis only for rate limits, mutexes and the refresh budget counter.

**Testing**: RSpec (`bin/rspec`) for models, services, requests, jobs, mailer and system specs; QUnit (`bin/qunit`) for components and unit libs. Linting with `bin/lint --fix`.

**Target Platform**: Discourse server (Linux) and the browsers Discourse supports; public pages must work without JavaScript.

**Project Type**: Plugin inside a Rails + Ember monolith (web application).

**Performance Goals**: Dashboard with 12 tiles served in < 400 ms p95 (SC-001); refresh capacity 200 tiles per 15 minutes per site (FR-021); 99% of deliveries within 10 minutes of schedule (SC-005); revocation visible within 1 minute (SC-006, SC-007 — met at 0 s because checks are live).

**Constraints**: No report execution on any read path (SC-002). Report SQL only from admins (FR-007, SC-008). Existing safeguards for execution reused unchanged: read-only transaction, 10 s statement timeout, `data_explorer_query_result_limit` row cap. Existing recurring-report automations untouched (FR-061). No changes under JSON:API Kit paths in `CODEOWNERS`.

**Scale/Scope**: One dashboard per group, ≤ 24 tiles each (setting, max 100); ≤ 10 external recipients per subscription (setting, max 50); stored result ≤ result row limit (default 1000, max 10 000 rows) and ≤ 2 MB serialized; ~35 JSON endpoints, 6 public pages, 4 scheduled jobs, 3 regular jobs.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The binding project rules are those in the repository's `CLAUDE.md`; they are used as the gates.

| Gate (source: `CLAUDE.md`) | Pre-design | Post-design |
|---|---|---|
| JSON:API Kit is changed only with the owner's approval | PASS — no change planned | PASS — new endpoints are classic controllers; the Kit and `QueryResource` are untouched; `CreateQuery` is called through its existing interface |
| Business logic in `Service::Base` services, not controllers | PASS | PASS — every write has a service (see Project Structure) |
| Authorization through Guardian; `user.guardian` shorthand; state changes only via POST/PUT/DELETE | PASS | PASS — new guardian methods; public GET pages never mutate (FR-034) |
| XSS: escaped output, no `innerHTML`, no raw HTML from untrusted data | PASS | PASS — public pages are ERB with default escaping and no script; `html`-typed columns render as text outside the forum; imported text is plain text |
| Input validated server-side with length limits | PASS | PASS — contracts list limits; parameters validated by the report's own declarations |
| UI from ui-kit primitives, FormKit for forms, BEM CSS, translatable sentence-case strings | PASS | PASS |
| Migrations follow `.skills/discourse-migration` | PASS | PASS — additive tables only, no changes to existing tables |
| HTTP response codes (204 / 200 / 201 rules) | PASS | PASS — see [contracts/http-api.md](./contracts/http-api.md) |
| TLS / SSRF rules for outbound requests | PASS — feature makes no outbound HTTP requests | PASS |
| Tests written with the RSpec / QUnit skills; lint before hand-off | PASS | PASS |
| Knowledge persisted for all developers | PASS | PASS — design is in this directory; plugin `README.md` gets a short feature section during implementation |

No violations; Complexity Tracking is empty.

**Open confirmations carried from the spec** (not gate failures): spec decisions D1–D9 still await sign-off by the PM, eng lead and Data Explorer maintainer. This plan implements the spec as written. Three further points surfaced during planning need the same people's confirmation and are listed in [research.md](./research.md) under "Needs confirmation" (export discloses report SQL to non-admin managers; reports using the per-viewer `current_user_id` parameter cannot be tiles; group activity log entries reuse the existing action type).

## Project Structure

### Documentation (this feature)

```text
specs/001-report-dashboards/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md          # Signed-in JSON endpoints (members, managers, admins)
│   ├── public-pages.md      # Share, embed, manage and confirm pages
│   └── dashboard-file.md    # .dcdashboard.json format, version 1
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

All paths are under `plugins/discourse-data-explorer/`.

```text
plugin.rb                                  # guardian methods, event hooks, requires
config/settings.yml                        # 3 new settings
config/routes.rb                           # new routes (placed before "/g/:group_name/reports/:id")
config/locales/{client,server}.en.yml      # strings

db/migrate/                                # one migration per table (8)

app/models/discourse_data_explorer/
├── dashboard.rb
├── report_manager.rb
├── dashboard_tile.rb
├── tile_result.rb
├── tile_embed.rb
├── share_link.rb
├── subscription.rb
├── subscription_recipient.rb
└── report_proposal.rb

app/services/discourse_data_explorer/dashboards/
├── create_tile.rb  update_tile.rb  destroy_tile.rb  save_layout.rb  request_tile_refresh.rb
├── set_report_manager.rb
├── create_subscription.rb  update_subscription.rb  destroy_subscription.rb
├── add_recipient.rb  remove_recipient.rb
├── update_recipient_settings.rb  unsubscribe_recipient.rb      # also used by the manage page
├── invite_colleague.rb  confirm_colleague.rb
├── create_share_link.rb  revoke_share_link.rb
├── set_tile_embedding.rb
├── reinstate_item.rb  remove_suspended_item.rb
├── export_dashboard.rb  preview_import.rb  import_dashboard.rb
└── approve_report_proposal.rb  reject_report_proposal.rb

app/controllers/discourse_data_explorer/
├── dashboards_controller.rb               # show, layout, export, import, picker, suspended items
├── dashboard_tiles_controller.rb          # CRUD, refresh
├── report_managers_controller.rb
├── subscriptions_controller.rb            # + recipients, reinstate
├── share_links_controller.rb
├── tile_embeds_controller.rb
├── report_proposals_controller.rb         # admin only
├── public/base_controller.rb              # feature gate, no login, no-store, noindex, IP rate limit
├── public/shared_tiles_controller.rb      # /reports/share/:code (+ .csv)
├── public/embedded_tiles_controller.rb    # /reports/embed/:code
└── public/subscription_management_controller.rb   # manage + confirm pages

app/serializers/discourse_data_explorer/
├── dashboard_serializer.rb  dashboard_tile_serializer.rb  tile_result_serializer.rb
├── subscription_serializer.rb  subscription_recipient_serializer.rb
├── share_link_serializer.rb  tile_embed_serializer.rb  report_proposal_serializer.rb

app/views/discourse_data_explorer/public/  # ERB: tile, not_available, manage, confirm
app/views/layouts/discourse_data_explorer/public.html.erb
app/mailers/discourse_data_explorer/subscription_mailer.rb
app/views/discourse_data_explorer/subscription_mailer/   # delivery, colleague_confirmation

app/jobs/scheduled/
├── data_explorer_refresh_tiles.rb         # every minute, budgeted
├── data_explorer_deliver_subscriptions.rb # every minute, claims due recipients
├── data_explorer_reconcile_dashboard_access.rb  # every 5 min: persist suspensions, purge unavailable results
└── data_explorer_cleanup_dashboards.rb    # daily: lapsed colleague invites, results of failed tiles > 24 h
app/jobs/regular/
├── data_explorer_refresh_tile.rb
├── data_explorer_deliver_subscription.rb
└── data_explorer_notify_report_proposals.rb

lib/discourse_data_explorer/dashboards/
├── tile_access.rb                         # the single availability/audience policy
├── audience.rb                            # Member / ExternalRecipient / Outside
├── tile_refresher.rb                      # validates, runs, stores
├── tile_params.rb                         # validation of saved parameter values
├── stored_result_set.rb                   # adapts a stored result to add_extra_data's interface
├── card_builder.rb                        # per-audience detail cards with visibility filter
├── tile_presenter.rb                      # result + state for one audience (JSON, HTML, mail)
├── secret_code.rb                         # generate / digest / lookup
├── schedule.rb                            # next occurrence in a timezone
├── delivery_builder.rb                    # PM raw / email parts / CSV per recipient
├── svg_chart.rb                           # bar and line charts for script-free pages
├── creator_standing.rb                    # is the creator still manager or admin
├── activity_log.rb                        # group activity log writer
├── refresh_budget.rb                      # 200 per 15 min counter
└── dashboard_file.rb                      # parse / validate / build version 1

assets/javascripts/discourse/
├── group-reports-route-map.js             # add "dashboard" (before "/:query_id")
├── routes/group/reports.js  routes/group/reports/index.js  routes/group/reports/dashboard.js
├── templates/group/reports.gjs            # Dashboard | List tabs
├── templates/group/reports/dashboard.gjs
├── components/report-dashboard/
│   ├── grid.gjs  tile.gjs  tile-body.gjs  tile-state.gjs  number-tile.gjs
│   ├── manager-list.gjs  suspended-items.gjs
│   └── modal/ tile-form.gjs  subscribe.gjs  team-subscription.gjs  sharing.gjs  import.gjs
├── lib/report-dashboard-api.js            # ajax wrappers
└── (admin) templates + route for proposed reports under the existing explorer admin page

assets/stylesheets/report-dashboard.scss
assets/stylesheets/report-dashboard-public.scss   # served to the public layout only

spec/
├── models/ services/dashboards/ lib/dashboards/ jobs/ mailers/
├── requests/dashboards/                   # one file per controller + revocation matrix + feature-off matrix
├── system/report_dashboard_spec.rb (+ page objects)
└── fabricators/
test/javascripts/integration/components/report-dashboard/
```

**Structure Decision**: Single plugin, following the layout already used in `plugins/discourse-data-explorer` (`app/{controllers,models,serializers,services,jobs}`, `lib/discourse_data_explorer`, `assets/javascripts/discourse`, `spec`, `test/javascripts`). New server code is namespaced `DiscourseDataExplorer` with dashboard-specific services and libs grouped in a `dashboards/` subfolder so the existing query code stays easy to find. Public, unauthenticated pages get their own controller namespace and base class so their headers and gates cannot be forgotten on one action.

## Design notes for implementers

These are the cross-cutting rules that the individual artifacts rely on.

1. **Feature gate (FR-001).** Every new controller checks `SiteSetting.data_explorer_dashboards_enabled` first and raises `Discourse::NotFound` when off; every job returns early. `requires_plugin` already covers `data_explorer_enabled`. A request spec iterates over every new route with the setting off.
2. **Not-found uniformity (FR-006, FR-042).** Non-members get the same 404 as an unknown group. All public failures (unknown, expired, revoked, suspended, unavailable, tile deleted, feature off) render one template with one status code and identical headers.
3. **Read path (FR-020, SC-002).** No controller action reachable by GET calls `DataExplorer.run_query`. Only `TileRefresher` (from jobs) does. A spec asserts this by stubbing `run_query` to raise during all read requests.
4. **Reads go through `TileAccess` + `TilePresenter`.** No serializer, view or mailer reads `TileResult` directly.
5. **Manager endpoints never accept SQL or group-sharing input (FR-007).** The only place file SQL is stored is `ReportProposal`; the only code that turns it into a report is `ApproveReportProposal`, whose policy is `guardian.is_admin?`.
6. **Roles.** `can_manage_report_dashboard?(group)` = admin, group owner, or member with a `ReportManager` row. `can_see_report_dashboard?(group)` = admin or member. Moderators have no special standing.
7. **Route order.** The existing `get "/g/:group_name/reports/:id"` would capture `dashboard`; new routes are declared before it and the Ember `dashboard` route before `show`.
8. **Phasing.** User stories map to independently shippable slices in priority order (US1+US2 first). `TileAccess` and `CreatorStanding` ship with US1 so every later slice inherits revocation.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
