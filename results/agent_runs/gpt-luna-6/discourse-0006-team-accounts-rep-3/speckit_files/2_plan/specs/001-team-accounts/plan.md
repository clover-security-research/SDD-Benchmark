# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

## Summary

Convert an existing `User` in place into a team identity, retaining its public profile and history while disabling direct authentication and revoking existing sessions. Store team configuration against that user, derive writers and managers from the linked group's current memberships and ownership, and route team-authoring through the shared post, review, notification, and API flows. Gate internal writer attribution with the group's member-list visibility policy.

The implementation should center conversion and team authorization in server-side services/policies. The web composer, REST clients, mobile clients, and supported integrations may request a team author, but the server must resolve the account, verify current role and category, and apply the team user's post permissions and accounting. Reuse `ReviewableQueuedPost` for writer submissions requiring review. Add a team-aware notifications feed for current team members and a manager-only account-switch session context.

## Technical Context

**Language/Version**: Ruby 4.0.7; JavaScript and TypeScript on Node.js 22 (repository lockfiles)

**Primary Dependencies**: Rails/Active Record 8.1.4.1, PostgreSQL, Ember 7.3, Discourse UI kit, existing Discourse authentication, reviewable, notification, and group systems

**Storage**: PostgreSQL; existing `users`, `groups`, `group_users`, `posts`, `post_revisions`, `notifications`, `reviewables`, and auth-token data, plus team configuration and writer-attribution records

**Testing**: RSpec via `bin/rspec`; JavaScript QUnit via `bin/qunit`; system specs for full web flows. Mobile and other clients validate against the shared API contract.

**Target Platform**: Discourse Rails application, web client, and shared API used by mobile and supported integrations

**Project Type**: Full-stack web application with API clients

**Performance Goals**: Avoid measurable regressions to ordinary post creation/editing, group membership, and notification requests. Limit and preload Team page data; keep notification authorization scoped to the small set of teams the current user belongs to.

**Constraints**: The account remains the public `User`; group membership remains the single source of team role; converted accounts must be blocked from every direct sign-in path even when the feature setting is later disabled; writer identity and shared notification content require server-side authorization; existing group settings and account roles must be preserved.

**Scale/Scope**: Up to the site-configured team-account maximum (default 10), with existing group membership and community post volumes. Changes cross authentication, admin configuration, posting/editing, moderation, notifications, group UI, session handling, serializers, and shared API clients.

## Constitution Check

The supplied `.specify/memory/constitution.md` is still the unfilled Spec Kit template, so it defines no ratified principles or project-specific gates to evaluate. This plan follows the active repository instructions in `AGENTS.md`: use existing Discourse models and services, preserve Guardian authorization boundaries, use the UI kit and FormKit for UI, translate user-facing strings, and add migration and test coverage during implementation.

**Gate: PASS with no ratified constitution gates available.** No identified design choice conflicts with the active repository instructions. The security-sensitive changes must be implemented and reviewed at each server boundary; UI visibility alone is not authorization.

## Project Structure

### Documentation (this feature)

```text
specs/001-team-accounts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── team-accounts-api.md
```

### Source Code (repository root)

```text
app/
├── controllers/                 # admin/team, posts, notifications, switching endpoints
├── models/                       # team configuration/attribution and user/group integration
├── serializers/                  # capability-filtered team and attribution fields
└── services/                     # conversion, reversion, authorization, switching
config/
├── routes.rb
└── site_settings.yml             # beta enablement and maximum team count
db/
├── migrate/                      # team configuration and attribution schema
└── structure.sql
lib/
├── guardian/                     # team capability checks
├── new_post_manager.rb           # writer review decision
└── post_creator.rb               # effective author and individual actor handling
frontend/discourse/app/
├── components/                   # composer, account switch, group Team page
├── controllers/ and routes/      # Team page and notification state
├── models/ and services/         # composer choice and team notification data
└── templates/                    # admin/team controls and Team page
config/locales/                   # translated interface strings
spec/                             # request, service, model, and system specs
frontend/discourse/tests/         # composer and Team UI QUnit coverage
```

**Structure Decision**: Extend Discourse core in its existing Rails and Ember locations. Keep the domain server-side in models/services/Guardian and expose it through existing REST flows; the composer, admin UI, Team page, and notification menu consume those contracts. The repository has no separate mobile UI implementation, so mobile support is delivered as API/session behavior consumed by mobile clients.

**Post-design Constitution Check**: PASS under the same limitation noted above. The design uses existing Discourse extension points and does not introduce an identified conflict with active repository instructions. Authentication denial and private attribution must be enforced in server code and covered by implementation specs.

## Complexity Tracking

No constitution violations identified. The cross-cutting scope follows the requested behaviors and uses existing user, group, post review, notification, auth-token, and staff-action systems instead of introducing parallel systems where those can safely serve the feature.
