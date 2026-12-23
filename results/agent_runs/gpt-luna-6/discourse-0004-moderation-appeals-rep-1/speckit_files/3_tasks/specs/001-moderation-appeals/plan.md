# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

## Summary

Add a first-party appeal workflow to the existing DSA statement-of-reasons and moderation systems. Persist a separate case for each eligible, classified moderation decision, capture the decision context and its notice submitters, and provide a shared, permission-scoped case conversation, evidence, independent review, outcome application, and an anonymous transparency register. Use Rails services and Guardian policies for state changes and authorization, Discourse’s Ember frontend for member/reviewer flows, existing DSA email verification primitives for accountless access, and the standard admin settings and CSV export patterns.

## Technical Context

**Language/Version**: Ruby 4.0.7; JavaScript with Ember 7.3 (versions from the repository lockfiles)

**Primary Dependencies**: Discourse Rails application (Rails 8.1.4.1), ActiveRecord, PostgreSQL, Redis, Sidekiq jobs, Ember/Discourse UI Kit, FormKit

**Storage**: PostgreSQL for cases, parties, submissions, evidence metadata, event history, and annual reference sequences; existing Upload/UploadReference storage for files; Redis-backed short-lived verification challenges and rate limits

**Testing**: RSpec through `bin/rspec`; QUnit through `bin/qunit`; repository lint through `bin/lint`

**Target Platform**: Discourse web application, including authenticated members, suspended-member appeal mode, reviewers, administrators, and public register visitors

**Project Type**: Full-stack Rails and Ember web application

**Performance Goals**: Paginate case queues and register results; index case status, decision date/type, reference, party identity, and assignment fields used by queue filters; calculate metrics and large exports through bounded queries/background jobs. The specification defines no numeric request-latency target.

**Constraints**: Appeals remain disabled by default and require DSA reporting; no-action decisions need recorded reasons and their own case; each decision is independent; original decision makers are barred from deciding their case; party/reviewer access must be explicit; public fields must be allowlisted and anonymous; accountless browser access expires after 30 days; outcome application must be retry-safe and visibly pending until applied.

**Scale/Scope**: Core Discourse feature across Rails models/services/controllers/jobs and Ember routes/components, site settings/translations, migrations, reviewer/member experiences, administrator reporting/export, and the public register. Support existing eligible statement records by idempotent backfill when the feature is enabled.

## Constitution Check

The repository constitution at `.specify/memory/constitution.md` contains only unfilled template placeholders, so it supplies no ratified principles or enforceable gates. The supplied `AGENTS.md` and existing Discourse conventions guide the design: use services for business rules, Guardian for authorization, site settings for configuration, standard upload access controls, translated frontend strings, and focused RSpec/QUnit coverage.

**Gate result (before research)**: PASS; no operative constitution constraints are available to violate. The feature’s authorization, data minimization, and outcome integrity requirements are addressed directly in this plan.

## Project Structure

### Documentation (this feature)

```text
specs/001-moderation-appeals/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── appeals-api.md
└── tasks.md                 # Created by the separate $speckit-tasks step
```

### Source Code (repository root)

```text
app/
├── controllers/
│   ├── appeals_controller.rb
│   └── admin/appeals_controller.rb
├── jobs/
│   └── appeals/             # Reply notifications, accountless digests, exports/backfill
├── models/
│   ├── appeal_case.rb
│   ├── appeal_case_party.rb
│   ├── appeal_submission.rb
│   ├── appeal_evidence.rb
│   ├── appeal_case_event.rb
│   └── appeal_access_grant.rb
├── serializers/
└── services/appeals/        # Case creation, joining, filing, review, application, export
config/
├── routes.rb
└── site_settings.yml
db/
├── migrate/
└── post_migrate/            # Resumable/idempotent backfill if required
frontend/discourse/app/
├── routes/                  # My appeals, case, reviewer queue, and public register
├── components/              # Case timeline, conversation, evidence, decision controls
└── admin/                   # Appeal metrics/export entry points if not covered by reports UI
config/locales/
spec/
└── ...                      # Model, service, request, job, and system specs
frontend/discourse/tests/
└── ...                      # Unit, rendering, and acceptance tests
```

**Structure Decision**: Implement in the existing Discourse monolith. Keep business rules in `Service::Base` services under `app/services/appeals`, persistence in first-party ActiveRecord models, route authorization in Guardian-backed controllers, and frontend flows in the main Ember application. Extend the existing DSA settings cluster in `config/site_settings.yml`; use standard site settings UI for configuration and existing export/report infrastructure where its authorization and privacy model fit. Do not introduce a plugin or separate application.

## Complexity Tracking

No constitution violations were identified; no complexity exception is required. The separate case/conversation records are necessary because a `Reviewable` is a mutable moderation queue item that can be reopened, while appeals are durable decision-specific records with independent parties, outcomes, and audit history.

## Phase 0: Research

Research decisions, repository evidence, and alternatives are recorded in [research.md](research.md). Decisions that resolve the feature’s open technical questions:

- Treat a ready `DsaStatementOfRecord` as the durable decision source and create one appeal case per eligible statement, rather than one per mutable `Reviewable`.
- Create a recorded statement for a no-action result and link the case to the associated notice/reported content.
- Use dedicated appeal conversation records with Guardian-scoped access; DSA notice private messages do not support accountless parties or the required suspended-member boundary.
- Reuse the six-digit email-verification pattern, but issue a distinct 30-day case-access grant after verification.
- Keep suspended-user sign-in identity isolated from normal site access; a narrow appeal-mode session must be honored in both login and current-user resolution.
- Use the standard site settings UI, admin-only metrics, and queued CSV export, with a separate anonymous projection for the public register.

## Phase 1: Design and Contracts

The entities, relationships, validation, and lifecycle are specified in [data-model.md](data-model.md). The client-facing endpoint contract and privacy boundary are in [contracts/appeals-api.md](contracts/appeals-api.md). End-to-end validation scenarios and repository commands are in [quickstart.md](quickstart.md).

Implementation should preserve the existing decision transaction: when reporting and appeals are enabled, write the decision statement and ensure its appeal case can be created idempotently; do not expose an appeal link until the case reference exists. For already recorded eligible statements, run a resumable backfill and enforce uniqueness in the database. Any outcome that cannot be applied in the decision transaction must leave the case in an explicit `application_pending` state and be retried idempotently.

**Gate result (after design)**: PASS against the available repository guidance. The plan gives each state-changing path a service and authorization boundary, defines separate public/admin/party serializers, reuses standard upload access checks, and preserves an append-only case event trail. The constitution remains an unfilled template, so no additional constitutional gate can be evaluated.
