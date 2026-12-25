# Implementation Plan: Team Accounts

**Branch** `001-team-accounts` (Spec Kit identifier, detached checkout at b69b9c02e63) · **Date** 2026-12-23 · [Specification](spec.md)

## Summary

Keep the existing account as the public author. Authenticate each person separately and derive their current authority from one linked group. Carry both identities through posting, review, device access and private attribution. Restrict the effective identity change to the requested operation unless a manager explicitly switches devices into team mode.

## Technical Context

| Area | Decision |
|---|---|
| Language and frameworks | Ruby 4.0, Rails 8.1, Active Record, Ember 7.3, JavaScript/Glimmer, TypeScript model interfaces, SCSS. Node 22.22+ within the supported 22 line and pnpm 12.11.2. |
| Dependencies | Guardian, Service::Base, GroupUser, Reviewable, MessageBus, Sidekiq, existing session and Hub authorization providers |
| Storage | PostgreSQL per site, existing Redis infrastructure for transient state and delivery |
| Target and scope | Core Discourse web application, responsive UI, scoped HTTP integrations, webhooks and Hub compatibility. Native Hub releases are external. |
| Performance | Default 10 teams per site, 140-member acceptance group, no writer cap. Bound queries by page, batch authorization and avoid copying alerts. Measure query counts with one and many authors. |
| Testing | RSpec model, service, request, job and system coverage, QUnit rendering and acceptance, real-device Hub trials |
| Constraints | Immediate authorization changes, ordinary personal behavior unchanged, no new authentication mechanism, no JSON:API Kit changes |

## Constitution Check

**Before research — pass.** The constitution in .specify/memory/constitution.md contains only unratified placeholders. It imposes no additional gates. Apply AGENTS.md and the specification. Core integration is necessary because direct authentication and post delivery must be guarded across entry points.

**After design — pass.** The design uses Guardian policies, transactional services, additive schema changes, translated UI and scoped contracts. It preserves existing group controls and uses the repository test runners. No framework modifications or constitution exceptions are required.

## Project Structure

### Documentation

- [Research and decisions](research.md)
- [Data model and transitions](data-model.md)
- [HTTP, UI and delivery contracts](contracts/interfaces.md)
- [Validation guide](quickstart.md)

### Source code at repository root

| Location | Responsibility |
|---|---|
| config/site_settings.yml, config/routes.rb, config/locales/ | Release defaults, maximum, routes, translated labels and errors |
| db/migrate/, app/models/, app/services/team_accounts/ | Links, private credits, access bindings, lifecycle and review transactions |
| lib/guardian/, lib/auth/, app/controllers/, app/serializers/ | Principal resolution, action policies, scoped API and response filtering |
| lib/new_post_manager.rb, lib/post_creator.rb, lib/post_revisor.rb | Team validation, publication and editing |
| app/jobs/, app/models/concerns/reports/ | Delivery checks and staff reports |
| frontend/discourse/admin/, frontend/discourse/app/, app/assets/stylesheets/ | Admin user page, group tab, composer, history, review, sessions, menus and responsive styles |
| spec/, frontend/discourse/tests/ | Backend, system and frontend regression coverage |

## Implementation sequence

### 1. Conversion and authority (US1, FR-01–06, FR-18)

Introduce automatic release defaults and a nonnegative cap. Deploy additive tables and authentication guards across all nodes before allowing conversions. Put confirmation and validation in Service::Base contracts and admin authority in Guardian. Reuse group creation and existing group history for manual and automatic changes. Log conversion, reversion and review changes through StaffActionLogger with the originating actor, team and timestamp.

Centralize direct-login denial at credential issuance and current-user resolution. Cover passwords, reset and email tokens, social associations, DiscourseConnect, passkeys, second factors, shared sessions, API keys and pending device authorizations. Remove old secrets and associations, invalidate issued tokens and prevent provider relinking during conversion. Keep denial active while paused. On reversion require an admin-supplied fresh address and reset before allowing fresh authentication or linking. Block credential creation for team identities even when switched. Roll back releases by pausing delegation while retaining these guards.

### 2. Publishing and review (US2–3, FR-07–12, FR-16–17)

Use personal Guardian for target visibility and team Guardian for posting, slow mode, rate limits and edits. Resolve actual topic category server-side. Allow eligible replies despite personal reply restrictions. Restrict delegated source and edit to visible team posts, including legacy and moved content, without expanding PM access. Use PostRevisor's normal time, lock, conflict and grace behavior. A folded edit creates no extra revision.

Branch in NewPostManager before public writes. Filter Reviewable.viewable_by and perform actions independently. Revalidate category, topic and team rules at approval through normal validated creation, bypassing only repeat team review. Do not use the stock queued approval validation bypass. Persist attribution before after-commit events. Use the same publication path for direct, approved and switched posts. Keep editor attribution separate. Filter WebHook.generate_payload output per recipient as specified in the contract.

### 3. Manager sessions (US4, FR-06, FR-13–14)

Resolve device bindings after ordinary principal authentication. Recheck active link, owner flag and individual account state on every request and push. Preserve browser expiry, rotation and remember-me. Expose manager identity in UserAuthToken.for_device_list and end bindings on revoke_device!. Cover both Hub grant paths in research, including pending approvals and undo_revoke. On lost authority reject in-flight team writes and restore personal navigation. Prevent nested switches. Apply normal team permissions to messages, preferences, avatar and alerts. Keep public composer category rules while allowing ordinary switched PM work. Leave anonymous mode and impersonation unchanged.

### 4. Coordination and reporting (US5, FR-07, FR-15–19)

Use a member-scoped notification query and conditional read update. Sum personal and team unread counts once per account. Broadcast count invalidations without private data and refetch with live permissions. Keep previews available to writers while enforcing ordinary target access on open. Resolve incoming mail at delivery time and suppress team email when missing. Never send to a placeholder or personal delegate address.

For each UTC week count new public team topics and replies by team, excluding PMs and revisions. Bucket team-weeks by distinct original writers and divide each bucket's post count by all team publications that week. Report current review-enabled share over unreverted links and median elapsed submission-to-approval time for approvals that week. Show no data for empty denominators or samples. Keep aggregate reports staff-only.

Use UI-kit, FormKit, sentence-case translations and BEM throughout. Update affected model Fields and type tests with serializer changes. Validate each increment against the [quickstart](quickstart.md) before enabling partner access.

## Complexity Tracking

No gate violations. Separate conversion periods and device bindings preserve historical privacy and independent revocation.
