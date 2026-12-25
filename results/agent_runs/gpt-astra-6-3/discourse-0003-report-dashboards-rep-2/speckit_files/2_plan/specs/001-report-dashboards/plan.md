# Implementation Plan: Report dashboards

**Branch**: 001-report-dashboards (Spec Kit identifier, detached HEAD) | **Date**: 2026-12-25 | **Spec**: [Report dashboards](spec.md)

**Input**: specs/001-report-dashboards/spec.md

## Summary

Extend bundled Data Explorer with one logical dashboard per eligible group. Managers publish fixed report results. Every surface reads a stored snapshot through a shared authorization policy. Build withdrawal handling alongside the first dashboard so later distribution channels inherit its guarantees.

## Technical Context

- **Language/version** — Ruby 4.0, Rails 8.1, JavaScript/Glimmer and SCSS.
- **Primary dependencies** — Discourse Guardian, Service::Base, Active Record, Sidekiq, Ember, FormKit, UI kit, existing chart loader, PostCreator and Action Mailer.
- **Storage** — PostgreSQL for configuration, results, delivery ledger and events. Redis for job transport and short-lived coordination only.
- **Testing** — RSpec service, request, job and system specs plus QUnit component and acceptance tests.
- **Target platform and project type** — Multisite Discourse web plugin, responsive group UI and signed-out browser surfaces.
- **Performance goals** — Under 400 ms p95 to visible results for 12 tiles with zero report executions. Batch policy reads and related records by type, fetch bounded previews together, defer full rows to pagination and downloads.
- **Constraints** — Default off, read-only ten-second runs, no new SQL authoring rights, no viewer-specific enrichment in shared storage.
- **Scale/scope** — Default 24 tiles per group and ten external addresses per subscription. Schedule at most 200 background candidates per site per quarter hour. Check deliveries every five minutes.

## Constitution Check

Before research, the constitution contains only template placeholders and imposes no ratified gates. Apply AGENTS.md. Keep changes plugin-local, preserve existing APIs and automation, use Guardian and services for permissions and mutations, and leave JSON:API Kit untouched.

After design, these checks pass. Contracts separate read and mutation verbs, require server validation and scope all capabilities. Planned UI uses translated sentence-case strings, escaped output, accessible controls and BEM. Apply repository migration, settings, service, frontend and testing skills when implementing their respective files. No exceptions required.

## Project Structure

### Documentation (this feature)

Under specs/001-report-dashboards/ see [research](research.md), [data model](data-model.md), [interfaces](contracts/dashboard.md) and [validation](quickstart.md). Task generation is separate.

### Source code (repository root)

```text
plugins/discourse-data-explorer/
├── plugin.rb                         Guardian extensions and lifecycle hooks
├── config/{routes.rb,settings.yml,locales/}
├── db/migrate/                       additive plugin tables and indexes
├── app/
│   ├── {models,services,controllers,serializers,mailers}/discourse_data_explorer/
│   └── jobs/{scheduled,regular}/
├── lib/discourse_data_explorer/      execution, projection and transfer helpers
├── assets/javascripts/discourse/     group routes, templates and components
├── assets/stylesheets/
├── spec/{services,requests,jobs,system}/
└── test/javascripts/{integration,acceptance}/
```

**Structure decision.** Use plugin application routes for group and public surfaces and the mounted admin engine for approvals. Keep existing report controllers responsible for direct runs.

## Implementation sequence

1. **Team access and withdrawal (FR-01–09).** Add the three settings in the spec with their stated defaults. Gate on both plugin and dashboard settings and a live destination report. Derive empty dashboards without writes on GET. Add role management, two source sections, audience confirmation, FormKit parameter fields and drag, resize and keyboard controls. Collapse to one ordered column on narrow screens. Reuse result-types and result-columns with viewer-filtered data. Number shows the first numeric cell, charts use the first column as labels and numeric series thereafter. Provide accessible table fallback.
2. **Refresh and invalidation (FR-06–09).** Implement the state machine in the data model. Cover query edits, grant replacement, ownership, delegation, admin and membership changes including bulk paths. Test queued and running work against withdrawal before enabling distribution.
3. **Delivery (FR-10–14).** Build recipient controls, local schedule calculation, refresh barrier, individual dispatch and receipts. Keep automation unchanged. Monitor pending work and ambiguous sends.
4. **Sharing (FR-15–17).** Add Sharing controls, narrow signed-out renderers and CSV. Verify browser enforcement with cookies blocked and approvals changed mid-session.
5. **Transfer (FR-18–20).** Add admin approval management and manager preview, then atomic replacement. Retain dashboard identity and retire old tile dependencies.
6. **Measurement (FR-21).** Instrument writes and reads as each surface lands. Separate interactive query runs from worker executions. Collect client open-to-render timings and distinct group viewers before beta. Use [acceptance checks](quickstart.md) for release review. Disable via the flag to suspend processing while retaining configuration.
