# Implementation Plan: Moderation Appeals

**Branch**: `001-moderation-appeals` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-moderation-appeals/spec.md`

## Summary

Add first-party appeals to Discourse's existing DSA-aware moderation flow. Persist an appeal record for every eligible moderation decision, allocate a year-scoped `DSA-<year>-<6-digit number>` reference, and snapshot the decision context. A filed appeal becomes a shared case stream with parties, evidence, reviewer actions, and an auditable outcome. Core Rails endpoints and Guardian checks serve members, email-verified non-account parties, reviewers, and the anonymous register; Ember routes provide member, reviewer, and public experiences. Existing moderation and DSA records remain the source of decision actions and reasons. Appeals use a dedicated case conversation rather than private-message topics because private messages require account participants and cannot be sent by suspended users.

See [research.md](research.md), [data-model.md](data-model.md), [contracts/appeals-api.md](contracts/appeals-api.md), and [quickstart.md](quickstart.md).

## Technical Context

**Language/Version**: Ruby `~> 4.0.0` (Gemfile); JavaScript and TypeScript in the Ember frontend.

**Primary Dependencies**: Rails/ActiveRecord, Discourse `Guardian` and service patterns, Ember/Glimmer frontend, existing DSA reporting and statement-of-record services, Upload/UploadReference, notification and email infrastructure.

**Storage**: PostgreSQL for appeal cases, year counters, parties, submissions, evidence snapshots, and case events; Redis for short-lived email verification and accountless browser access credentials; existing upload storage for files.

**Testing**: RSpec through `bin/rspec`; QUnit through `bin/qunit`; browser/system coverage through the repository's RSpec system test conventions.

**Target Platform**: Discourse web application, including desktop/mobile browsers and email links.

**Project Type**: Existing full-stack Rails and Ember web application; implement this in core Discourse.

**Performance Goals**: Paginate case queues and register results; use indexed lookup by reference, status, decision date/type, and assignment. Register and case reads should not load full histories or evidence for unrelated rows. The spec sets no numeric latency target.

**Constraints**: Appeals require DSA reporting. Keep appeal-only suspension access confined to appeal routes. Case authorization must be checked on every request and upload download. Party-facing serializers, exports, and emails must exclude staff identities, internal notes, usernames, and moderated content where the spec requires anonymity. Backfill must be resumable and safe for large sites. No quantitative site-size or latency limits are specified.

**Scale/Scope**: Core feature spanning moderation decision capture, case workflow and evidence, signed-in and email-verified access, reviewer queue, notifications, admin settings, public register, CSV export, and rollout backfill.

## Constitution Check

The repository constitution at `.specify/memory/constitution.md` is an unfilled template: its principles, constraints, workflow gates, and governance fields remain placeholders. There are no ratified feature gates to evaluate. **Gate: PASS** using the supplied repository instructions and established Discourse conventions: core Rails models/controllers/services, Guardian authorization, site settings, Ember UI, PostgreSQL migrations, and focused RSpec/QUnit coverage.

No feature requirement conflicts with a defined constitutional principle. The dedicated appeal case stream and narrow suspension access exception are necessary for accountless parties and suspended members, who cannot use normal private-message and site-access flows. The concrete controls are specified in [research.md](research.md) and [contracts/appeals-api.md](contracts/appeals-api.md).

## Project Structure

### Documentation (this feature)

```text
specs/001-moderation-appeals/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── appeals-api.md
```

### Source Code (repository root)

```text
app/
├── controllers/                 # Appeal/member/public endpoints and review queue
├── controllers/admin/            # Staff CSV export if kept in admin namespace
├── models/                       # Appeal case, parties, submissions, evidence, events
├── services/                     # Reference allocation, filing, access, routing, decision application
├── jobs/                         # Email verification, notifications/digests, resumable backfill
└── serializers/                  # Party-safe, reviewer, and register projections
config/
├── routes.rb
├── site_settings.yml
└── locales/{client,server}.en.yml
db/
├── migrate/                      # Tables, indexes, and resumable data migration handoff
└── post_migrate/                 # Large historical decision backfill, if needed
frontend/discourse/app/
├── routes/                       # My appeals, case, access verification, register, reviewer queue
├── components/                   # Case timeline, evidence, submission and outcome controls
└── templates/                    # Member and public route templates
frontend/discourse/admin/
└── routes/ and templates/        # Appeals settings or admin register export entry point
spec/
├── models/ services/ requests/   # Domain, service, authorization, and API coverage
└── system/                       # End-to-end member, representative, and reviewer flows
```

**Structure Decision**: Extend Discourse core in its existing Rails and Ember locations. Reuse the DSA statement-of-record flow as decision input, but add appeal-specific persistence and controllers/services. Keep the party conversation in appeal-specific records rather than `Topic`/private-message records. Follow existing admin site-setting pages for configuration; add a dedicated admin page only if settings alone do not provide an appropriate export action.

## Design Decisions

- Create one `ModerationAppeal` record when an eligible decision is recorded, whether or not an appeal is filed. This provides a durable reference, deadline, immutable decision snapshot, and register row. Filing adds submissions and parties to that record.
- Link the appeal to the existing `Reviewable` and, where available, `DsaStatementOfRecord`. Preserve an appeal-owned snapshot of the decision, rule, reason, affected account label, and content at decision time so later moderation edits or deletion do not rewrite the case.
- Allocate references through a locked year-counter row and a unique database index. Backfill only decisions within the configured appeal window that have a statement of reasons, in batches with idempotent creation.
- Store case conversation messages and internal review notes with explicit visibility. Derive separate reviewer and party-facing projections; do not serialize reviewer-only fields and then rely on the frontend to hide them.
- Implement outcome application through existing moderation primitives where possible. Persist a pending-application state and an idempotent retry boundary; send party notices only after successful application. Account deletion remains deleted when overturned. No-action reversal explicitly requeues the content with the appeal attached.
- Use the existing DSA six-digit email verification pattern as a reference for rate limiting and code handling, but issue case-scoped browser credentials for 30-day access. Do not reuse normal private-message access or account email-login tokens.

## Constitution Check (post-design)

The constitution remains an unfilled template, so there are no additional project gates. **Gate: PASS**. The design uses existing application layers, keeps access checks server-side, records consequential actions, and limits public data to the fields specified by the feature. The new tables, auth exception, backfill, and standalone public/admin projections are directly required by the spec; no unjustified architecture expansion is identified.
