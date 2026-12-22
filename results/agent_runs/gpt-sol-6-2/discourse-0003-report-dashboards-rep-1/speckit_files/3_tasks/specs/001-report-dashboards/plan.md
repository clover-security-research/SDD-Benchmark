# Implementation Plan — Report Dashboards

**Feature ID** — `001-report-dashboards` (detached HEAD)
**Date** — 2026-12-08
**Spec** — [Report Dashboards](spec.md)

## Summary

Extend bundled Data Explorer with a saved dashboard for each eligible group, using a default-off plugin setting. Background jobs run reports under the current tile editor's authority, and group views, downloads, delivery and publishing share a policy and audience projection layer. Add versioned dashboard transfer through the same validation and authorization services used by the editor.

## Technical Context

| Area | Repository baseline and design |
|---|---|
| Language and framework | Ruby 4.0.x, Rails, Ember 7.3 with JavaScript and Glimmer templates, SCSS, pnpm |
| Storage and jobs | PostgreSQL plugin tables, Redis for throttling and transient coordination, existing Sidekiq scheduled and queued jobs |
| Primary dependencies | Data Explorer queries, parameters and chart components, Guardian, group membership and history, EmbeddableHost, Discourse PM and mail pipelines |
| Testing | Plugin RSpec request, service, job and browser system specs plus QUnit component and acceptance coverage |
| Platform | Discourse web application on a site or multisite install, with signed-out public and recipient pages |
| Performance | Zero SQL report executions on reads. Bulk-load current tile results and related objects. Measure browser p95 below 400 ms for 12 populated tiles under representative beta conditions. |
| Scale | 24 tiles per group and 10 external addresses per subscription by default. Select up to 200 tiles/site per 15-minute refresh tick, scan deliveries every five minutes, enforce one manual refresh/minute/tile and retain the runner's 10-second query timeout. |

## Constitution Check

**Before research** — The constitution file is an unfilled template. Apply the repository's AGENTS.md rules. Keep controllers thin, use Guardian and Service::Base, validate state changes on the server, and use existing UI primitives, FormKit, translations and accessibility conventions.

**After design** — Pass. The design stays in Data Explorer and uses existing core extension points. At implementation, load the relevant migration, settings, service, frontend and test skills before editing. Use plugin migrations, site settings and tests. Preserve existing report runners, group report routes and automations. Dashboard endpoints use ordinary Rails conventions without a JSON:API Kit framework change. Run targeted tests and changed-file lint before implementation handoff.

## Project Structure

- Feature documents under `specs/001-report-dashboards/` include the [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md) and [validation guide](quickstart.md).
- `plugins/discourse-data-explorer/config/` and `plugin.rb` own routes, settings, localizations and plugin registration.
- Plugin `app/`, `db/migrate/` and `lib/discourse_data_explorer/` own controllers, policies, persistence, services, jobs, projection and file handling.
- Plugin `assets/javascripts/discourse/` extends the group Reports routes, templates and navigation connector. Reuse parameter and chart components and support keyboard ordering alongside drag-and-drop.
- Plugin `spec/` and `test/javascripts/` cover request and browser behavior, with multisite, background job, concurrency and authorization regression cases.

## Design Sequence

1. Establish schema, current-authority policies and publication grants. Wire group Reports tabs, role appointment, picker and transactional tile editing.
2. Add scheduled and manual refresh, revision-checked snapshots and a bulk read path. Integrate shared audience projection with display, charts and CSV.
3. Add recipient scheduling, claims, PM/email delivery and signed-out management and invitation flows. Exercise timezones, stale results and revocation before send.
4. Add share URLs and iframe authorization. Verify unauthorized HTTP responses and nested framing with separate real browser origins.
5. Add versioned export and atomic preview/confirm replacement. Record group history and delivery events, instrument rollout metrics and run the validation matrix.

## Rollout Measurement

Capture weekly unique signed-in dashboard viewers per group, tile impressions and manual group-report runs for dashboarded report IDs through existing instrumentation conventions. Track end-to-end time to visible tiles plus server timings and query counts. Compare Lumen's tile usage with its manual-run beta baseline and collect recurring-report admin time from participating teams before and during beta. Run unassisted workflow exercises with preauthorized fixtures and record completion and revocation outcomes. Keep tokens, SQL, result values and recipient emails out of telemetry.
