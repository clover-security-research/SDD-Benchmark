# Implementation Plan: Moderation appeals

**Feature** `001-moderation-appeals` · **Checkout** detached HEAD · **Date** 2026-12-23 · [Specification](spec.md)

## Summary

Use the existing DSA statement as the unit of appeal. Give every statement a reference at recording time, bind parties and evidence to that decision, and create the appeal only when a party files. Implement the complaint process in Discourse core with separate private party, staff review and public reporting views.

## Technical context

| Area | Design |
|---|---|
| Language and dependencies | Ruby 4.0, Rails 8.1 components, Active Record, Ember 7.3/Glimmer, JavaScript, SCSS and pnpm. Use existing dependencies. |
| Storage and execution | Site-local PostgreSQL for durable case data, Redis for verification/rate limits, Sidekiq for application and deliveries, local or object storage for private attachments. |
| Target and scale | Existing Discourse web deployment, including multisite, desktop/mobile and accountless browsers. One reference per statement, one appeal at most, up to ten evidence items per filing. |
| Performance | Bound queue/register pagination and backfill batches, preload case associations, stream or background large exports. Index case and worker lookups. Measure queue age against median under five days and 90% decided by day 14. |
| Verification | RSpec service/request/job/mailer and system specs plus QUnit for route, form and state behavior. Trial and reporting checks in [quickstart](quickstart.md). |
| Constraints | Private case files and evidence, independent review, inclusive original deadline, 30-day case grants and at most 24 hours of automatic application retries. Existing email fallback and historical classification must keep working. |

## Constitution check

Before research, `.specify/memory/constitution.md` contained an unratified template with no project-specific gates. Repository instructions and the feature specification govern the design. After Phase 1, the proposed routes use Guardian authorization, controllers delegate writes to services, and migrations are additive and batched. Frontend work uses FormKit, UI kit, BEM and translated sentence-case strings. The design requires no JSON:API Kit framework changes. No gate exceptions or unresolved choices.

## Project structure

The planning documents in `specs/001-moderation-appeals/` are this plan, [research](research.md), [data model](data-model.md), [HTTP and presentation contract](contracts/http.md) and [validation guide](quickstart.md).

| Source location | Planned responsibilities |
|---|---|
| `app/models/`, `app/services/dsa/`, `lib/dsa/`, `db/migrate/`, `db/post_migrate/` | Statement capture, participant roles, case transitions, annual allocation, data backfill and moderation integration. |
| `config/routes.rb`, `app/controllers/`, `lib/guardian/`, `lib/auth/`, `app/serializers/` | Principal resolution, restricted sessions, server access checks, distinct audience projections and file download. |
| `app/mailers/`, `app/jobs/regular/`, `app/models/concerns/reports/` | Case notifications, retry workers, digest delivery, report query and CSV. |
| `frontend/discourse/app/`, `frontend/discourse/admin/`, `app/assets/stylesheets/` | Appeals entry, suspended layout, restricted composer, Review → Appeals, register and admin settings/report/user links. Register routes in `routes/app-route-map.js`. Keep frontend model fields/type tests aligned with serializers. |
| `config/site_settings.yml`, `config/locales/`, `spec/`, `frontend/discourse/tests/` | Admin configuration, validation, translations, mail copy and regression coverage. |

## Integration sequence

1. **Record decisions and notify (FR-001–004).** Add compatible nullable fields/tables, then deploy atomic dual writes through the review action transaction. Snapshot before destructive actions and finalize after success. Thread the statement ID into deferred system message/email rendering, including original suspension and silence notices. Give the notice PM an authorized No action control and explicitly link notices that led to each reviewed decision. Attach reference, deadline and direct action to eligible notices across all senders; use existing configured email text for disabled appeals and chat. Backfill in batches with row locks and unique constraints, recover provenance from unambiguous review history, preserve missing content as unavailable and never infer missing decisions. Where original actor is unknown, admit timely filing but hold independent assignment pending reconciliation. Compare statement and reference counts before enabling entry points.
2. **Admit parties and capture evidence (FR-005–010).** Use the scoped access contract for case entry, private drafts, uploads, notifications and sign-out. Resolve same-site and relative topic/post URLs with Discourse routing, take the first post for topic links and verify each source/embedded item against the shareable audience. Persist the full safe snapshot before acknowledging the submission. Strip restricted embeds, links and metadata from unavailable cards, including in cooked markup, quotes, thumbnails and previews. Use normal Onebox handling for external links. Keep per-case state out of ordinary composer, search and notification feeds.
3. **Review and apply (FR-011–015).** Use originating review category even for account actions. Select category moderating groups when routing is enabled and eligible colleagues exist, otherwise the configured group. Evaluate permissions at read and mutation time. Present immutable reviewer history with stable source IDs to avoid duplicate timeline items. Record confirmation before applying the decision-specific remedy. Use Post#unhide!, PostDestroyer#recover, post hiding, UserSilencer.unsilence and UserSuspender.unsuspend behind the target-generation check. Recover-and-hide atomically. For shorter penalties update end and reschedule expiry against the new timestamps. For deletion create one registration invitation; for No action create or reopen one review item linked to the appeal. See the [application lifecycle](data-model.md).
4. **Deliver and report (FR-016–019).** Persist notification intent after durable events via a transactional outbox. Send member case notifications or email to every accountless participant for outcomes, including reason and team attribution. Coalesce accountless reply emails per recipient and case to at most hourly. Use the same party projection for the file, shared chronology and notifications. Use one reporting query for public register, CSV and dashboard; keep staff action log identities on the staff surface.
5. **Configure and roll out (FR-020–021).** Admin-only settings: dsa_appeals_enabled defaults false and requires dsa_reporting_enabled; dsa_appeals_group defaults to moderators; dsa_appeals_category_moderators defaults true; dsa_appeal_window_days defaults to 180, minimum 180; dsa_appeals_register_enabled defaults true, effective publicly only with both parent flags. Enforce dependencies on server reads and settings updates. Add admin-maintained Article 21 links. Disabling register leaves admin reporting available. Target opt-in hosted partners on 8 February 2027 and reporting-enabled sites on 6 April 2027; at GA show a localized admin notice on sites with dsa_moderation_appeal_email configured suggesting the built-in option. Keep enablement explicit. Before launch capture equal-period baseline mailbox counts; partners compare the first full period against baseline (target 80% reduction). Track median elapsed filing-to-decision and fraction decided within 14 days on mature filing cohorts, counting overdue open cases as misses.
