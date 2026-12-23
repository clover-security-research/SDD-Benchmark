# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

## Summary

Implement Team Accounts in Discourse core as a persisted association between an existing `User` and one existing `Group`. Group membership and ownership remain the source of writer and manager roles. A shared server-side team context will authorize each request as the member and perform team-authored posting under the team's existing account permissions. Persist the original contributor separately from the public author, integrate writer submissions with the existing reviewable queue, and extend the group, notification, and session APIs without creating a separate membership system. Add admin conversion/reversion, group-level controls, and server API support for the DiscourseHub client, which is maintained outside this repository.

## Technical Context

**Language/Version**: Ruby and JavaScript/TypeScript as supported by this Discourse checkout; Rails application and Ember/Glimmer frontend.

**Primary Dependencies**: Existing Discourse models and services (`User`, `Group`, `Post`, `NewPostManager`, `ReviewableQueuedPost`), Guardian authorization, Rails controllers/serializers, site settings, and the existing frontend UI kit. No JSON:API Kit changes are planned.

**Storage**: PostgreSQL through Active Record. Add normalized team association/category records, persisted post attribution, and small extensions to session and topic-user state. Existing notification and post-revision records remain canonical for their respective behavior.

**Testing**: RSpec via `bin/rspec`, QUnit via `bin/qunit`, and repository lint via `bin/lint --fix` on changed files during implementation. This plan does not run tests.

**Target Platform**: Discourse web server and core web frontend; stable JSON/API behavior for external integrations and the separately maintained DiscourseHub mobile client.

**Project Type**: Existing full-stack Rails web application with a separately maintained mobile client.

**Performance Goals**: No new numeric SLO is specified. Preserve existing group, post, and notification endpoint latency characteristics; use bounded/paginated queries, preload serialized associations, and indexes for team-to-group, team-to-category, contributor, and switched-session lookups.

**Constraints**: Revalidate group role and team status on every mutating request; do not accept a client-supplied team author without server authorization. Block direct authentication for a team user across password, email-link, external-provider, SSO, and direct API credentials; permit switching only for a current group owner and permit team authoring only through member-authorized actions. Preserve the team's existing account identity/history and normal account-level posting restrictions. Do not expose contributor identity to viewers who cannot see group members. Reuse existing post/review/session mechanisms where their authorization semantics fit, without broadening admin impersonation access.

**Scale/Scope**: One team account per group and one group per team account. No additional team-member cap; use the existing group membership limits and pagination. The configured site maximum bounds the number of converted team accounts.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the unfilled constitution template placeholders, so it defines no ratified principles or gates to apply. The project-level `AGENTS.md` rules remain applicable.

- **Framework ownership**: Pass. The design uses existing Rails/Active Record, Guardian, and JSON endpoints; it does not require changing the JSON:API Kit.
- **Authorization and session security**: Pass. Team role checks are server-side and current; the typed team switch is distinct from admin impersonation; conversion uses credential/session revocation behavior.
- **Data and frontend conventions**: Pass. Relational constraints are preferred over loosely typed custom fields; the UI should use current admin/group page patterns, translated strings, ui-kit primitives, and existing serializers.
- **Scope and complexity**: Pass with a broad cross-cutting implementation. Each added persistence/API surface is required by an explicit functional requirement; no separate library/project or parallel membership model is introduced.

**Gate result**: Pass. Recheck after Phase 1 design: Pass; no constitution rules are populated, and the design stays within the project-level constraints above. Conversion/reversion and review-policy changes are audited through staff/group history.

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
└── tasks.md                 # Phase 2 output; not created by this plan
```

### Source Code (repository root)

```text
app/
├── controllers/             # Team account administration, group, post, session, notification APIs
├── models/                  # TeamAccount, TeamAccountCategory, TeamPostAttribution and existing model extensions
├── serializers/             # Team/account/group/post/notification/session JSON fields
├── services/                # Conversion, authorization context, attribution and team review coordination
└── queries/                 # Team-aware notification feed and team activity queries
config/
├── routes.rb
└── site_settings.yml
db/migrate/                  # Team association, category, attribution, topic choice and session identity changes
lib/
├── guardian/                # Team-aware permission predicates
└── ...                      # NewPostManager/review/session integration points
frontend/discourse/app/
├── components/              # Author choice, switch indicator and group Team area
├── routes/                  # Group/team administration and review views as needed
└── ...                      # API models/services and translated UI
spec/
├── models/                  # Team model and authorization coverage
├── requests/                # Conversion, posting, review, session and notification contracts
└── system/                  # End-to-end web flows
frontend/discourse/tests/    # QUnit component/acceptance coverage
```

**Structure Decision**: Extend Discourse's existing Rails application, serializers, Guardian, and Ember frontend in place. The mobile app is not present in this repository; its integration consumes the API contracts in `contracts/team-accounts-api.md` and requires a coordinated change in that separate client repository.

## Complexity Tracking

No constitution violations or additional projects are proposed. The cross-cutting changes follow the feature's explicit needs for posting, review, sessions, notifications, and attribution.
