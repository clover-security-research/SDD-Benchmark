# Implementation plan — Report dashboards

**Feature branch identifier** — `001-report-dashboards` (detached checkout at `b69b9c02e63`)  
**Date** — 2026-12-08  
**Input** — [Feature specification](spec.md)

## Summary

Extend bundled Data Explorer with a per-group dashboard that opens on stored results. Reuse report definitions, shares, parameter handling and result components. Add plugin-managed tile refresh, recipient delivery, revocable outside viewing and portable dashboard configuration. Check current authorization and project stored data for each audience on every response and before delivery.

## Technical context

| Area | Repository and feature decisions |
| --- | --- |
| Languages | Ruby 4.0.x as declared in Gemfile, Rails/Active Record, Ember/Glimmer JavaScript and SCSS. Use the Node range and pnpm pin in root package.json. |
| Dependencies | Existing plugin Rails engine, Guardian, Service::Base, Discourse scheduled/regular Sidekiq jobs, Action Mailer, upload and group history infrastructure, UI kit and FormKit. Reuse existing chart loader and result components. |
| Storage | PostgreSQL for configuration, snapshots and job claims, Redis/Sidekiq for queueing and short throttle locks. |
| Tests | Plugin RSpec services, requests, jobs and system specs plus QUnit for component and route behavior. |
| Target | Discourse web deployments with bundled Data Explorer, including multisite workers and current supported browsers. |
| Performance | p95 within 400 ms to render 12 previously refreshed tiles, zero query runs on reads. Batch snapshot, current grant and reference lookups and measure the browser route through render completion. |
| Constraints | Feature defaults off. Background scan every 15 minutes, 200 tiles per site, refresh-now once a minute per tile, delivery scan every five minutes. Use existing read-only SQL and row limits. |
| Scope | One dashboard per group, default cap 24 tiles and 10 external participants per subscription. Group web UI, system PM and email, public tile/CSV, approved browser embeds, v1 configuration transfer. |

## Constitution check

The checked-in Spec Kit constitution is an unfilled template. It supplies no ratified project gates. Apply the repository AGENTS.md and dev guides as the project constraints.

- **Before research — Pass.** Plan within the bundled plugin and current Rails/Ember toolset. Keep SQL authorship and report sharing with admins and preserve existing report flows. No JSON:API Kit modifications are required.
- **After design — Pass.** Controllers delegate validation and authorization to plugin services and Guardian helpers. Data and work are bounded and site-local. The design uses UI kit controls, FormKit and translatable production strings. Integration checks cover current authority, background work and transactional import. Apply the relevant migration, service, settings, frontend and test skills during implementation.

## Project structure

```text
specs/001-report-dashboards/
├── plan.md
├── research.md
├── data-model.md
├── contracts/interfaces.md
└── quickstart.md

plugins/discourse-data-explorer/
├── app/{controllers,models,serializers,services}/discourse_data_explorer/
├── app/jobs/{scheduled,regular}/
├── assets/javascripts/discourse/{components,controllers,routes,templates}/
├── assets/stylesheets/
├── config/{routes.rb,settings.yml,locales/}
├── db/migrate/
├── lib/discourse_data_explorer/
├── spec/
└── test/javascripts/

app/models/group_history.rb
app/services/group_action_logger.rb
config/locales/
```

Keep dashboard domain logic, state, front end and job coordination in Data Explorer. Use narrow core group history support where needed for existing group logs.

## Implementation design

1. **Group dashboard and authority (FR-001–005, FR-007).** Add settings, schema, dashboard policies and group routes. Resolve visible group reports in one batch and require a current destination share even for admins. Derive owner/admin rights live and provide separate delegation controls for current members. Use the existing group route outlet and report components. Validate normalized saved parameters, supported visualizations and tile caps before writes. Keep List at all tile counts.
2. **Refresh and rendering (FR-005–007).** Add a bounded oldest-due scan, per-tile coalescing, and a separate explicit refresh throttle. Update due times after attempts so overflow progresses across cycles. Recheck authorization before SQL and before committing a result. Generation checks discard obsolete results from concurrent edits or imports. Use the same projection for all formats and filter inaccessible references before charting or delivery. Batch the dashboard response and lazy-load chart code through the existing path.
3. **Subscriptions and delivery (FR-008–011).** Build recipient-level recurrence and durable occurrence claims. Request a coalesced background attempt for eligible snapshots older than 15 minutes, wait within bounded job coordination, and select eligible data again before send. Preserve stale age on fallback. Suppress when all tiles are unauthorized/unavailable, or all eligible results are empty and skip-empty is enabled. Use system PM and email with a stable, private, recipient-specific management link. Inspect attachment authorization, retry transitions and DST in request and job specs.
4. **Sharing and embeds (FR-012–013).** Add Sharing controls, live grant lookups, successful page-view counting and a distinct cached-result CSV path. Require admin-approved external output and a current manager grant. Keep public tile identity stable across edits subject to current eligibility. Embed uses current host policy and enforced CSP with a credential-free tile URL. Known browser limits and data policy are in [research](research.md).
5. **Transfer, audit and rollout (FR-014–017, SC-001–005).** Implement portable v1 preview and atomic replacement, including authorized admin query import and sharing. Queue new tiles after commit. Audit required writes in group logs and instrument successful views plus covered manual runs. Compare four-week windows for adoption and admin effort, with design-partner beta on 2027-01-25 and GA target in Discourse 3.7 on 2027-03-16.

## Design artifacts

- [Research and decisions](research.md)
- [Data model and lifecycles](data-model.md)
- [HTTP, UI and file contracts](contracts/interfaces.md)
- [Validation quickstart](quickstart.md)
