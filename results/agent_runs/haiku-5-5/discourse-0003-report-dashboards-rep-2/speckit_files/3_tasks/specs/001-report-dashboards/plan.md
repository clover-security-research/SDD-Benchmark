# Implementation Plan: Report Dashboards

**Branch**: `001-report-dashboards` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-report-dashboards/spec.md`

**Companion artifacts**: [research.md](research.md) (decisions R1–R20), [data-model.md](data-model.md), [contracts/](contracts/) (management API, public pages, export file v1), [quickstart.md](quickstart.md)

## Summary

Add team dashboards to the bundled Data Explorer plugin. A group's Reports page gets a Dashboard view made of tiles. Each tile is one saved report with saved parameters, a visualization, a title and a size. Views show stored results and never run a report. A background job refreshes results, oldest first, within a site-wide cap. Visibility follows the existing report access rule, so removing a report from a group stops it on every channel. Members can subscribe to a tile or dashboard. Managers can send team subscriptions to external email addresses, who can manage their own delivery through a non-guessable link. Managers can also create expiring share links and intranet embeds, and export or import dashboards between sites.

Technical approach (from research): build inside `plugins/discourse-data-explorer`, with new tables for dashboards, tiles, latest results, subscriptions, recipients and share links. Reuse the query runner, access helpers, query groups, result rendering, PM and email paths. Public pages are server-rendered with no client scripts. The embed route sets its own `frame-ancestors` from the `EmbeddableHost` list. The JSON:API Kit is used as the plugin already uses it, without changes to the Kit.

## Technical Context

**Language/Version**: Ruby on Rails (plugin migrations use `ActiveRecord::Migration[8.0]`); JavaScript and TypeScript on Ember with Glimmer (`.gjs` templates).

**Primary Dependencies**: Existing in-repo only: `discourse-data-explorer` query runner and parameter parser, `JsonApiKit` (used as-is), WarpDrive models for new front-end data, FormKit, ui-kit `d-*` components, the existing chart and result-type components, `Jobs::Scheduled`/`Jobs::Regular`, `PostCreator` with `Discourse.system_user`, `Email::Sender` with `EmailLog`, `EmbeddableHost`, `GroupHistory`, `RateLimiter`. No new external service or gem.

**Storage**: PostgreSQL for new `data_explorer_*` tables and one column on `data_explorer_queries` (`pending_approval`). Redis for the per-window refresh counter and the existing query result cache, which is left unchanged.

**Testing**: RSpec (`bin/rspec`) for models, services, controllers, jobs, mailers and public-page requests. QUnit (`bin/qunit`) for components and acceptance flows. Lint with `bin/lint --fix`.

**Target Platform**: Discourse web application on Linux servers (Sidekiq workers for jobs), modern browsers for the forum, and third-party intranet pages that frame tiles.

**Project Type**: Web application (Rails backend + Ember front end), as a bundled plugin.

**Performance Goals**: Dashboard view with 12 tiles under 400 ms at p95 (SC-001). Zero report executions on any view (SC-002). 99% of scheduled deliveries within 10 minutes of schedule (SC-010).

**Constraints**:
- Views read stored results only (FR-007).
- Report SQL written by admins only; this feature changes nothing there (FR-012). Imported reports are created `pending_approval` and are not run until an admin approves (FR-046).
- Background refresh capped at 200 per site per 15-minute window (FR-051). Refresh runs as the tile creator with the existing read-only and timeout limits (FR-010).
- Public surfaces show only content visible to signed-out visitors (FR-039).
- No change to the JSON:API Kit, which is owned by `@Flink` (CLAUDE.md).
- All display strings translatable and sentence case.

**Scale/Scope**: 24 tiles per dashboard (default, setting), one dashboard per group, 10 email-only recipients per subscription (default, setting), four subscription frequencies, four visualizations, three sizes. Site-level refresh target of at most 200 tiles per 15-minute window.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template. It has no ratified principles, so there is nothing to check against. The project rules in `CLAUDE.md` are used as the gates below. No gate fails.

| Gate (source) | Status | Notes |
|---|---|---|
| Framework change requires owner approval (CLAUDE.md, JSON:API Kit) | Pass | No change to `lib/json_api_kit`, `app/controllers/json_api_kit` or its initializer. Where the Kit cannot model an endpoint, a plain controller is used (research R15). If a Kit change turns out to be needed, the engineer contacts `@discourse/dev-xp`; the plan does not depend on one. |
| Use `pnpm` and `bundle`/`bin/*` helpers (CLAUDE.md) | Pass | Commands in quickstart use `bin/rspec`, `bin/qunit`, `bin/rake`, `bin/lint`. |
| UI from ui-kit primitives; FormKit for forms; BEM CSS (CLAUDE.md) | Pass | Planned in research R16. |
| WarpDrive for new models (CLAUDE.md, `discourse-warpdrive-models`) | Pass | New dashboard/tile/subscription front-end data uses WarpDrive. Existing `models/query.js` left as is. |
| Migrations per `discourse-migration` (CLAUDE.md) | Pass | One new column and new tables; all indexed; no data backfill (research R3). |
| Services for business logic, thin controllers (CLAUDE.md) | Pass | Planned services under `app/services/discourse_data_explorer/` (see structure). |
| Site settings per `discourse-site-settings` (CLAUDE.md) | Pass | Four settings in `config/settings.yml` (research R17). |
| Security: Guardian checks, POST/PUT/DELETE for state change, unguessable tokens, no weakened TLS/SSRF (CLAUDE.md) | Pass, with review items | All state changes use POST/PATCH/PUT/DELETE. Tokens are 32-byte random (R10). Access uses Guardian helpers (R6). Review items: the pending-import path lets a non-admin create a query row (R13); the export includes SQL (R20). Both flagged for review in Complexity Tracking. |
| Responses use 200/201/204 as CLAUDE.md states | Pass | Contract follows the status rules. |
| Core comments name no plugin features (CLAUDE.md) | Pass | The `GroupHistory` addition uses generic action names, with no comments naming the plugin. |
| Activity logging for administrative actions (FR-052) | Pass | Via `GroupHistory` (research R14), a justified core change. |
| Tests required for new behaviour (CLAUDE.md, testing skills) | Pass | Quickstart scenarios map to RSpec and QUnit files to be created in tasks. |

**Result**: PASS. No gate is violated.

## Project Structure

### Documentation (this feature)

```text
specs/001-report-dashboards/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output (/speckit-plan)
├── data-model.md            # Phase 1 output (/speckit-plan)
├── quickstart.md            # Phase 1 output (/speckit-plan)
├── contracts/               # Phase 1 output (/speckit-plan)
│   ├── management-api.md
│   ├── public-pages.md
│   └── export-file-v1.md
├── checklists/
│   └── requirements.md
└── tasks.md                 # Produced by /speckit-tasks (not created here)
```

### Source Code (repository root)

Paths below are real directories in this checkout. New files are marked `(new)`. Changed files are marked `(changed)`.

```text
# Core (small, additive)
app/models/group_history.rb                                  (changed) new GroupHistory actions appended to the enum

# Plugin: discourse-data-explorer
plugins/discourse-data-explorer/
├── plugin.rb                                                (changed) register settings-gated routes, guardian helpers, scheduled jobs, mailer, serializer hooks, GroupHistory use
├── config/
│   ├── settings.yml                                         (changed) four new settings
│   ├── routes.rb                                            (changed) management API, public pages, embed, manage routes
│   └── locales/                                             (changed) en strings
├── db/migrate/
│   ├── <ts>_create_data_explorer_dashboards.rb              (new) dashboards, managers, tiles, tile results
│   ├── <ts>_create_data_explorer_shares_and_subscriptions.rb (new) share links, subscriptions, recipients
│   └── <ts>_add_pending_approval_to_data_explorer_queries.rb (new) pending_approval column
├── app/models/discourse_data_explorer/
│   ├── dashboard.rb, dashboard_manager.rb, tile.rb, tile_result.rb      (new)
│   ├── share_link.rb, subscription.rb, subscription_recipient.rb        (new)
│   └── query.rb                                             (changed) pending_approval scope; approval
├── app/services/discourse_data_explorer/
│   ├── dashboards/save_layout.rb, create_tile.rb, update_tile.rb, remove_tile.rb,
│   │   refresh_tile.rb, set_embed.rb                        (new) Service::Base objects (discourse-service-authoring)
│   ├── share_links/create.rb, revoke.rb                     (new)
│   ├── subscriptions/create.rb, update.rb, destroy.rb, add_colleague.rb, manage_recipient.rb (new)
│   ├── dashboards/export.rb, preview_import.rb, import.rb  (new)
│   └── reports/approve_pending.rb, grant_manager.rb        (new)
├── app/controllers/discourse_data_explorer/
│   ├── dashboards_controller.rb                             (new) plain JSON: dashboard, layout, export/import
│   ├── dashboard_tiles_controller.rb                        (new) tiles, refresh, embed
│   ├── subscriptions_controller.rb                          (new) management endpoints
│   ├── share_links_controller.rb                            (new) management endpoints
│   ├── public_shares_controller.rb                          (new) share page and CSV (no auth)
│   ├── public_embeds_controller.rb                          (new) embed page (no auth, own CSP)
│   ├── subscription_manage_controller.rb                    (new) token-authenticated manage page
│   └── report_managers_controller.rb                        (new) grant/revoke, admin approval
├── app/resources/discourse_data_explorer/
│   ├── dashboard_tile_resource.rb, subscription_resource.rb (new) JsonApiKit resources where the Kit fits (R15)
├── app/serializers/discourse_data_explorer/
│   ├── dashboard_serializer.rb, tile_serializer.rb          (new) locked/unavailable shapes per FR-008, FR-017
├── app/jobs/scheduled/
│   ├── dispatch_dashboard_refreshes.rb                      (new) every minute: oldest due tiles within window cap
│   └── dispatch_dashboard_subscriptions.rb                  (new) every 5 minutes: due subscriptions
├── app/jobs/regular/
│   ├── refresh_dashboard_tile.rb                            (new) runs one tile as its creator
│   └── deliver_dashboard_subscription.rb                    (new) builds once, filters per recipient, sends PM or email
├── app/mailers/discourse_data_explorer/
│   └── dashboard_subscription_mailer.rb                     (new) email to recipients via Email::Sender
├── lib/discourse_data_explorer/
│   ├── dashboards/
│   │   ├── visibility.rb                                    (new) FR-008 rule, FR-017 creator rule, unavailable reasons
│   │   ├── public_safety.rb                                 (new) anonymous-guardian check, R7
│   │   ├── refresh_window.rb                                (new) 200-per-15-minute counter in Redis, R4
│   │   ├── schedule.rb                                      (new) local-time next run, DST rules, R11
│   │   ├── export_format.rb, import_matcher.rb              (new) file format v1, R20
│   │   └── tokens.rb                                        (new) 32-byte URL-safe tokens, R10
│   └── query_runner.rb                                      (changed) refuse pending_approval queries
├── assets/javascripts/discourse/
│   ├── routes/group/reports/dashboard.js                    (new) child route, default when feature on
│   ├── templates/group/reports/dashboard.gjs                (new)
│   ├── controllers/group/reports/dashboard.js               (new)
│   ├── components/dashboard/
│   │   ├── grid.gjs, tile.gjs, locked-tile.gjs, unavailable-tile.gjs    (new) d-* primitives
│   │   ├── tile-editor.gjs, report-picker.gjs                (new) FormKit
│   │   ├── sharing-panel.gjs, embed-snippet.gjs              (new)
│   │   ├── subscription-modal.gjs, team-subscription-form.gjs (new)
│   │   └── import-export-dialog.gjs                          (new)
│   ├── data/                                                 (new) WarpDrive models for dashboard, tile, subscription, recipient
│   ├── connectors/group-reports-nav-item/                    (changed) Dashboard tab beside List
│   └── lib/dashboard-constants.js                            (new)
├── assets/stylesheets/
│   ├── dashboard.scss                                        (new) BEM; public pages reuse
│   └── public-dashboard.scss                                 (new) standalone styles for share and embed pages, light and dark
└── app/views/discourse_data_explorer/                        (new) server-rendered share, embed, manage pages (no scripts)

# Tests
plugins/discourse-data-explorer/spec/
├── requests/dashboards_spec.rb, dashboard_tiles_spec.rb     (new) management API, Guardian rules
├── requests/public_shares_spec.rb, public_embeds_spec.rb    (new) visibility, CSP headers, expiry, revoke
├── requests/subscription_manage_spec.rb                     (new) token access, pause, colleague limit
├── lib/dashboards/*_spec.rb                                 (new) schedule/DST, window cap, visibility, export/import
├── services/discourse_data_explorer/*_spec.rb               (new)
├── jobs/scheduled/dispatch_dashboard_*_spec.rb              (new)
├── jobs/regular/deliver_dashboard_subscription_spec.rb      (new) PM and email, skip-when-empty, per-recipient filtering
└── query_runner_pending_spec.rb                             (new) pending queries cannot run

plugins/discourse-data-explorer/test/javascripts/
├── components/dashboard/*-test.js                           (new) tile states, locked placeholder, FormKit validation
└── acceptance/group-dashboard-test.js                       (new) view default, manager vs member controls
```

**Structure Decision**: Extend the bundled plugin and keep its existing layering: controllers stay thin and call `Service::Base` objects for writes; visibility, scheduling, window and token rules are plain `lib/` modules so they can be unit-tested; background work uses `Jobs::Scheduled` dispatchers that enqueue `Jobs::Regular` workers, so one slow report cannot hold up the minute tick. Public pages render from the stored result without the Ember app. The only core file touched is `app/models/group_history.rb`, for the activity-log actions (research R14).

## Phase 0 summary (research.md)

All technical choices are recorded as decisions R1–R20 with rationale and alternatives. The spec had no `[NEEDS CLARIFICATION]` markers. Five items are carried as verification tasks, not blockers: anonymous serialization of results (R7), CSP `frame-ancestors` retention (R9), JSON:API Kit custom-action and nested-write support (R15), `Email::Sender` without a `User` (R12), and the 200-per-window versus 15-minute freshness trade-off (R4, a product decision already recorded in the spec).

## Phase 1 summary

- **Data model**: five new tables and one new column, with state transitions for tile availability, result freshness, share links, subscriptions, recipients, layout saves and pending imports (data-model.md).
- **Contracts**: authenticated management API (dashboard, tiles, share links, subscriptions, import/export, admin); public pages (share, embed, manage, with headers); export file version 1.
- **Quickstart**: 20 validation scenarios tied to spec user stories and FRs, with setup and test commands.

## Post-design Constitution Check

Re-checked after Phase 1. The design still passes every gate in the table above. The two security review items (non-admin creation of pending queries, SQL in exports) are unchanged from the table and are the items a reviewer should look at first.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. The following deliberate deviations from the simplest design are recorded for review.

| Deviation | Why needed | Simpler alternative rejected because |
|---|---|---|
| Core change to `GroupHistory.actions` (new values) | FR-052 requires the group's own activity log to show dashboard actions. The enum is the only record that appears there. | Writing to `StaffActionLogger` does not show in the group's log. A plugin-only log table would duplicate the group log's filters and permissions. |
| Non-admin path creates a `data_explorer_queries` row (import, `pending_approval = true`) | FR-045 to FR-046 let a manager's file add reports without an admin queue (PRD FR-22), while FR-012 keeps SQL creation admin-only. | Refusing import of unknown reports would miss the cross-site goal (SC-006). Creating them unapproved would run arbitrary SQL. The pending flag is enforced in the runner and the refresh job, covered by tests. Review item. |
| Public pages render server-side with no scripts, outside the Ember app | Signed-out and third-party-framed viewers should not boot the app. Scripts also conflict with the forum's `script-src` policy for framed pages. | Reusing the existing `EmbedController` full-app embed mode boots the whole app for one tile and checks only `request.referer`, which can be absent. |
| Embed route sets its own `frame-ancestors`, ignoring `embed_any_origin` | FR-034 to FR-036 require the host list to be enforced even when the site allows any origin for other embeds. | Relying on the core CSP would make the list unenforced whenever `embed_any_origin` is on. |
| Latest-result table separate from tiles | Layout reads must not load every result; tile results can be large. | A JSON column on the tile row makes every dashboard read load every result. |
| Export includes SQL | The cross-site move (PRD 5.5) needs it; the spec records this as an open item for the Data Explorer maintainer. | Omitting SQL breaks the byte-for-byte match on import (FR-045). |
