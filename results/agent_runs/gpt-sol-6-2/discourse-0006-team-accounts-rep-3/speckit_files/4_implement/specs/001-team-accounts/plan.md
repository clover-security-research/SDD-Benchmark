# Implementation Plan for Team Accounts

**Feature identifier**: `001-team-accounts` | **Checkout**: detached at `b69b9c02e63` | **Date**: 2026-12-09 | **Spec**: [Team Accounts](spec.md)

## Summary

Convert an existing Discourse user into a shared public identity backed by an existing group. Preserve public identity and history, cut off direct credentials, and authorize delegation through live membership. Reuse normal publishing, moderation, notification and session flows with separate acting-person and effective-team context. Roll out behind a site-wide switch.

## Technical Context

- **Languages and runtime** — Ruby 4.0 per Gemfile, Rails and JavaScript/Ember with Glimmer templates, using the repository Node and pnpm versions.
- **Storage and jobs** — Tenant-local PostgreSQL via Active Record, existing Redis-backed infrastructure and Sidekiq jobs.
- **Testing** — RSpec request/service/model and system specs, QUnit acceptance coverage, and DiscourseHub partner-client validation.
- **Platform** — Core Discourse server and responsive web client, with scoped DiscourseHub device integration. Native client changes depend on partner release coordination.
- **Performance** — Bound team menus by active team count, paginate roster/review/activity feeds, preload permissions and attribution, and avoid work proportional to member count for each shared notification update. Verify a 140-member group and the default cap of 10. The spec supplies no latency budget.
- **Scope** — Admin user page, group Team tab, composer, post and revision details, review queue, identity header, user menu, integrations, and staff reporting.

## Constitution Check

**Before research** — The constitution is an unratified placeholder with no operative principles. Apply the checkout's AGENTS.md requirements, including core architecture, Guardian authorization, migration and test conventions, UI Kit, FormKit, and translatable strings.

**After design** — Pass. The design uses existing frameworks, preserves JSON:API Kit ownership boundaries, and places authorization in shared server policies with constrained serialization. Transactional lifecycle updates, tenant scoping, and regression coverage address data integrity. Hub validation remains a delivery dependency.

## Project Structure

- `specs/001-team-accounts/` — [Research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md), and [quickstart](quickstart.md).
- `app/models/`, `app/services/`, `db/migrate/` — conversion, attribution, grants and review state; Service::Base for transactional operations.
- `app/controllers/`, `app/serializers/`, `lib/guardian/`, `config/routes.rb` — existing Discourse request, policy and response conventions.
- `lib/new_post_manager.rb`, `lib/post_creator.rb`, `lib/topic_creator.rb`, `lib/post_revisor.rb`, `app/models/reviewable_queued_post.rb` — shared publishing, editing and moderation seams.
- `lib/auth/`, `app/services/user_api_key/`, `app/controllers/notifications_controller.rb`, `app/services/staff_action_logger.rb`, `app/models/report.rb` — credential lifecycle, device binding, notifications and operations.
- `frontend/discourse/app/`, `frontend/discourse/admin/`, `app/assets/stylesheets/`, `config/locales/` — user/admin surfaces, corresponding model field types, UI Kit controls and localized copy.
- `spec/`, `frontend/discourse/tests/` — backend and web verification.

## Implementation Sequence

1. **Lifecycle and policy (FR-001–005, FR-016)**. Add records, site settings, conversion and reversion services, admin forms and common Guardian checks. Validate capacity, role and email changes before mutation. Reuse the user credential lock while clearing passwords, second factors and security keys, invalidating tokens and connected apps, and updating email. Cover direct credential issuance and request resolution, SSO and social callbacks before account mutation, and API username mapping. Prevent elevation to site administrator during conversion. Reversion closes pending review and restores password-reset eligibility with the new email.
2. **Publishing, editing and review (FR-006–010, FR-014)**. Authorize before idempotency/cache lookups and distinguish team and actor in submission signatures. Require trusted delegation context at shared write boundaries across web, API and alternate submission channels. Preserve creator side effects and actor-owned composer drafts. Use the team Guardian for editability, slow mode and existing grace semantics while recording actual editors with persisted revisions. Scope manager queue list, count and actions to their own eligible items. Revalidate publication and resolve pending state under lock, with effects after commit. Add roster-gated byline/revision attribution and paginated Team activity.
3. **Switching and notifications (FR-011–013)**. Add a switch context preserving remember-me and personal identity, an allowlist for switched capabilities, and a persistent switch-back affordance. Bind Hub grants and push dispatch to the underlying manager and conversion. Enforce live role and destination permissions before reads, writes and delivery. Use the same filtered eligibility for notification rows, counts and shared read updates. Preserve personal notification state.
4. **Integrations and operations (FR-015–017)**. Provide scoped APIs and optional attribution events with per-subscriber checks. Keep actor context out of unrestricted event arguments, ordinary schemas and caches. Record conversion, reversion and review changes in staff history. Reuse group history for staffing and expose reports using existing report permissions. Advance rollout defaults with the beta/GA schedule after Hub validation.

## Complexity Tracking

No gate exceptions.
