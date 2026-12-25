# Implementation Plan: Support Desk

**Branch**: `001-support-desk` (Spec Kit identifier, detached checkout) | **Date**: 2026-12-25 | **Spec**: [Support Desk](spec.md)

**Input**: specs/001-support-desk/spec.md

## Summary

Extend group private messages with one ticket per topic. A bundled plugin owns desk policy, references, mail processing, staff controls, customer sessions and reporting. Route all channels through the same authorized services. Keep public correspondence on the original topic and filter private content before serialization, delivery or export.

## Technical Context

- **Language/Version** — Ruby 4.0, Rails 8.1, JavaScript/Glimmer with Ember 7.3, SCSS and localized Rails views.
- **Primary dependencies** — Discourse plugin API, Guardian, Service::Base, PostCreator, discourse-assign, Action Mailer, Sidekiq, FinalDestination, proposed Prawn renderer.
- **Storage** — PostgreSQL/ActiveRecord, Redis for jobs and throttling, private Discourse uploads.
- **Testing** — RSpec request, service, mail, job and system specs, QUnit rendering and acceptance tests, timed browser replay.
- **Target platform and type** — Bundled Discourse web plugin for browser and email clients, hosted Business and Enterprise availability.
- **Performance goals** — List and detail each below 300 ms p95 to visible content during 5,200 views over 20 minutes after 1,400 resolution emails. Batch-load page associations, index customer lookups, isolate download and PDF workers, avoid shared response caches.
- **Constraints** — Zero private disclosures, 30 tickets per page, 250 MB per linked file, ten-minute evaluation, no automatic conversion or forum login.
- **Scale and scope** — Four beta partners on 1 February 2027, planned 3.7 release on 16 March. Exclusions follow [spec assumptions](spec.md#assumptions).

## Constitution Check

**Before research — pass.** The constitution contains template placeholders only. No ratified gates apply. Repository rules govern authorization, service boundaries, UI, migrations and tests.

**After design — pass.** The design confines core extensions to reusable hooks with unchanged fallback behavior. No JSON:API Kit changes. Use migration and relevant authoring skills during implementation, translate all strings, update Fields and type tests for changed core payloads, and run focused tests and lint. No unresolved design questions.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── web.md
│   └── mail.md
└── quickstart.md
```

### Source Code (repository root)

```text
plugins/discourse-support-desk/
├── plugin.rb
├── config/{settings.yml,routes.rb,locales/}
├── db/migrate/
├── app/{models,services,controllers,serializers,mailers,views,jobs}/
├── lib/discourse_support_desk/
├── assets/javascripts/discourse/{initializers,connectors,components,routes}/
├── assets/stylesheets/
├── spec/{requests,services,jobs,mailers,system}/
└── test/javascripts/{integration,acceptance}/
```

**Structure decision.** Follow plugins/discourse-assign for engine registration and separate plugin tests. Keep domain logic in DiscourseSupportDesk. Add generic hooks only where existing extensions cannot enforce policy, with regression coverage in corresponding core specs.

## Implementation sequence

1. **Foundation and US1 (FR-001–010).** Add additive tables and unique constraints from [data model](data-model.md). Validate inbox, staff groups, private storage and assignment readiness. Admin setup uses DPageHeader and FormKit. Provide a separate lead settings route. Audit changes, support resumable conversion and implement [routing](contracts/mail.md). Index canonical references for authorized PM search.
2. **US2 (FR-005–013).** Enforce Guardian and SQL visibility before enabling ticket writes. Apply one locked mutation service to core post creation, staff API, email and portal. Project current staff capabilities into sidebar controls. Bind topic-navigation, topic-list-after-title and both search title suffix outlets. Use UI-kit controls and BEM. Test permission revocation with caches warm.
3. **US3 (FR-021–025).** Implement [web contracts](contracts/web.md), isolated portal, customer membership, resolution delivery, ratings, both PDF audiences and deadline checks. Keep HTML and JSON on one public projection. Gate beta on all P1 scenarios.
4. **US4 (FR-014–017).** Build shared macro editor and ordered executor. Follow discourse-templates for addComposerToolbarPopupMenuOption. Reuse the executor from mail, integration and timed rules. Evaluate indexed due rows in batches and recheck under lock.
5. **US5 (FR-018–020, FR-024, FR-026–027).** Add bounded retrieval jobs, audit projections, workflow triggers and scoped dashboard aggregates. Verify [acceptance and release metrics](quickstart.md) before expansion.

## Complexity Tracking

No gate exceptions. [Research](research.md) records trade-offs and defaults.
