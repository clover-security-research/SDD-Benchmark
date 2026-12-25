# Implementation Plan: Report Dashboards

**Branch**: `001-report-dashboards` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-report-dashboards/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Report Dashboards adds, to the bundled Data Explorer plugin and behind a switch that is off by default, a per-group dashboard of report tiles that are refreshed in the background, plus four ways of delivering a tile elsewhere: scheduled subscriptions (personal message or email), share links, intranet embeds, and export / import between sites.

Technical approach, in one paragraph: tiles and their latest results are stored in new plugin tables; a scheduled job refreshes them with the existing read-only, time-limited, row-limited runner and without any user identity. **Every view and every delivery reads the stored result and decides access from current data** (report sharing, group membership, manager role) at that moment, so removing access takes effect everywhere without waiting for a job. Related-object cards are resolved for whoever is looking, never stored. Share links, embeds and manage links are addressed by an unguessable secret and served as standalone, script-free pages that reveal nothing else about the site. A non-admin can never make SQL runnable: imported report definitions wait for an admin's approval.

Details and the reasoning behind each choice are in [research.md](./research.md); entities are in [data-model.md](./data-model.md); interfaces are in [contracts/](./contracts/).

### Decisions made without a human available

Nobody could be asked, so these were decided here and recorded in research.md. Each can be changed in one place.

| # | Decision | Where |
|---|---|---|
| 1 | The dashboard endpoints are plain plugin controllers and services. **The JSON:API Kit is not used and not changed** (see the gate below). | research R2 |
| 2 | One small generic extension point is added to core so plugins can register group activity-log actions. | research R15 |
| 3 | The spec's "allowed list values" for parameters is met by the existing parameter type checks; Data Explorer has no syntax for declaring such a list and none is added. | research R10 |
| 4 | The feature switch is an ordinary site setting, not an "upcoming change". | research R4 |
| 5 | Public pages are server-rendered with no JavaScript; charts there are inline SVG. | research R12 |
| 6 | Secret addresses are derived with HMAC from a stored random key; only a digest is stored for lookup. | research R11 |
| 7 | CSVs in personal messages are access-checked delivery files, not uploads. | research R17 |
| 8 | Imported reports are approved on a Data Explorer admin page, not in the review queue. | research R18 |
| 9 | A report manager who cannot open a tile's report gets a placeholder for it, with no title, parameters or result. | research R5 |

The spec's own departures from the PRD (D1–D9) are implemented as the spec states them and still await the PM and the Data Explorer maintainer.

## Technical Context

**Language/Version**: Ruby 4.0 (Rails 8.1) on the server; JavaScript with Ember 7.3 and Glimmer `.gjs` components in the browser (TypeScript only for platform-level code, none expected here)

**Primary Dependencies**: Discourse core and the bundled `discourse-data-explorer` plugin; Sidekiq 7 with `mini_scheduler` for jobs; `Service::Base` service objects; `ActiveModel` serializers; `RateLimiter`; `DistributedMutex`; `Email::Sender` / `Email::BuildEmailHelper`; `PostCreator`; `EmbeddableHost`; ui-kit (`d-*`), FormKit, float-kit and Chart.js 4 (through `discourse/lib/load-chart-js`) in the app. No new gems or npm packages.

**Storage**: PostgreSQL — eleven new plugin tables (see data-model.md), stored results as `jsonb`. Redis only for rate limits and mutexes. No file-store uploads.

**Testing**: RSpec (models, services, requests, jobs, system specs with page objects) via `bin/rspec`; QUnit component and unit tests via `bin/qunit`; `bin/lint --fix` before hand-off

**Target Platform**: Discourse server on Linux; current evergreen browsers for the app; share, embed and manage pages work in any browser with JavaScript disabled

**Project Type**: Web application — a feature inside an existing Rails + Ember plugin of the Discourse monorepo, with one small addition to core

**Performance Goals**: Dashboard with 12 tiles served in under 400 ms at p95 (SC-001); zero report runs on any view (SC-002); at least 95% of tile views show a result at most 20 minutes old on sites within capacity (SC-003)

**Constraints**: Reports run only with the existing safeguards (read-only transaction, 10 s statement timeout, row limit) and only in background jobs or by today's routes; at most 200 tiles refreshed per 15-minute cycle (configurable per deployment); access removal effective within one minute, in practice on the next request (SC-005); every management action authorised against current role (FR-005); public pages disclose only a tile's title, stored result and age (FR-034); no SQL from a non-admin becomes runnable (FR-006, SC-009); existing group Reports list, report runs and recurring-report automations unchanged (FR-002, FR-057)

**Scale/Scope**: Up to 24 tiles per dashboard by default (max 100); one dashboard per group; results up to the site's row limit (1 000 by default, 10 000 max) and 5 MB per tile; up to 10 outside addresses per subscription by default. Roughly: 11 tables, 11 models, about 30 services, 6 controllers, 5 jobs, 1 mailer, 5 standalone page templates, about 25 Ember components, 1 admin tab, 57 functional requirements across 7 user stories.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholder principle names only), so **the constitution defines no gates and there is nothing to violate**. This is the same finding the spec recorded. Running `/speckit-constitution` would be needed to create real principles; that is outside this step.

In its absence, the repository's own binding instructions (`AI-AGENTS.md` / `CLAUDE.md`) were used as the gates for this plan.

| Gate (source: `AI-AGENTS.md`) | Before research | After design |
|---|---|---|
| **JSON:API Kit**: use its existing API only; no framework change without the owner's request or approval; otherwise explain what it cannot do and ask the engineer to contact `@discourse/dev-xp`. | PASS — no change planned. | PASS — the Kit is neither used nor modified. What it cannot do for this feature (group-nested URLs, non-CRUD actions, atomic multi-record writes, stale-write refusal, file transfer, secret-addressed public pages) is listed with evidence in research R2. **Engineer: if these endpoints should be offered through the Kit, please contact `@discourse/dev-xp` to coordinate with the owner listed in `CODEOWNERS`; nothing in this plan depends on it.** |
| Business logic in `Service::Base` services, not controllers; rate limits in controllers. | PASS | PASS — one service per action; controllers only authorise the route, rate-limit and render. |
| Migrations follow `.skills/discourse-migration`. | PASS | PASS — generated plugin migrations, new tables only, no foreign keys, no app code; the skill is to be loaded before writing them. |
| UI from ui-kit primitives; FormKit for forms; BEM; translatable sentence-case strings; no empty backing classes. | PASS | PASS — primitives named in research R20; one item to verify (reorderable list on a grid) with a ui-kit fallback. |
| Security: escaped output only, guardian-based authorisation, state changes by POST/PUT/DELETE, CSRF, input validation and length limits, no client-only validation. | PASS | PASS — see "Security design" below; public `GET`s never change state; the only CSRF exemption is the RFC 8058 one-click unsubscribe, as core does. |
| HTTP status codes (204 for deletes without a body, 201 for creates with data). | PASS | PASS — contracts follow this. |
| In core, comments and docs describe mechanisms and never name plugin features. | PASS | PASS — applies to the group-history registry (research R15). |
| Site settings in the plugin's `config/settings.yml` with server locale descriptions. | PASS | PASS — research R4. |
| Model types follow the server (`Fields` interface and type test) when serializer output changes. | PASS | PASS — no serializer of an existing model changes; the new endpoints have their own serializers and no frontend model class. |
| Knowledge is persisted for all developers. | PASS | PASS — all decisions are in this directory. |

**Result**: no gate fails; no unresolved clarification remains.

## Project Structure

### Documentation (this feature)

```text
specs/001-report-dashboards/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── group-dashboard-api.md          # members, report managers, admins on a group's dashboard
│   ├── public-pages.md                 # share link, embed, manage and confirmation pages
│   ├── admin-api.md                    # site-wide oversight and import approvals
│   ├── deliveries.md                   # what a subscription delivery contains
│   └── dashboard-export.schema.json    # the <group>.dcdashboard.json file
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
plugins/discourse-data-explorer/
├── plugin.rb                                   # settings predicate, guardian methods, serializer additions, event
│                                               #   hooks, group-history actions, global-setting default
├── config/
│   ├── settings.yml                            # four new settings
│   ├── routes.rb                               # group dashboard, public, admin and delivery-file routes
│   └── locales/{server,client}.en.yml          # strings, setting descriptions, log action labels
├── db/migrate/                                 # one generated migration per new table
├── app/
│   ├── models/discourse_data_explorer/
│   │   ├── dashboard.rb, dashboard_tile.rb, tile_result.rb, report_manager.rb
│   │   ├── share_link.rb, tile_embed.rb
│   │   ├── dashboard_subscription.rb, subscription_recipient.rb, delivery_file.rb
│   │   ├── pending_report.rb, dashboard_view.rb
│   │   └── concerns/secret_address.rb          # stored key, digest lookup, address derivation
│   ├── services/discourse_data_explorer/dashboards/
│   │   ├── create_tile.rb, update_tile.rb, destroy_tile.rb, reorder_tiles.rb, request_tile_refresh.rb
│   │   ├── grant_report_manager.rb, revoke_report_manager.rb
│   │   ├── create_share_link.rb, revoke_share_link.rb, confirm_share_link.rb
│   │   ├── enable_embed.rb, disable_embed.rb, regenerate_embed.rb, confirm_embed.rb
│   │   ├── create_subscription.rb, update_subscription.rb, destroy_subscription.rb
│   │   ├── add_recipients.rb, update_recipient.rb, remove_recipient.rb, confirm_recipient.rb
│   │   ├── invite_colleague.rb, confirm_colleague.rb
│   │   ├── export_dashboard.rb, preview_import.rb, import_dashboard.rb
│   │   └── approve_pending_report.rb, reject_pending_report.rb
│   ├── controllers/discourse_data_explorer/
│   │   ├── dashboards_controller.rb            # view, tiles, layout, refresh, export, import
│   │   ├── dashboard_sharing_controller.rb     # share links and embed
│   │   ├── dashboard_subscriptions_controller.rb
│   │   ├── report_managers_controller.rb
│   │   ├── delivery_files_controller.rb
│   │   ├── admin/dashboards_controller.rb      # oversight and approvals
│   │   └── public/{share_links,embeds,subscription_management}_controller.rb
│   ├── serializers/discourse_data_explorer/    # dashboard, tile, restricted tile, tile result, share link, embed,
│   │                                           #   subscription, recipient, pending report, available report
│   ├── jobs/
│   │   ├── scheduled/data_explorer/schedule_tile_refreshes.rb
│   │   ├── scheduled/data_explorer/deliver_due_subscriptions.rb
│   │   ├── scheduled/data_explorer/reconcile_dashboard_access.rb
│   │   ├── regular/data_explorer/refresh_tile.rb
│   │   └── regular/data_explorer/deliver_subscription.rb
│   ├── mailers/discourse_data_explorer/dashboard_mailer.rb
│   └── views/discourse_data_explorer/public/   # share_link, embed, manage, confirm, unavailable (.html.erb), css
├── lib/discourse_data_explorer/
│   ├── dashboards.rb                           # enabled?, outside_sharing_enabled?, constants
│   ├── dashboards/access.rb                    # who can see / manage / share which tile; reusable scopes
│   ├── dashboards/tile_params.rb               # FR-011 / FR-012 checks
│   ├── dashboards/stored_result_set.rb         # stored result presented like a database result
│   ├── dashboards/audience.rb                  # member, recipient and outside audiences for related objects
│   ├── dashboards/tile_refresher.rb            # run, store, record failure
│   ├── dashboards/schedule.rb                  # next occurrence in a timezone
│   ├── dashboards/delivery_builder.rb          # tiles, tables, CSV for one recipient
│   ├── dashboards/svg_chart.rb                 # bar and line charts for public pages
│   ├── dashboards/export_format.rb             # build, parse and validate the export file; import plan
│   ├── dashboards/report_access_changed.rb     # called from the existing query write paths
│   ├── dashboards/membership_changed.rb        # suspension, cleanup, notifications
│   ├── dashboards/activity_log.rb              # group activity-log entries
│   ├── dashboards/notifier.rb                  # system messages to managers and admins
│   └── result_to_markdown.rb                   # (existing) gains optional guardian: and limit:
├── app/services/discourse_data_explorer/{update_query,replace_query_groups,remove_query_groups,destroy_query}.rb
│                                               # (existing) one added step each: report access changed
├── lib/discourse_data_explorer/{query_updater,query_destroyer}.rb   # (existing) same call
├── assets/
│   ├── javascripts/discourse/
│   │   ├── group-reports-route-map.js          # adds the list route
│   │   ├── routes/group/reports/{index,list}.js, controllers/group/reports/…
│   │   ├── templates/group/{reports,reports/index,reports/list}.gjs
│   │   ├── components/dashboard/               # grid, tile, tile states, table / number / chart renderers,
│   │   │                                       #   tile form, report picker, sharing panel, subscription form and
│   │   │                                       #   list, import and export, report managers panel
│   │   ├── components/modal/                   # tile, sharing, subscription, import modals
│   │   └── lib/dashboard-api.js                # ajax calls for contracts/group-dashboard-api.md
│   └── stylesheets/dashboard.scss              # BEM block de-dashboard
├── admin/assets/javascripts/admin/             # "Dashboards" tab: route, template, components
├── spec/
│   ├── fabricators/dashboard_fabricator.rb
│   ├── models/, lib/dashboards/, services/dashboards/, jobs/, mailers/
│   ├── requests/dashboards/                    # one file per contract area + access matrix + enumeration
│   └── system/dashboards/ (+ page_objects/)
└── test/javascripts/                           # component and unit tests for the new components

# Core (the only changes outside the plugin)
lib/discourse_plugin_registry.rb                # list of plugin-registered group-history actions
lib/plugin/instance.rb                          # register_group_history_action
app/models/group_history.rb                     # actions include registered ones
spec/models/group_history_spec.rb, spec/lib/plugin/instance_spec.rb
```

**Structure Decision**: The feature is added to the existing plugin `plugins/discourse-data-explorer`, following its current folders and the `DiscourseDataExplorer` namespace, with a `dashboards` sub-folder wherever a folder would otherwise mix old and new concerns. Server code is Rails (models, `Service::Base` services, thin controllers, serializers, Sidekiq jobs, one mailer, ERB for the standalone pages); browser code is Ember routes and `.gjs` components under the plugin's `assets/javascripts/discourse`, with the admin tab under `admin/assets`. Core receives one generic registry for group-history actions (research R15). The JSON:API Kit directories listed in `CODEOWNERS` are not touched.

## Design overview

### Access is evaluated when something is shown or sent

| Question | Answered from | Used by |
|---|---|---|
| May this person open the dashboard? | Current membership, or admin | Dashboard endpoints, manage pages of members, deliveries |
| May this person manage it? | Admin, current owner, or mark + current membership | Every management endpoint (FR-005) |
| May this person see this tile? | Report not hidden and shared with one of their groups, or admin | Dashboard, tile detail, deliveries, delivery files |
| May this tile be shared outside? | Report shared with the dashboard's group; both switches on | Sharing panel, outside recipients |
| Is this share link / embed valid? | Not revoked, expired or suspended; the sharing row it was granted under still exists; its responsible manager is still a manager | Public pages |

Hooks on the plugin's own write paths and on core events, and a reconciliation job that runs every minute, keep stored state, the Sharing panel and notifications in step with those answers (research R14). They are not what enforces access.

### Security design

| Concern | Design |
|---|---|
| SQL from non-admins (FR-006, SC-009) | Imported definitions are stored as pending reports and never executed; only an admin's approval, quoting the digest of the SQL they were shown, creates a report. File matching is limited to reports the importer could already choose. |
| Refresh identity (FR-017, D3) | Runs with no user; nothing depends on an account continuing to exist. |
| What cards reveal (FR-013, SC-008) | Resolved per viewer; outside audience sees only what an anonymous visitor could. |
| Markup injection (FR-014) | Escaped text everywhere; trusted-HTML cell types are not used for tiles; public pages have no scripts and a `default-src 'none'` policy. |
| Guessing addresses (SC-007) | 256-bit tokens, digest lookup, identical generic responses, per-IP limits on unknown tokens; no public route takes a numeric id. |
| Link scanners (FR-029) | `GET` never changes state; changes are form `POST`s. |
| Embeds (FR-045, FR-047, D6) | Secret, replaceable address; `frame-ancestors` from the embedding host list; the `Referer` is not trusted. |
| Mail abuse (FR-031) | Limits per inviting recipient, per IP and per address; confirmation before any report data is sent to a colleague; uniform responses. |
| Disclosure through ids | Every authenticated lookup is scoped to the group in the path and to what the caller may see; a tile on another dashboard is `404`. |
| Disclosure of report text (D8) | SQL appears only in an export a report manager requests for reports shared with their own group, in an admin's import confirmation, and on the admin approval page. |
| Backups and secrets | Usable addresses are not stored; they cannot be rebuilt from the database without the site secret. |
| Delivered CSVs (FR-027) | Email: attachment only. Personal message: file served only to the signed-in recipient after re-checking membership and tile access. |

### Delivery order

The user stories are independently shippable in priority order; each row needs the rows above it.

| Step | Delivers | Contains |
|---|---|---|
| 0 | Foundations | Settings and `Dashboards.enabled?`; migrations and models; guardian rules and `Dashboards::Access`; core group-history registry and `ActivityLog`; fabricators |
| 1 | US1 (P1) | Report managers; tile CRUD and layout with parameter checks; stored results, refresh jobs and "Refresh now"; dashboard endpoint with per-viewer cards; Dashboard / List tabs, grid, tile renderers and tile form |
| 2 | US2 (P1) | Report-access and membership hooks; reconciliation job; group deletion cleanup; feature-off behaviour. (The live checks arrive with each later step; this step adds the bookkeeping and is extended as steps 3–6 add things to suspend.) |
| 3 | US3 (P2) | Subscriptions for oneself; schedule arithmetic; delivery by personal message; delivery files; manage page for members |
| 4 | US4 (P3) | Recipients added by managers; outside addresses and email delivery; manage page without sign-in; "Add a colleague"; bounces |
| 5 | US5 (P3) | Share links; public tile page and CSV; SVG charts; FR-039 impact confirmations; admin oversight tab (links) |
| 6 | US6 (P4) | Embed grant; embed page and headers; scheme; oversight tab (embeds) |
| 7 | US7 (P5) | Export; import preview and confirm; pending reports and admin approval |

### Risks

| Risk | Mitigation |
|---|---|
| The reorderable-list primitive may not suit a CSS grid. | Verify first in step 1; fall back to the ui-kit drag-and-drop modifiers with a move menu. |
| 12 tiles with many related objects could exceed 400 ms. | 100-row cap per table tile in the dashboard response; batch related-object lookups across tiles if measurements require it. |
| Core paths that change ownership or membership without firing events. | Access never depends on events; reconciliation job within a minute for bookkeeping and notifications. |
| Rotating the site secret invalidates all addresses. | Documented for operators; same effect as on sessions. |
| The group-history registry is a core change needing a core reviewer. | Small, generic, tested in isolation; if refused, the fallback is the staff action log, which would not satisfy FR-055 for group owners and would need a spec change. |
| SVG charts on public pages look plainer than in-app charts. | Table fallback always available; flagged for the design partner in research. |
| Email silently dropped when the site disables outgoing mail. | The skipped reason is recorded on the recipient and shown to managers. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

There are no constitution violations to justify: the constitution is an unfilled template and defines no principles.

For transparency, the choices that add the most complexity, and why a simpler option was not taken:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Core registry for group-history actions | FR-055 requires entries in the group's activity log, whose action list is fixed in core | Monkey-patching the enum from the plugin is fragile; the staff action log is not visible to group owners |
| Standalone server-rendered public pages with an SVG chart renderer | FR-034 forbids revealing anything else about the forum; pages must work without sign-in and inside an iframe | Booting the Ember app ships site data to outside viewers; a second script bundle needs build changes and a looser content policy |
| Derived (HMAC) addresses with digest lookup | The manage link and embed snippet must be re-displayable and identical every time, yet unguessable | Plain stored tokens turn every database backup into working links to report data |
| Delivery files table | FR-027, and access removal must also apply to CSVs already linked from messages | Uploads are public by URL when secure uploads are off and outlive group membership |
| Three-layer access removal (live checks, hooks, reconciliation) | "At once" (FR-036 – FR-038) with core events missing for several changes | Hooks alone miss owner changes and direct deletes; a periodic job alone is not immediate |
| Pending reports with admin approval | FR-006 / SC-009 (decision D2 in the spec) | Creating reports from an uploaded file lets a report manager run arbitrary SQL |
