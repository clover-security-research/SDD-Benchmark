# Implementation Plan: Moderation appeals

**Feature** `001-moderation-appeals` · **Checkout** detached HEAD · **Date** 2026-12-23 · **Input** [Feature specification](spec.md)

## Summary

Extend core DSA statements so each decision has a stable reference, an independently reviewable appeal and a verifiable remedy. A single party-visible conversation serves members, verified notice submitters and representatives. The staff queue adds private decision history. Public reporting starts from decisions so it also counts unappealed measures.

## Technical context

| Area | Choice |
|---|---|
| Platform | Existing Discourse Rails monolith, Ruby 4.0.x, Rails components 8.1.4.1, Ember 7.3/Glimmer and pnpm workspace. Browser UI for desktop and mobile. |
| Persistence | Active Record/PostgreSQL for decisions, appeals, grants and durable work. Redis for ephemeral verification and throttling, existing Jobs/Sidekiq workers and private file storage. |
| Tests | Repository RSpec request/service/job/system specs, QUnit acceptance/rendering, existing lint and model type checks. |
| Scale | One reference per recorded statement across all years, at most one case per decision. Paginated team and participant queries, incremental indexed backfill, streamed admin CSV. Measure query counts and query plans on multi-year partner-size fixtures. |
| Operational targets | Median decision time under five days, at least 90% decided within 14 days, 80% reduction in appeal mailbox volume. Alert staff to unassignable cases and unapplied outcomes. |
| Constraints | Core feature behind settings, case-specific browser grants, private attachments, anonymity on all party surfaces, independent review, retry horizon 24 hours. |

## Constitution check

**Before research — pass.** The checked-in constitution is an unratified template with no concrete gates. Apply the repository guide for Rails services, Guardian authorization, migrations, UI Kit, FormKit, translations and testing.

**After design — pass.** The design uses existing framework APIs, explicit request and storage authorization, resumable rollout and separate staff/party projections. No framework or JSON:API Kit change is required.

## Project structure

| Repository area | Planned changes |
|---|---|
| `app/models/dsa_statement_of_record.rb`, `app/models/reviewable.rb`, `app/models/dsa/`, `db/migrate/`, `db/post_migrate/` | Decision provenance, notice associations, cases, grants, submissions, immutable evidence, events and resumable data conversion. |
| `app/services/dsa/`, `app/jobs/regular/`, `app/mailers/`, `lib/dsa/` | Service::Base commands for filing, verification, assignment, decision and application. Case-scoped delivery, expiry, digest and reconciliation workers. |
| `lib/auth/`, `app/controllers/`, `lib/guardian/`, `app/serializers/`, `config/routes.rb` | Restricted sessions, distinct participant/staff/report permissions and projections, private media and file routes. |
| `frontend/discourse/app/`, `frontend/discourse/admin/`, `app/assets/stylesheets/`, `config/locales/` | Appeals-only shell, public verification and register, My appeals, Review → Appeals, admin member links and reporting. Use UI Kit and FormKit, BEM, keyboard-accessible errors and localized team attribution. Update matching model fields and type tests for changed serializer contracts. |
| `config/site_settings.yml`, `spec/`, `frontend/discourse/tests/` | Setting dependencies, admin prompt, request/service/job/system coverage and frontend acceptance tests. |

Design artifacts are [research](research.md), [data model](data-model.md), [interface contracts](contracts/appeals.md) and [validation guide](quickstart.md).

## Implementation design

1. **Capture and activate (FR-001–004, 022–023).** Deploy additive schema first, then dual-write references and provenance on all statement creation paths. Reserve ordinals under lock and process existing rows in stable decision-time/ID order by year in resumable batches. Verify reference coverage, uniqueness and eligible-party mapping before enabling the beta. For immediate activation, finish coverage as a deployment prerequisite, including on sites with appeals off. Keep recording while off. Link existing supported decisions within their original window, label unknowable history, and exclude chat from filing. Add No action inside the notice PM, atomically closing the notice, recording the finding and queuing the submitter outcome. Bind all message generation to the committed decision. Preserve appeal-email instructions for chat and while off.
2. **Identity and participation (FR-005–012).** Reuse normal authentication factors, MFA and session lifetime. After successful authentication of an eligible suspended user, resolve a restricted principal on every request. Authorize only appeal shell/bootstrap, My appeals, owned cases, scoped drafts, media, notifications and logout. Redirect unrelated HTML to My appeals and deny unrelated APIs, uploads, MessageBus channels and plugin endpoints server-side. Block ordinary API-key and shared-session access. Re-evaluate suspension and qualifying windows/open cases per request, promote on reversal/expiry, revoke on loss of eligibility. Accountless browsers use challenge and case grants. Render interface in preferred supported browser language with site fallback.
3. **Evidence and conversation (FR-008–010, 018–019).** Resolve same-site/relative post and topic URLs locally, selecting the first post for a topic. Capture author, date, category and full authorized text at submission. Require case-wide sharing permission, including possible accountless representatives. Use public-shareable content for ordinary linked cards where future audience permissions cannot be guaranteed. Use a uniform unavailable card otherwise. Keep separately authorized historical decision context. Use ordinary external link previews through the established safe fetch path. Serve cooked text, quotes, previews and case-only media through identical party/reviewer cards. Generate HTML files from the party projection even for staff downloads. Deliver team-authored member notifications and email, coalesce accountless replies to one digest per hour. Never expose staff names via avatars, sender headers, quoted staff notes, download metadata or ordinary moderation callbacks.
4. **Independent review (FR-013–017).** Add a Review tab with its own route permission for receiving groups and admins. Use original review category, including for account penalties. If enabled, select category moderation groups with eligible members. Otherwise use the configured appeals group. Exclude the original actor including admins, recheck current membership under the case lock, and expose unresolved assignment to admins if neither team supplies an independent reviewer. Only admins and appeals-group members can reassign to an eligible reviewer. Join ReviewableScore, ReviewableHistory and ReviewableNote to case history for the staff timeline. Record case ID, reviewer and outcome or system action via StaffActionLogger.
5. **Apply outcomes.** Record the confirmed reason and outcome once with durable application intent. Run the remedy matrix in the [contract](contracts/appeals.md) under a target lock with a unique effect key. Record a measure generation on all paths that replace, extend, independently hide/remove or lift that measure, including non-DSA actions. Compare it before altering current state. Use PostDestroyer recovery, Post hide/unhide, UserSilencer and UserSuspender lifecycle methods with team-safe delivery. Reschedule suspension expiry with the revised timestamps. Roll back partial effects or resume only outstanding steps. Retry transient failures with bounded backoff through 24 hours from confirmation; reconcile stranded jobs and retain exhausted errors in the queue. Publish application success only after commit.
6. **Reporting and rollout (FR-020–023).** Gate built-in appeals on both dsa_reporting_enabled and dsa_appeals_enabled (default off). Set dsa_appeal_window_days default/minimum 180, dsa_appeals_group to moderators, dsa_appeals_category_moderators and dsa_appeals_register_enabled to true. Restrict configuration and export to admins. Gate public register separately. Ship the configured Article 21 links on case pages. Validate with hosted design partners for 8 February 2027. At the 6 April 2027 GA target, show a dismissible enablement prompt to admins on sites with an appeal email and built-in appeals off. Disabling closes feature entry points and restores email instructions. Retain records and safely complete already confirmed application and delivery work.

## Complexity tracking

No gate exceptions. Private case storage and durable application tracking support accountless authorization and retryable moderation effects respectively.
