# Implementation Plan — Team Accounts

**Branch** — `001-team-accounts` (Spec Kit feature identifier, detached checkout)  
**Date** — 2026-12-09  
**Spec** — [Team Accounts](spec.md)

## Summary

Convert existing users into non-login team identities and derive delegation from existing group roles. Keep public authorship and the ordinary publishing pipeline on the team User, carry the actual operator separately, and apply current personal visibility before acting. Add review, bounded manager switching, shared notifications and equivalent integration access in core.

## Technical Context

- **Language and framework** — Ruby 4.0 with Rails 8.1, Ember 7.3 with JavaScript, TypeScript and Glimmer templates. Use the checkout's runtime constraints in `Gemfile` and `package.json`.
- **Dependencies and storage** — ActiveRecord/PostgreSQL, Redis-backed existing jobs and MessageBus, Guardian, Service::Base, Reviewable, Ember UI Kit/FormKit and the existing DiscourseHub webview and push registration.
- **Testing** — RSpec request, model, service and system specs, QUnit acceptance/component tests, and a DiscourseHub device smoke test.
- **Target and project type** — Existing Discourse server, browser and DiscourseHub webview. Core full-stack feature.
- **Performance and scope** — Default ten teams per site, with the 140-member scenario and no separate writer ceiling. Bound or paginate lists, batch counts and lookups, and avoid loading a whole roster when authorizing an action. Validate writer usability against the two-minute criterion.
- **Constraints** — Preserve original User ID and staff presentation. Deny direct team sign-in across authentication methods. Evaluate actor, author and audience at the request or delivery boundary. Keep the beta and GA defaults and respect admin overrides.

## Constitution Check

The constitution contains template placeholders. Apply the concrete repository rules in `AGENTS.md`.

| Gate | Before research | After design |
| --- | --- | --- |
| Existing stack and structure | Use core Rails and Ember | Pass. Uses existing membership, publishing, review, session, notification and report infrastructure. |
| Authorization and input handling | Guardian checks and validated writes | Pass. Services validate requested targets, role, personal visibility and team capability. Controllers use existing authentication, strong parameters and CSRF. |
| UI and model contracts | UI Kit, FormKit and translations | Pass. Use existing admin, group, composer and menu components. Update relevant model Fields and type tests with serializer changes. |
| Storage and verification | Repository migration, test and lint conventions | Pass. Plan covers transactional transitions, data constraints, bounded queries and end-to-end validation. Load the relevant authoring skills during implementation. |
| JSON:API Kit ownership | Use supported app-level APIs | Pass. Existing Rails endpoint conventions suffice. |

## Project Structure

```text
specs/001-team-accounts/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/interfaces.md
└── quickstart.md

app/
├── controllers/          # Admin, posts, groups, review, sessions, notifications
├── models/               # Team configuration, attribution and Reviewable subtype
├── services/             # Lifecycle and delegated operations
├── serializers/          # Viewer-scoped authoring, attribution and notification data
└── jobs/                 # Mail, push and webhook delivery checks
lib/
├── auth/                 # Session issuance and request identity resolution
├── guardian/             # Delegation and audience checks
└── email/                # Incoming team-address routing
config/                   # Routes, settings, translations and event registration
db/migrate/               # Schema and indexes
frontend/discourse/
├── admin/                # Admin user conversion and recovery
├── app/                  # Group tab, composer, user and notification menus, bylines
├── tests/                # QUnit coverage
└── type-tests/           # Server-backed Fields contracts
spec/                     # Request, lifecycle, integration and system coverage
```

Core is the integration point because account credentials, posting, review, notifications and client identity are shared subsystems. Use Service::Base for new multi-step operations, Guardian for permission predicates, and existing serializers and localized UI primitives.

## Phase 0 — Research

[Research decisions](research.md) resolve identity and credential revocation, actor/author policy, review concurrency, switch boundaries, notification audiences, integration delivery and the rollout defaults.

## Phase 1 — Design

1. Establish team configuration and conversion/reversion services. Coordinate credential locking and site-wide cap enforcement with transactional audit writes. Add shared login and token resolution guards. Allow lifecycle cleanup by admins while the posting feature is disabled.
2. Add a shared delegated authorization policy and wire composer and editing into `PostsController`, `NewPostManager`, `PostCreator` and `PostRevisor`. Preserve simultaneous actor and author context through ordinary moderation. Scope review queues, counts, details and decisions to authorized staff and managers. Commit publication and terminal review state together and publish side effects after commit.
3. Add admin user actions, group Team tab, post attribution and review UI. Use group and roster visibility separately and apply personal visibility to each listed post. Add manager switching, team banner and return action in web and Hub. Cover authentication/options changes with revocation checks and prevent access to credential and personal-account operations from the switched context.
4. Scope shared notifications, unread counts and mutations across actors. Use user-scoped invalidation and fresh reads for badges. Route inbound email and use current group mailbox and device bindings at delivery time. Apply explicit, current webhook entitlement per recipient.
5. Wire staff auditing, group history, aggregate reporting and release defaults. Validate the interfaces and rollout scenarios in the [quickstart](quickstart.md).

See the [data model](data-model.md) and [interface contracts](contracts/interfaces.md) for invariants and proposed request shapes.

## Requirements coverage

| Requirements | Design and validation |
| --- | --- |
| FR-001–005, FR-015, FR-017 | Lifecycle and rollout decisions, credential/session invariants, conversion and staffing scenarios |
| FR-006–009, FR-013 | Composer, edit and review contracts, attribution model, posting and approval scenarios |
| FR-010–012, FR-017 | Switch and notification contracts, inbox/email/device scenarios, live role checks |
| FR-014, FR-016 | REST and event contracts, reporting definitions, integration and audit scenarios |
| SC-001–005 | Beta survey and ticket comparison, approval race, first reply timing and 140-member group validation |
