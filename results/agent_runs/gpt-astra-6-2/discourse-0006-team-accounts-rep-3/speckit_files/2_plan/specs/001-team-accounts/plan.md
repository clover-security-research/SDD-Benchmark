# Implementation Plan: Team Accounts

**Branch** `001-team-accounts` (Spec Kit identifier, detached checkout) · **Date** 2026-12-23 · **Input** [Feature specification](spec.md)

## Summary

Keep the official account as the author and authenticate each contributor personally. A conversion record connects the existing user to one staffing group. A request may act as the team only after the server resolves the individual, the current conversion and the group role. Posting delegates a single operation. Switching delegates the effective identity for a manager’s browser session or Hub device.

## Technical Context

| Area | Implementation context |
| --- | --- |
| Runtime | Ruby 4.0.x, Rails components 8.1.4.1, PostgreSQL, existing Redis/MessageBus and background jobs. Ember 7.3, Glimmer, FormKit and UI kit, pnpm from the root manifest. |
| Platforms | Discourse core, responsive web, scoped API clients and DiscourseHub. Native-device acceptance is a release dependency. |
| Scale and performance | Default cap ten active teams per site. Use indexed group joins and batch preloads for posts, revision attribution, menu counts and Team tab results. Paginate recent posts and notifications. Check query counts as the roster grows to 140 people. |
| Validation | Rails service, request, job, serializer and report RSpec coverage, QUnit acceptance and rendering coverage, system specs and paired Hub smoke tests. |

## Constitution Check

Before research, inspection of `.specify/memory/constitution.md` found an unratified template with no enforceable principles. The design follows the repository’s AGENTS.md rules for services, Guardian, migrations, tests, frontend primitives and translated strings.

After design, the API uses Rails controllers and existing posting/review services, with no JSON:API Kit changes. Additive tables, scoped reads, model field/type-test updates for changed JSON, and contract tests fit the existing project. Both gates pass with no exceptions.

## Project Structure

| Location | Planned responsibility |
| --- | --- |
| `db/migrate/`, `app/models/` | Conversion history, attribution, delegated credential state, constraints and reports |
| `app/services/`, `lib/guardian/`, `lib/auth/` | Transactional lifecycle, role checks, direct sign-in exclusion and effective identity |
| `lib/new_post_manager.rb`, `lib/post_creator.rb`, `lib/post_revisor.rb` | Publish, queue or revise with team permissions and preserved actor |
| `app/controllers/`, `app/serializers/`, `app/jobs/`, `config/routes.rb` | Admin/group APIs, review actions, source reads, shared notifications and recipient-specific events |
| `frontend/discourse/admin/`, `frontend/discourse/app/` | Admin conversion/reversion, group Team tab, composer identity, menu, switch banner and session labels |
| `config/site_settings.yml`, `config/locales/` | Enable switch, cap, translated settings and UI copy |
| `spec/`, `frontend/discourse/tests/` | Request, concurrency, visibility, UI and performance regression coverage |

Feature documents are [research.md](research.md), [data-model.md](data-model.md), [contracts/interfaces.md](contracts/interfaces.md) and [quickstart.md](quickstart.md).

## Implementation sequence

1. **Lifecycle and staffing (FR-01–05, FR-15).** Introduce the additive schema and authentication guards before permitting conversion. Use Service::Base with admin Guardian checks. Serialize conversions against a site-local database lock, lock the user and group, recheck cap and uniqueness, and create any requested manual group within the transaction. Exclude system, staged, anonymous and already-converted users, automatic groups and operations that would leave the site without a directly accessible admin. Preserve existing User and GroupUser rows. Reversion retires the conversion, cancels pending reviews, invalidates delegated credentials and queues a reset only after commit. Prevent deletion of a backing group while active. Feature-off suppresses delegation on every path, including active devices, queued approvals and mail, while direct sign-in guards continue to run.
2. **Composition and maintenance (FR-05–08, FR-10, FR-13–14).** Intersect personal membership with picker category configuration and team create/reply eligibility. Persist the last selection per person and topic locally. Recompute on category, topic and role changes. Set the chosen avatar accessibly. Direct requests use current membership and the team's content permissions. Resolve identity before parameter filtering and duplicate detection. Use team identity for rate limits, slow mode, grace period and post ownership. Evaluate narrow source retrieval and edits against that team-authored post. Preload attribution and apply viewer checks on every representation, including revision diffs, event payloads and caches.
3. **Publication review (FR-09–10).** Add a Reviewable subtype with manager-specific queue scope, counts and actions. Limit staff review using ordinary staff content visibility. Lock the pending row and conversion, verify the submitting writer remains eligible and run the normal posting pipeline under the team with only this team review satisfied. Preserve ordinary moderation rules and avoid a second team queue entry. Use the original actor, submission and decision timestamps for attribution and reporting. Emit ordinary creation effects only on publication.
4. **Shifts and notifications (FR-11–12).** Implement credential-bound switching through Auth::DefaultCurrentUserProvider and UserApiKey resolution. Recheck enabled state, active conversion, live manager ownership and individual account eligibility on each request and asynchronous delivery. Clear invalid switches and fail stale mutations before executing them. Expose the working identity globally, including inbox, preferences and Sessions. Apply team settings to authorized switched actions while retaining credential-retirement safeguards. Implement the personal Team notification tab over existing team-owned rows, including PM excerpts. Publish content-free invalidations after commit and refetch counts with current membership. Resolve the group's current incoming address for team email and suppress fallback mail.
5. **Governance and release (FR-13–16).** Add a visible-to-members-list group Team tab with roster, roles, settings and recent viewer-visible posts. Enforce manager/staff settings authorization independently. Log conversion, reversion and review changes via StaffActionLogger and reuse GroupHistory for staffing changes. Add report concerns for the four measures in the data model. Beta default off for February 22 partners, plan the April 5 Discourse 2027.4 default flip while preserving explicit site choices. Validate the July outcomes as described in the quickstart.

## Complexity Tracking

No constitutional exception is required.
