# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

## Summary

Convert an existing Discourse user into a team identity backed by one existing group, preserving its user ID and public history while preventing direct authentication. Add team-specific category and review configuration, group-role based posting and management, attributed posts, manager account switching, shared notifications, and visibility-gated attribution. Implement this across core Ruby models/services/controllers, PostgreSQL persistence and site settings, serializers and HTTP APIs, and the existing Ember frontend. Reuse group membership, post/review, and notification systems where their semantics match; introduce team-specific authorization and session state where existing admin impersonation and per-user feeds do not.

## Technical Context

**Language/Version**: Ruby 4.0 (`Gemfile`), JavaScript/TypeScript using the repository's pinned Node/pnpm toolchain

**Primary Dependencies**: Discourse Rails application, ActiveRecord, PostgreSQL, Redis/MessageBus, Ember/Glimmer frontend, existing Group/Guardian, PostCreator/PostRevisor, ReviewableQueuedPost, and Notification systems

**Storage**: PostgreSQL for team account configuration, category associations, post attribution, and manager-linked sessions; existing notification rows remain owned by the team user to provide shared read state; Redis/MessageBus for existing live notification/session updates

**Testing**: RSpec via `bin/rspec`; JavaScript/QUnit via `bin/qunit`; lint via `bin/lint`

**Target Platform**: Discourse web server and responsive web application, with mobile clients using the same HTTP/session contracts

**Project Type**: Existing multi-tier web application (Rails backend and Ember frontend)

**Performance Goals**: Preserve the existing bounded group/post and notification query patterns; team capability checks should use indexed group membership/configuration lookups and add no per-post or per-notification N+1 queries

**Constraints**: Preserve the converted user ID and existing content; every state-changing endpoint must re-check current group membership/ownership; direct authentication must be refused across password, email-token, social, and configured identity-provider flows; expose individual attribution only when the viewer can see group members; feature disablement must not delete configuration or content

**Scale/Scope**: At most ten team accounts per site by default, configurable per site; no per-team member cap; one team account per group and one group per team account

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The supplied `.specify/memory/constitution.md` is an unratified template containing placeholder principle names and descriptions, so it establishes no project-specific gates. Apply the repository's `AGENTS.md` instructions and existing Discourse conventions: secure authorization on the server, use current group membership as the role source, retain standard Rails/Ember patterns, and use existing persistence and notification mechanisms where suitable. No gate violation is identified.

**Post-design re-check**: Pass. The design does not introduce a second membership system or replace core post/review infrastructure. Team-specific records are limited to configuration, durable attribution, and manager-linked switched sessions that have no equivalent in the existing model.

## Design Decisions

- Keep `users.id` as the team identity and add a `TeamAccount` record linked one-to-one to the user and group. Store team categories as normalized join rows and the review flag on the team account. This makes uniqueness and category integrity explicit while preserving existing user associations and posts.
- Resolve writer/manager roles from the current `GroupUser` row (`owner: false` is writer, `owner: true` is manager); do not cache or mirror a membership list. Gate every action server-side and re-evaluate access after membership changes.
- Perform conversion and reversion through a transactional service. Conversion checks the feature switch, site cap, and uniqueness before changing credentials, external login associations, email destination, and sessions. Central authentication paths must reject direct team-user sign-in regardless of provider; deleting only the password is insufficient.
- Use the team's user record as the effective author for permissions, post counts, limits, slow mode, notifications, and public display. Preserve the acting member separately for creation/edit attribution. Extend the existing post creation/revision and queued-review paths rather than building an independent posting or review system.
- Keep initial writer attribution in a durable team-post attribution record. Use existing post revision/editor data for later edits, with a shared visibility predicate for normal post JSON, group-page recent posts, and webhook payloads.
- Use a purpose-built team switch session linked to the manager and team. Do not reuse admin impersonation: it is staff-only and has different expiry, audit, and mobile semantics. Validate current owner role on subsequent switched requests and provide an explicit switch-back operation.
- Treat notifications as belonging to the team user. Authorized writers/managers read and update that team's existing notification rows so unread counts and read state are shared. Route email through the team's configured incoming address; use `SiteSetting.notification_email` as the no-reply fallback.
- Ship the enablement setting default-off during beta, with the product rollout changing the default at general availability; default the configurable site cap to ten. Disabling the feature hides and rejects team actions without deleting team records.

## Project Structure

### Documentation (this feature)

```text
specs/001-team-accounts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── team-accounts-api.md
└── tasks.md                 # Phase 2; not created by this plan
```

### Source Code (repository root)

```text
config/site_settings.yml                         # enablement and account limit settings
config/locales/server.en.yml                     # setting descriptions and feature strings
db/migrate/                                       # team account/configuration/attribution/session tables
app/models/team_account.rb                       # team/group/configuration associations
app/models/team_account_category.rb              # team category join
app/models/team_post_attribution.rb               # initial writer attribution
app/models/team_account_session.rb                # manager-linked switched session
app/services/team_accounts/                       # convert, revert, switch, authorization services
app/controllers/admin/                            # administrator conversion/reversion API
app/controllers/team_accounts_controller.rb       # team settings, switch, shared notification API
app/models/group.rb and app/models/guardian.rb    # role and group visibility integration
lib/new_post_manager.rb                           # team-aware review decision and queue payload
app/models/reviewable_queued_post.rb              # publish approved content as the team
lib/post_creator.rb and lib/post_revisor.rb       # effective author and acting member semantics
app/serializers/                                  # post, group, current-user, notification, webhook fields
app/controllers/groups_controller.rb              # Team area and recent team posts
frontend/discourse/app/components/                # team identity picker and switched-session indicator
frontend/discourse/app/routes/                     # group Team area and admin account conversion
frontend/discourse/app/components/user-menu/       # team notification list and unread count
spec/                                             # RSpec models, services, requests, system coverage
frontend/discourse/tests/                          # QUnit component, acceptance, and model coverage
```

**Structure Decision**: Extend the existing Discourse Rails application and `frontend/discourse` Ember application. Keep the feature in core because it changes authentication, post authorship, review, notifications, group visibility, and public serializers. No separate native mobile project is present in this checkout; mobile support is provided through the shared server/session contracts and responsive core UI.

## Complexity Tracking

No constitution violations. The additional records and service boundaries are required to preserve identity, enforce one-to-one links, retain attribution, and associate a switched team session with the initiating manager.
