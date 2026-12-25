# Research: Moderation Appeals

**Feature**: `001-moderation-appeals` | **Date**: 2026-12-23 | **Plan**: [plan.md](./plan.md)

No reviewer was available, so every choice below was made by the planner. Each one states
the decision, why, and what was rejected. Items marked **OPEN RISK** need a product or legal
answer before the affected stories ship; the plan proceeds on the stated assumption.

## Existing code this design builds on

| Area | Where | What it gives us |
|---|---|---|
| Statement of reasons | `app/models/dsa_statement_of_record.rb`, `db/migrate/20261009113440_*`, `20261013062937_*` | UUID-keyed statement with a jsonb `payload`, `pending`/`ready` status, `classify!`, `record!` |
| Statement creation | `app/models/reviewable.rb` (`perform`, ~L478–500), `reviewable_flagged_post.rb` (`dsa_statement_attributes`, ~L454), `reviewable_user.rb` (~L273), `reviewable_queued_post.rb` (~L279) | Every reviewer action that restricts content or accounts already records a statement inside the same transaction |
| Notice intake | `app/controllers/dsa_notices_controller.rb`, `app/services/dsa/{request_notice_verification,verify_notice_email,submit_notice}.rb`, `app/models/dsa/notice.rb` (`dsa_notices`, unique `post_id`) | Notices are stored as a PM to `dsa_notice_group`, with a 6-digit email code flow |
| Verification store | `app/models/dsa/notice_verification.rb` (Redis, 30-minute TTL, 5 attempts per token), `lib/dsa/notice_rate_limiter.rb` (IP 5/h, email 3/day, global 100/h) | The code flow FR-009 must reuse |
| Outcome messages | `lib/reviewable_moderation_actions.rb`, `lib/dsa/appeal_instructions.rb`, `app/services/user_suspender.rb` (~L85) | Where the appeal email line is injected today; FR-003 replaces it |
| Suspensions | `app/services/user_suspender.rb` (`suspend`, `expire`, `unsuspend`), `app/jobs/regular/user_suspension_expired.rb` | Expiry jobs are keyed on the original `suspended_at`/`suspended_till`, so a Modify must reschedule |
| Silences | `app/services/user_silencer.rb` (`silence`, `unsilence`) | Used for silence Overturn and Modify |
| Post hide/recover | `app/models/post.rb` (`unhide!` ~L796, `recover!` ~L318), `lib/post_destroyer.rb` | Outcome application for posts |
| Review queue | `app/controllers/reviewables_controller.rb` (`index`), `app/models/reviewable.rb` (`perform`, optimistic `version`, `claimed_by`, `reviewable_by_group_id`, `reviewable_notes`, `reviewable_histories`), `frontend/discourse/app/templates/review.gjs`, `frontend/discourse/app/components/reviewable/` | Queue, assignment, notes, history, action dispatch, per-type UI |
| Staff log | `app/services/staff_action_logger.rb` (`log_custom`), `app/models/user_history.rb` | Custom types for FR-042 without a schema change |
| Login refusal | `app/controllers/session_controller.rb` (`login_error_check` ~L943, `failed_to_login` ~L1551), `lib/current_user.rb` (~L88) | Where the suspended error is produced; appeal mode changes this path |
| Admin notices | `app/models/admin_notice.rb` | Mechanism for the FR-045 notice |
| Frontend notice form | `frontend/discourse/app/components/dsa-notice-form.gjs`, `dsa-moderation*.gjs`, `modal/dsa-moderation-action.gjs`, `routes/report-illegal-content.js` | Existing DSA UI patterns to follow |
| Groups | `app/models/group.rb` (`moderators: 2`) | Default for `dsa_appeals_group` |

## R1. Case model: a dedicated case row, surfaced through a Reviewable subclass

**Decision.** Add a `dsa_appeals` table (one row per statement, the "case"). Holds the reference,
window, status, outcome, and the snapshot of the decision. The review-queue item is a
`ReviewableDsaAppeal` subclass whose `target` is that `DsaAppeal` row (bigint primary key, so it
fits the polymorphic `target_id`). The Reviewable is created on first filing, not at decision time.

**Rationale.** The review queue already gives us claiming (`claimed_by`), assignment, notes,
history, filters, optimistic `version` checks (two reviewers deciding at once, FR-035 / edge case),
and the action dispatch (`perform_<action>`, `validate_action!`). Reusing them is cheaper and more
consistent than building a second queue. Keeping the case in its own table keeps the party-facing
data (thread, evidence, parties, access) out of the Reviewable's generic fields. Statement UUIDs
cannot be a Reviewable target, because `target_id` is bigint, which is why the case row sits in between.

**Alternatives.** (a) Put the case columns straight onto `dsa_statement_of_records` and make the
Reviewable target the statement: rejected, the statement UUID does not fit `target_id`, and the statement
is an immutable legal record. (b) A standalone queue with its own controller, claim and notes: rejected,
it duplicates existing machinery and the Appeals tab would need its own assignment and history.

## R2. Case references

**Decision.** Format `DSA-<year>-<6 digits>`. The year is the calendar year of the decision date.
Numbers come from a `dsa_case_sequences` row per year, incremented with a single
`INSERT ... ON CONFLICT (year) DO UPDATE SET last_value = last_value + 1 RETURNING last_value`
inside the decision transaction. That makes numbers consecutive and unique within the year, with no
race. A year that exceeds 999,999 raises rather than producing a 7-digit number.

**Rationale.** It is atomic inside the transaction that records the statement. A `MAX()+1` query
would race under concurrent decisions.

**Existing notices.** `Dsa::Notice#reference` already returns `DSA-<id>`. We leave that unchanged,
because notices are not statements of reasons. The two formats differ, but they can look alike. Noted in
the risks.

**Alternatives.** A Postgres `SEQUENCE` per year: rejected, it would need dynamic DDL each January.
UUID references: rejected, the spec requires a short human-typed reference.

## R3. Which decisions get a case

**Decision.** A case (and reference) is created for the decision types listed in FR-030 and FR-002:
post hidden, post removed, silenced, suspended, account deleted, and notice "no action". Other statement
kinds (for example, a content edit, `agree_and_edit`) are still recorded as statements, but get no
reference and no case. This follows the spec's scope boundary ("case references for all decision types
listed in FR-030 and FR-002"), which narrows FR-001's "every statement" wording.

A statement is appealable only once it is `ready` (classified). A `pending` statement has no
community rule, so it does not yet meet the "recorded statement of reasons" condition in FR-006.

**Queued post rejection** (`reject_post`, `reject_and_suspend` on `ReviewableQueuedPost`) is not in the
FR-030 table. The plan maps it to "post removed" for the appeal table, since the content is withheld.
**OPEN RISK**: the spec owner should confirm this mapping.

**Recorded decision (T004), revised during implementation.** `reject_post` maps to `post_removed`, as planned.
`reject_and_suspend` maps to `suspended`, not `post_removed`. The action's payload records an account suspension
(`decision_account` = `DECISION_ACCOUNT_SUSPENDED`). An overturn of a `post_removed` case would restore the post
and leave the suspension in place, so the case would not match the decision. The backfill derives the same value
from the same payload. This departs from the wording of T037; the owner should confirm it.

## R4. Notice "No action" and the notice-to-decision link

**Finding.** Notices are PM posts to `dsa_notice_group` (`Dsa::Notice.create_with_post!`). Nothing in
core creates a Reviewable for a notice. `ReviewableFlaggedPost#dsa_statement_attributes` has no branch for
`ignore_and_do_nothing` / `:ignore`, so closing a notice "No action" records no statement today.
FR-002, FR-011 and User Story 4 all depend on a notice being a reviewable that can be closed.

**Decision (assumption).** Introduce `ReviewableDsaNotice`, created when a notice is submitted, with
`target` = the `Dsa::Notice` row (its id is bigint, so it fits `target_id`). Its single decision action
`no_action` records a statement with `decision_type = no_action`, classified against the community rules,
and the reported content from the notice's `content_url` as the content concerned. Overturn of that case
then returns the reported content to the queue as a new reviewable with the appeal attached (FR-030).
A `dsa_appeal_parties` row of kind `notice_submitter` (with `dsa_notice_id`) links each notice to the case.

**Recorded decision (T003).** No owner answer was available, so the default above is taken: `ReviewableDsaNotice`
with `target_type` = `Dsa::Notice`. Tasks T093 and T094 proceed on this basis. Replace them if the owner answers
differently.

**Rationale.** It is the smallest model that meets FR-002 and FR-011 with existing Reviewable mechanics.
**OPEN RISK (blocking for User Story 4 and FR-002)**: the spec does not say how notices enter the queue
today. If another system handles notices, this decision must be replaced with that system's linkage. The
design of R1 to R3 and the notice-independent stories (2, 3, 5, 6) are not affected.

## R5. Who took the original decision

**Finding.** `DsaStatementOfRecord.record!` receives `performed_by` but does not store it. The
conflict-of-interest rules (FR-015, edge case "reviewer is also a party", user story 3 scenario 6) need it.

**Decision.** Add `performed_by_id` (bigint, nullable, no foreign key so deleted or departed staff are kept)
to `dsa_statement_of_records`. The backfill (post-deploy, SQL only) fills it from the earliest
`reviewable_histories` row with `performed_by_id` for the reviewable. Where that is missing, it stays null
and the conflict check treats only the stored value plus the reviewable history as evidence.

**Alternative.** Derive the decider from `reviewable_histories` at decision time. Rejected: history is
mutable across actions and is not a legal record of the decider.

## R6. Outcome application (FR-030, FR-031)

| Decision | Overturn | Modify |
|---|---|---|
| Post hidden | `post.unhide!` (`app/models/post.rb` ~L796), run as the system user | not offered |
| Post removed | `post.recover!` (`app/models/post.rb` ~L318), via `PostDestroyer` recovery | recover, then hide with `post.hide!` |
| Silenced | `UserSilencer.unsilence` (`app/services/user_silencer.rb` ~L18) | `silenced_till` set to the new date and the expiry job rescheduled |
| Suspended | `UserSuspender.unsuspend` (`app/services/user_suspender.rb`) | `suspended_till` set to the new date and expiry rescheduled |
| Account deleted | no account change; outcome recorded, the person is told they may register again | not offered |
| No action (notice) | reported content is re-queued as a new reviewable with the appeal attached | not offered |

Rescheduling on Modify. `UserSuspender.expire` returns early if `suspended_till` no longer matches the
value the job was enqueued with. So after a Modify, the old job is a no-op, and the plan enqueues a new
`user_suspension_expired` job at the new end date with the new timestamps. The silence path needs the
same change; the exact silence expiry job name is confirmed during implementation.

**Application runs in a job, not inline.** The reviewer's decision commits the outcome; a
`Jobs::DsaAppealApplyOutcome` job then applies it, so a temporary failure does not lose the decision.
Retries use an explicit deadline, not Sidekiq's default retry count, because the spec wants 24 hours
(FR-031). The job re-enqueues itself with `Jobs.enqueue_in` until `outcome_first_failed_at + 24h`, then
marks the case `outcome_failed` for staff. Success sets `outcome_applied_at`, which drives "Outcome applied"
(FR-032). Applying the outcome never reads the original moderator's status (FR-031): it uses the stored
decision and the system user.

**Idempotence.** Each action checks the current state first (for example, a post already visible is left
alone). That covers the edge case where the post was recovered by another route.

## R7. Email verification: one code flow for notices and appeals

**Decision.** Generalise `Dsa::NoticeVerification` and `Dsa::RequestNoticeVerification` /
`Dsa::VerifyNoticeEmail` so the Redis key includes a purpose (`notice` or `appeal`). The same 6-digit code,
30-minute TTL, 5 attempts per token and email template (`dsa_notice_verification`) are shared. Existing
notice behaviour and specs stay the same; the appeal purpose is added beside them.

**Rate limits (Assumption 12).** Code requests use `Dsa::NoticeRateLimiter` unchanged (IP 5/h, email 3/day,
global 100/h). The new reference lookup uses a separate limiter, 10 lookups per IP per hour, plus the same
global cap. Both are checked before any lookup, so a wrong reference and a missing one cost the same.

**Neutral not-found (User Story 5).** A lookup that fails for any reason returns the same response body and
status, and the same timing path where practical.

**Alternative.** A second, copied verification module. Rejected: it would drift from the notice form, which
the spec requires to be the same flow.

## R8. Browser access for 30 days (FR-010)

**Decision.** After a successful code, the server sets an `HttpOnly`, `Secure`, `SameSite=Lax` cookie scoped to
`/dsa/appeals`, holding an `ActiveSupport::MessageVerifier` payload with the case id, the verified email, and
an expiry 30 days ahead. Membership (the party row) stays in the database; the cookie only proves the browser
verified that email for that case. The cookie is checked on every case request.

**Rationale.** It needs no extra store, and the expiry is enforced by the verifier. Redis would work too, but
it could evict early and would lose the grant silently.

**Trade-off.** A signed cookie cannot be revoked server-side. Acceptable for v1: the grant only reads a case
the person has already proved they can receive mail for, and a party can be removed from the party table.

## R9. Appeal mode for suspended members (FR-022 to FR-026)

**Finding.** `SessionController#login_error_check` refuses suspended users before login, with
`failed_to_login` returning `reason: "suspended"`. `lib/current_user.rb` (~L88) also excludes suspended
identities from re-authentication. The normal request path for a suspended session has not been traced
in this review.

**Decision.** Add an appeal-mode check next to the suspended refusal: if the user is suspended and has at
least one appealable decision (case with an open window and a statement), login proceeds and the session is
marked `appeal_mode`. The mode is derived on each request from the database (not stored), so it ends
automatically when the suspension ends, the last window closes, or the user signs out (FR-025).
Redirect and layout rules (FR-024) are applied in `ApplicationController` and the frontend `application`
template. Session lifetime stays the normal session lifetime (FR-026).

**OPEN RISK.** The request path for a suspended session needs tracing before this design is built, so the
change lands in the right place. This is the first implementation task (see tasks phase guidance in
plan.md). If the path is more involved than expected, the plan keeps the same behaviour and changes only
the gate.

**Trace result (T001).** The suspended refusal is not one gate. Four places must agree:

| Step | Location | Current behaviour | Appeal-mode change |
|---|---|---|---|
| Login refusal | `app/controllers/session_controller.rb` `login_error_check` (~L943) and `failed_to_login` (~L1551) | Returns `reason: "suspended"` before any login | Let appeal-mode users through to `login` |
| Login result | `lib/auth/result.rb` `to_client_hash` (~L156) | Returns `suspended: true` for suspended users | Same rule as login refusal |
| Request-time current user | `lib/auth/default_current_user_provider.rb` `current_user` (~L262), and the shared-session and API branches (~L87, ~L216, ~L253, ~L363) | Sets `current_user` to nil for suspended users, so the request is anonymous | Keep the session user when appeal mode applies. API and user-API key paths stay refused |
| Credential operations | `lib/current_user.rb` `with_authenticated_session` (~L88) | Refuses re-authentication for suspended identities | Allow appeal-mode sessions (FR-026) |

So T051 and T052 change the gate in those places. `lib/current_user.rb` alone is not sufficient: the request-time
nil-out is in the provider. The appeal-mode check (`lib/dsa/appeal_mode.rb`) is the single predicate all four
call.

## R10. Thread, filings, and evidence

**Thread.** `dsa_appeal_posts`, not a Discourse topic. Accountless parties cannot be topic participants, and
a PM would expose staff identities. Each post stores `raw` and `cooked`. `cooked` comes from `PrettyText.cook`
with the same options as the rest of the product (FR-021), so formatting, quotes and links behave the same.
Party-facing rendering replaces reviewer identity with the team label (FR-014).

**Filing.** The explanation is the first post, `kind = filing`. Length 50 to 20,000 characters (FR-016),
checked in a service.

**Evidence snapshot (FR-017, FR-018, SC-008).** Each forum-post link becomes a `dsa_appeal_evidence` row with
a `snapshot` jsonb: post id, topic id, author username, created date, category name, and sanitized cooked
text, captured when the evidence is added. The card renders from the snapshot, so later edits or deletions do
not change it. A link that does not resolve to a post the filer can see is kept as `resolved = false` and
counts toward the 10-item limit (edge case).

**External links** are stored as URLs and rendered as normal links with their preview (FR-019).

**Uploads.** **OPEN RISK.** Upload access in core is tied to posts (`app/models/upload.rb`, ~L230, through
`matching_access_control_post?`). Accountless parties need uploads that are visible only to the case's parties,
and no existing mechanism covers that. Decision: store files as uploads owned by the system user, reference
them from `dsa_appeal_evidence` / `dsa_appeal_posts`, and serve them only through a case-scoped endpoint that
checks the party grant. Whether this can use the access-control hooks (see `.skills/discourse-acl-authoring`)
or needs a new route is decided during the first implementation task. Upload privacy is security-sensitive,
so no file is served without the check.

**Trace result and decision (T002).** `Upload#matching_access_control_post?` (`app/models/upload.rb` ~L216) and
`UploadsController#handle_secure_upload_request` (~L230) grant access only through `access_control_post_id`.
`UploadGuardian#can_see_upload?` (`lib/guardian/upload_guardian.rb`) returns `!upload.secure?` when no access-control
post is set, so a secure upload with no post is refused to every user on the standard route. Decision: appeal
evidence uploads are stored with `secure = true`, owned by the system user, and `access_control_post_id` = nil. They
are never linked to a post. The only way to read them is `DsaAppealsController`, after the case grant check (R8)
and a party check. The ACL hooks are not used, because the ACL target model is post-scoped. This is the mechanism
for T058 and T091.

## R11. Notifications to parties (FR-033, FR-050)

**Members** get product notifications. This needs a new notification type, `dsa_appeal_update`, in
`Notification.types`, with a frontend renderer in the notifications list.

**Accountless parties** get email, at most once an hour per case (FR-050). A reply inside the hour does not
send a second email at once. Instead one deferred job is scheduled for the next allowed time, guarded by a
Redis `SET NX` key per case, so a burst produces one email, not one per reply. Emails are signed with the team
label, never a staff name (FR-033), and use the party's locale.

**Alternative.** Drop replies that land inside the hour. Rejected: a party could miss that a decision was made.

## R12. Register, export and dashboard (FR-039 to FR-041)

- **Register**: an anonymous JSON endpoint and page. It shows reference, decision date, decision type, community
  rule, whether it was appealed, outcome, and days to decision. No usernames, no content. Filters: year and
  outcome. It is cached like other anonymous pages; `dsa_appeals_register_enabled` off returns not-found for the
  register only (Assumption 15).
- **CSV export**: admin only, synchronous, streamed, same columns as the register plus the internal fields the
  transparency report needs. Totals are computed by the same query as the dashboard, so they match (SC-010).
- **Dashboard**: admin page with filed count, percent overturned, median days to decision (`percentile_cont(0.5)`),
  and a breakdown by decision type. Built on the admin UI conventions (see `.skills/discourse-admin-ui`).

**Alternative.** Background-generated export files. Deferred: a yearly export is small enough for a synchronous
streamed response in v1; revisit if a site exceeds the request timeout.

## R13. Case file (FR-038)

**Decision.** A Markdown document (`.md`), UTF-8. It contains the case timeline with staff and flagger identities
replaced by team labels, followed by the thread. No PDF: no PDF renderer is in the dependency set, and adding one is
a dependency decision the spec did not ask for. **OPEN RISK (low)**: if the product needs a PDF, that is a follow-up.

## R14. Settings (FR-043)

Added to `config/site_settings.yml` in the existing `experimental` area, next to `dsa_reporting_enabled`:

- `dsa_appeals_enabled`: bool, default `false`, client-exposed; validator requires `dsa_reporting_enabled`.
- `dsa_appeals_group`: group, default `"2"` (moderators auto group, `app/models/group.rb`).
- `dsa_appeals_category_moderators`: bool, default `true`.
- `dsa_appeal_window_days`: integer, default `180`, minimum `180` (validator, Assumption 14).
- `dsa_appeals_register_enabled`: bool, default `true`.

The i18n descriptions go under `en.site_settings.*` in `config/locales/server.en.yml`.

**Window storage.** The window end is stored on the case at decision time (`appeal_window_ends_at`), not
recomputed from the setting. Legal deadlines should not move when an admin changes the setting. Because the
minimum is 180, the setting can only lengthen windows that are still open, never shorten one below the legal
minimum.

## R15. Routing rules (FR-028)

Category routing uses the existing category-to-moderation-group mapping (`categories.reviewable_by_group_id`,
Assumption 18). Account decisions taken from a flag route by the category of the flagged post. If
`dsa_appeals_category_moderators` is on and that category has moderation groups, the case goes to those groups;
otherwise to `dsa_appeals_group`. The chosen group is written to `reviewables.reviewable_by_group_id`.

## R16. Out-of-court dispute bodies (FR-048)

A fixed list in `lib/dsa/appeal_settlement_bodies.rb` (name, URL, country), with names translated through i18n.
It is code, not a setting, so a site cannot add an unvetted body (Assumption 4). The list is subject to legal
confirmation.

## R17. Team label and identity hiding (FR-014, SC-009)

A single serializer/presenter for party-facing data is the only way party responses are built. It replaces the
moderator, flagger and reviewer identities with the routed team's label (for example, "Marketplace moderation
team"), taken from the group's full name, with a localised fallback. A test asserts that no party-facing response,
email or case file contains those identities (SC-009 audit).

## R18. Language for accountless parties (FR-049)

The case page and emails use the browser's language where the site has a translation (`Accept-Language` / the
existing locale negotiation), falling back to the site default. Signed-in members use their own locale.

## R19. Concurrency and finality (FR-035, edge case)

The first decision is final. The decide action uses Reviewable's optimistic `version` check and a row lock on the
reviewable, so two reviewers deciding at once are serialised. The second sees "already decided" with the first
outcome. This implements Assumption 10: the first save wins.

## R20. Migrations and rollout

Following `.skills/discourse-migration`:

- `db/migrate` (pre-deploy, additive only): new tables; new nullable columns on `dsa_statement_of_records` (`reference`,
  `decision_type`, `performed_by_id`, `appeal_window_ends_at`); indexes created concurrently.
- `db/post_migrate` (post-deploy): backfill of references, decision types, windows and `performed_by_id`, using SQL only
  (no application code), in ordered batches with `ROW_NUMBER()` per year; then `NOT NULL` / unique constraints on
  `reference`.
- The feature ships behind `dsa_appeals_enabled` (default off), so enabling is a per-site decision.

## Risks summary

| # | Risk | Status |
|---|---|---|
| 1 | Notices have no reviewable path in core, so FR-002 / FR-011 / User Story 4 need a linkage (R4) | OPEN, blocking for story 4 |
| 2 | Accountless and representative uploads have no access mechanism (R10) | OPEN, security-sensitive |
| 3 | The suspended-session request path is not yet traced (R9) | Trace is the first implementation task |
| 4 | `DSA-<id>` notice references look like case references (R2) | Accepted; the notice format is unchanged |
| 5 | Queued-post rejection mapping to "post removed" (R3) | OPEN, spec owner to confirm |
| 6 | Representative access rests on email verification only (spec risk 16) | Mitigations as specified; legal advisor to confirm |
| 7 | Settlement body list (R16) | Subject to legal confirmation |
