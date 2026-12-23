# Implementation Plan: Report Dashboards

**Branch**: `001-report-dashboards` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-report-dashboards/spec.md`

## Summary

Extend the bundled Data Explorer plugin with group dashboards, saved report tiles, shared background result snapshots, recipient-specific scheduled subscriptions, revocable public share links, approved-host embeds, and transactional dashboard import/export. Preserve the existing Group > Reports List view and recurring automations. Gate dashboards with a default-off plugin site setting, recheck current group/report/manager eligibility at every data access, and never execute report SQL in the dashboard view request.

## Technical Context

**Language/Version**: Ruby `~> 4.0.0` (Gemfile); JavaScript/TypeScript with the repository's current Ember/Glimmer stack and Node `^22.22.0 || ^24.13.0 || >=26.0.0`.

**Primary Dependencies**: Discourse Rails application, ActiveRecord, PostgreSQL, Redis for existing user-scoped query caching, Active Job/Discourse jobs, Ember/Glimmer frontend, Data Explorer query execution/formatting. No new external dependency is required.

**Storage**: Plugin-owned PostgreSQL records for dashboards, manager grants, tiles, last-successful raw query snapshots, subscriptions, recipients, public shares, and tile embed permissions. Reuse existing `EmbeddableHost` records for approved external hosts. Enrich cached raw rows for each viewer/recipient Guardian context when returning or delivering results. Redis may coordinate refresh deduplication/rate limiting, but PostgreSQL remains the source of truth for persisted shared snapshots and access state.

**Testing**: RSpec for plugin models, services, jobs, requests, automation conversion, and access lifecycle; QUnit for Group > Reports dashboard and subscription/share UI. Use repository helpers `bin/rspec`, `bin/qunit`, and `bin/lint` in implementation. Planning does not run or add tests.

**Target Platform**: Discourse web application and its supported background job workers; desktop and mobile web clients; approved external iframe hosts; email and private-message delivery.

**Project Type**: Existing Rails + Ember web application; feature is implemented within the bundled `discourse-data-explorer` plugin.

**Performance Goals**: A 12-tile dashboard loads within 400 ms at p95 under normal conditions (SC-001); opening it starts zero report executions (SC-002). Tile refresh is queued in the background at least every 15 minutes when capacity permits, and manual refresh requests are limited to one per tile per minute. A configured dashboard limit defaults to 24 tiles.

**Constraints**: Feature disabled by default; dashboard/list views coexist; use existing Data Explorer report authorization and safe result rendering; no SQL execution on dashboard GET; persist last successful results and truthful refresh times; public capabilities are revocable and revalidated on every request; import is all-or-nothing; preserve existing automations; no JSON:API Kit framework changes; only administrators can author/change SQL or directly share reports with groups.

**Scale/Scope**: One dashboard per group, with a configurable maximum of 24 tiles (default) and 10 email-only recipients per subscription (default). The main latency target applies to 12 tiles; larger dashboards remain openable. The feature spans six user stories and all server/client paths under Data Explorer.

## Constitution Check

The supplied `.specify/memory/constitution.md` is an unfilled template containing placeholder principle names and descriptions; it provides no ratified project-specific gates. For this plan, apply the concrete repository guidance and established patterns:

| Gate | Result | Evidence / design response |
|---|---|---|
| Keep report-domain behavior with its owning plugin | PASS | Existing group reports, query execution, and automations live in `plugins/discourse-data-explorer`; the feature extends those paths. |
| Preserve authorization boundaries and validate server-side | PASS | Manager, group-member, report-share, public-token, and embed-host checks are specified on every relevant request/delivery. Saved parameters and import files receive server-side validation. |
| Keep expensive report work out of request rendering | PASS | Dashboard reads use stored snapshots; scheduled and requested refreshes execute asynchronously. |
| Follow existing app/API framework boundaries | PASS | Use plugin Rails JSON routes and serializers; no change to JSON:API Kit is proposed. |
| Plan database and test changes using repository conventions | PASS | New records use plugin migrations; implementation uses plugin RSpec/QUnit suites and required migration/test authoring guidance. |
| Avoid unnecessary dependencies and preserve existing behavior | PASS | Reuse Data Explorer rendering, CSV, automation, and GroupHistory infrastructure; old list and automations remain supported. |

No unresolved clarification remains for planning. Important implementation boundary: cross-group report selection grants access to the selected result within the destination dashboard only; it does not create a direct `QueryGroup` share. The tile retains the source share used at selection when one exists, and the dashboard stops returning that data if that source share is removed.

**Post-design re-evaluation**: PASS. The Phase 1 model and contracts preserve the same repository boundaries, use explicit access rechecks, and isolate expensive SQL work in jobs. The design introduces no JSON:API Kit change or new external dependency.

## Project Structure

### Documentation (this feature)

```text
specs/001-report-dashboards/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── data-explorer-dashboards.md
└── tasks.md              # Phase 2 output ($speckit-tasks); not created here
```

### Source Code (repository root)

```text
plugins/discourse-data-explorer/
├── app/
│   ├── controllers/discourse_data_explorer/    # Dashboard, subscription, share, import/export actions
│   ├── jobs/regular/                           # Refresh and due-delivery work
│   ├── jobs/scheduled/                         # Bounded stale-refresh/due-subscription enqueuers
│   ├── models/discourse_data_explorer/         # Dashboard, tile, result, manager, subscription records
│   ├── serializers/discourse_data_explorer/    # Dashboard and subscription responses
│   └── services/discourse_data_explorer/       # Policy, refresh, delivery, import/export workflows
├── config/
│   ├── locales/                                # Client and server translations
│   ├── routes.rb                               # Plugin JSON and capability routes
│   └── settings.yml                            # Feature flag and configurable limits
├── db/migrate/                                 # Plugin schema changes
├── assets/javascripts/discourse/
│   ├── components/                             # Dashboard tiles, editor and settings UI
│   ├── routes/group/reports/                   # Dashboard and List route data
│   ├── controllers/group/reports/              # Dashboard interactions
│   └── templates/group/reports/                # Dashboard/List view templates
├── assets/stylesheets/                          # Responsive tile layout and embed presentation
├── spec/                                       # RSpec request/model/service/job/system coverage
└── test/javascripts/                           # QUnit integration/acceptance coverage

app/models/group_history.rb                     # Extend group history action catalog
app/services/group_action_logger.rb             # Log dashboard actions to existing group history
```

**Structure Decision**: Implement in the existing Data Explorer plugin because it owns the current report routes and runtime. Use existing core GroupHistory and EmbeddableHost APIs rather than parallel infrastructure. Add only feature-specific persistence, services, routes, and UI inside the plugin; shared app files change only to register the group-history actions required by FR-029.

## Complexity Tracking

No constitution gate is violated. The multiple persistence records and background jobs are required by recipient-specific scheduling, revocation, authorization changes, and the no-query-on-view performance requirement; they are described in [data-model.md](data-model.md).
