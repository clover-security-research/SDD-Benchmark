# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

## Summary

Add a built-in appeal workflow around durable snapshots of eligible moderation decisions. Each decision receives a stable reference and its own case, whether or not an appeal has been filed. Cases support party access, shared submissions and evidence, reviewer routing and decisions, application of supported outcomes, notifications, and privacy-safe reporting. The implementation integrates with existing moderation and DSA reporting flows while keeping appeal history independent of mutable staff logs and reviewable queue history. See [research.md](research.md) for implementation choices and existing integration points.

## Technical Context

**Language/Version**: Ruby 4.0.7, Rails 8.1; JavaScript/Glimmer frontend (see `Gemfile.lock` and `package.json`)

**Primary Dependencies**: Existing Discourse Rails services, ActiveRecord, Guardian, Ember/Glimmer UI, existing notification and upload systems; no new runtime dependency planned.

**Storage**: PostgreSQL (`db/structure.sql`) for decisions, cases, parties, messages, evidence metadata, outcomes, and access grants; Redis for short-lived verification state/rate limiting where appropriate; existing upload storage and `UploadReference` for files.

**Testing**: RSpec via `bin/rspec`; QUnit via `bin/qunit`; frontend and backend tests follow the repository's existing suites.

**Target Platform**: Discourse Rails web application and Ember frontend, on the existing per-site database and job infrastructure.

**Project Type**: Full-stack web application.

**Performance Goals**: Paginated and indexed reviewer queues and register queries; no unbounded case or evidence loads; perform legacy decision enrollment and email digests asynchronously. The spec's operational target is 90% of appeals decided within 14 days and median under 5 days at design-partner sites.

**Constraints**: Appeals require DSA/reporting to be enabled. Case and evidence access is restricted to parties and eligible reviewers. Individual reviewer identities stay private to parties. Six-digit verification codes need expiry, rate limiting, attempt limits, and constant-time verification. Decision evidence and snapshots must remain stable after source content changes. Outcome application must be idempotent and visibly pending when it cannot complete.

**Scale/Scope**: Core feature across recorded moderation decisions, affected members, notice submitters, representatives, moderators, and administrators. Existing eligible decisions need a bounded, resumable enrollment/backfill path when the feature is enabled.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only bracketed template placeholders and no ratified principles, constraints, or governance rules. There are therefore no constitution-defined gates to fail. The repository's applicable engineering constraints are reflected in this plan: reuse core Rails/Guardian patterns, keep business logic in services, add database indexes for access paths, use existing UI primitives and translations, and keep public data privacy-scoped.

**Gate result**: Pass; no enforceable constitution content exists. No unjustified architecture exception is identified.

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
└── tasks.md              # Created by the separate speckit-tasks step
```

### Source Code (repository root)

```text
app/
├── controllers/          # Appeal party, reviewer, access-verification, register and export endpoints
├── models/               # Decision snapshots, cases, parties, submissions, evidence, access grants
├── services/             # Capture, filing, joining, routing, outcome application and access policies
├── jobs/                 # Legacy enrollment, notifications/digests and pending outcome retries
├── serializers/          # Party/reviewer case views and privacy-safe register entries
└── mailers/              # Verification and accountless case-update messages
config/
├── routes.rb
└── site_settings.yml     # Feature, team, routing, period, register and dispute-information settings
db/
├── migrate/              # Tables, constraints and indexes for appeal records
└── structure.sql
frontend/discourse/
├── app/routes/           # My appeals, party case and public register routes
├── app/components/       # Shared case timeline, evidence and submission UI
├── admin/routes/         # Appeal configuration if generated settings UI is insufficient
└── tests/                 # QUnit coverage for appeal UI and flows
spec/
└── requests|models|services/  # RSpec coverage for endpoints, access, state transitions and outcomes
```

**Structure Decision**: Implement within Discourse core, using existing Rails models/services/controllers and Ember frontend organization. The feature is integrated with moderation, DSA reporting, uploads, user notifications, and admin settings, so it does not belong in a standalone plugin or project. Keep case authorization and domain operations in appeal-specific services/policies; use controllers as thin adapters. Avoid modifying JSON:API Kit because the planned interfaces fit the repository's existing REST/JSON controller conventions.

## Phase 0: Outline & Research

Completed. Repository patterns and design choices are recorded in [research.md](research.md). No unresolved technical clarification remains; product defaults absent from the specification are chosen there and in [data-model.md](data-model.md).

## Phase 1: Design & Contracts

Completed. [data-model.md](data-model.md) defines the persistence model, validation, and state transitions. [contracts/appeals-api.md](contracts/appeals-api.md) defines endpoint behavior and authorization boundaries. [quickstart.md](quickstart.md) gives implementation validation scenarios and commands.

### Constitution Check (post-design)

The constitution remains a placeholder template with no gates. The design follows existing Discourse storage, service, Guardian, notification, upload, and frontend patterns; adds indexed data access and asynchronous bulk work; and separates private case data from the public register projection. No gate violation or additional complexity exception is identified.

## Complexity Tracking

No constitution gate violations. The separate appeal decision and case records are required to preserve immutable, party-visible case history independently of `UserHistory` and mutable `Reviewable` lifecycle data.
