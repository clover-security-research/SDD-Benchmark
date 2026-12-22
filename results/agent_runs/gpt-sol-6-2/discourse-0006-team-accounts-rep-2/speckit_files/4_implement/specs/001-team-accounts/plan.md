# Implementation Plan — Team Accounts

**Spec Kit feature** — `001-team-accounts`  
**Checkout** — Detached HEAD at `b69b9c02e63`  
**Date** — 2026-12-09  
**Specification** — [spec.md](spec.md)

## Summary

Convert an existing User to a team account while retaining its public identity. Use GroupUser membership and ownership for delegation. Integrate team posting, review, account switching, notifications and restricted attribution into existing core Discourse paths.

## Technical Context

**Language and dependencies** — Ruby 4.0 and Rails from Gemfile, PostgreSQL and Redis, Ember 7.3 with Glimmer, JavaScript and TypeScript, Node as declared in package.json, and pnpm 12.11.2.

**Storage** — Site-local PostgreSQL for lifecycle, review and attribution records. Reuse existing session, group, content and notification storage and Redis-backed infrastructure.

**Testing and platform** — Rails request, model, service and system specs, Ember QUnit and browser testing, and a DiscourseHub device smoke test. Use repository bin wrappers.

**Performance and scale** — Support 10 teams per site by default and rosters of at least 140 members without a feature writer cap. Batch membership and attribution lookup, reuse scoped notification queries, paginate feeds and cap recent activity at 20 accessible posts. Queue delivery work and avoid member fanout on posting requests.

## Constitution Check

The constitution is an unfilled template. The pre-research gate applied the concrete repository rules in AGENTS.md. The post-design check passes the same gates.

- Core services and Guardian policies own state changes and authorization. Existing Rails JSON and Ember entry points carry the interface. JSON:API Kit framework changes are outside the design.
- Use production-safe migrations and add server indexes and transactional locks for uniqueness, cap and approval. Reuse existing bulk and preloading patterns.
- Use UI kit, FormKit, sentence case translations and existing group workflows. Update server-backed frontend Fields and type tests when payloads change.
- Follow the applicable migration, service, settings, admin UI, frontend and test skills during implementation. Run targeted validation and the repository lint wrapper before implementation handoff.

## Project Structure

| Area | Repository paths |
|---|---|
| Account, roster, lifecycle and review | `app/models/`, `app/services/`, `app/controllers/admin/users_controller.rb`, `app/controllers/groups_controller.rb`, `db/migrate/` |
| Authentication and policies | `lib/auth/default_current_user_provider.rb`, `lib/guardian/`, `app/controllers/user_api_keys_controller.rb` |
| Posting and revision | `app/controllers/posts_controller.rb`, `lib/new_post_manager.rb`, `lib/post_creator.rb`, `lib/post_revisor.rb`, `app/serializers/` |
| Notifications and delivery | `app/controllers/notifications_controller.rb`, `app/queries/notification/`, `app/jobs/`, `config/initializers/012-web_hook_events.rb` |
| Configuration, audit and reporting | `config/site_settings.yml`, `config/locales/`, `app/services/staff_action_logger.rb`, `app/models/concerns/reports/` |
| UI | `frontend/discourse/admin/`, `frontend/discourse/app/`, `app/assets/stylesheets/` |
| Verification | `spec/`, `frontend/discourse/tests/`, `frontend/discourse/type-tests/` |

## Implementation sequencing

1. Establish lifecycle settings, migration, Guardian policy, conversion and reversion. Block team direct auth before enabling conversion and cover credential races and the global cap. Add admin actions, audit events and the group Team tab configuration and roster.
2. Route posting and editing through actor-aware services and existing publishing pipelines. Validate explicit team selection before cached or idempotent response handling and include effective identity in the request signature. Use normal team edit rules with actor visibility for moved posts. Gate title, category and staff operations separately. Add composer identity selection and secure attribution, including editing text, revision serialization and webhook policy.
3. Add team-scoped review and approval. Check authorization for lists, counts, claims, item details, actions and live updates. Serialize decisions and publish side effects after commit. Revalidate destination and team access on approval, independently of the original writer's current roster membership. Turning review off preserves pending items.
4. Add browser and mobile switch contexts, identity and session UI, and personal-authority staff routing. Add shared Team notifications, per-viewer badge counts and read updates. Recheck role, lifecycle, content and address when delayed email and push run.
5. Add reporting and release validation. Count weekly attributed publications by site-local publication week, bucket teams by distinct known writers in that week, include active zero-writer teams, measure review-enabled share over active teams and median elapsed submission-to-approval among approved submissions in the reporting window. Keep the beta survey, support ticket comparison and first-attempt usability measures in partner validation. Enable at beta sites explicitly and coordinate the matching app release before general availability.

## Design artifacts

- [Research decisions](research.md)
- [Data model](data-model.md)
- [Interface contracts](contracts/interfaces.md)
- [Quickstart validation](quickstart.md)
