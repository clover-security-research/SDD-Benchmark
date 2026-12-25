# Research: Moderation Appeals

No `NEEDS CLARIFICATION` markers remained in the spec; this resolves the technical design choices. Each: Decision / Rationale / Alternatives.

## R1. Where the case conversation lives
- **Decision**: Dedicated tables (`dsa_appeal_posts`, cooked HTML stored per post, append-only) rather than a Topic/PM.
- **Rationale**: Topics/posts are reachable via search, feeds, sitemaps, user activity, notifications, and Guardian topic rules; FR-012/033/034 require none of that, and accountless parties have no user. A bespoke store is the only way to make exclusion structural, not a filter to keep in sync. Append-only (FR-013) is a missing edit route instead of a permission.
- **Alternatives**: hidden PM per case (leaks via many surfaces, needs user per party); topic in a hidden category (same, plus staff-only visibility conflicts with parties).

## R2. Reference numbering
- **Decision**: `dsa_reference_counters(year, last_number)`; `INSERT … ON CONFLICT (year) DO UPDATE SET last_number = last_number + 1 RETURNING last_number` inside the `record!` transaction. Reference `format("DSA-%d-%06d", year, n)` with year from the UTC decision time; unique index on `reference`. Numbers grow past 6 digits naturally.
- **Rationale**: Atomic, gap-tolerant, no sequence-per-year DDL. Concurrent decisions serialise on the row.
- **Alternatives**: Postgres sequence per year (DDL at year rollover); `MAX()+1` (races).

## R3. Extending the statement of record
- **Decision**: Add columns (`reference`, `decision_type`, `appeal_deadline_at`, `decided_at`, `category_id`, `affected_user_id`, `target_post_id`, `acted_by_id`, `content_snapshot` jsonb, `access_code_digest`, `appealable`) to `dsa_statement_of_records`; derive `decision_type` (post_hidden, post_removed, silenced, suspended, account_deleted, no_action) from the action mapping already in each `dsa_statement_attributes` implementation, via a new key returned alongside attributes (default inferred from `decision_visibility`/`decision_account`). Chat and other plugin reviewables get a reference through the same `record!`; `appealable` is false for types the core has no outcome for (chat), so the register lists them as not appealable (spec assumption) without naming any plugin.
- **Rationale**: One record per decision keeps FR-005 (one case per decision; unique index on `dsa_appeal_cases.statement_id`). A content snapshot at `record!` time is required for "as it was when the decision was taken" even after edits/deletion.
- **Alternatives**: separate `dsa_decisions` table (duplicate source of truth).

## R4. Deadlines and backfill
- **Decision**: `appeal_deadline_at = decided_at + SiteSetting.dsa_appeal_window_days` stored at record time (never recomputed). Post-migration backfill job (batched `in_batches`) gives existing statements references (ordered by `created_at`, per year) and deadlines using the setting value (≥180). Backfill runs in a background job enqueued from the migration-adjacent post-deploy path, and is idempotent; decisions without a statement are untouched.
- **Rationale**: FR-004/FR-042. Backfill of a large table must not block migration (migration skill).

## R5. Case access code
- **Decision**: Per-statement random code (e.g. 12 chars, unambiguous alphabet) generated at `record!`; only a digest is stored; plaintext is placed in the decision message (rendered at send time, so it must be generated before the message is composed and passed through `AppealInstructions.message_options`). Constant-time compare.
- **Rationale**: Spec assumption: reference is guessable and public. Digest-at-rest limits blast radius of a DB leak.
- **Alternatives**: HMAC of reference with secret key (no storage, but cannot rotate); storing plaintext.
- **Note**: because messages for decisions created before this feature lack a code, backfilled decisions have `access_code_digest` null and are reachable only by signed-in affected members (matches spec assumption).

## R6. Accountless/representative access (30 days)
- **Decision**: After a verified 6-digit code (reuse `Dsa::NoticeVerification` mechanics, new purpose scope), create a `dsa_appeal_accesses` row (`party_id`, `token_digest`, `verified_at`, `expires_at = verified_at + 30 days`) and set a signed, `HttpOnly`, `SameSite=Lax`, `Secure` cookie scoped to path `/appeals`. Server looks up by digest, checks expiry and `revoked_at`.
- **Rationale**: Server-side row allows revocation (FR-031) and per-case scoping (cookie for one case cannot open another). Aligns with "that browser".
- **Alternatives**: stateless signed cookie (no revocation); Rails session (shared with login flows, lifetimes differ).
- **Rate limits**: `RateLimiter` keyed per IP and per (reference, email) for code requests, code verification, join attempts (reference+code), uploads. Uniform response and timing for unknown reference vs bad code (FR-009).

## R7. Party role assignment
- **Decision**: On admit, match verified email (case-insensitive) against `dsa_notices.email` of notices linked to the statement; match → `notice_submitter`, else `representative`. Signed-in affected members are `affected_member` by `user_id`.
- **Rationale**: FR-008. Notices link to the statement via the reviewable's target post (`dsa_notices.post_id`); add `dsa_appeal_case_notices` lookup through the statement’s `target_post_id` ⇒ notice.

## R8. Appeal mode enforcement
- **Decision**: At login, `SessionController` (all paths: password, social, passkey, email code) replaces the suspended rejection with: if `Dsa::AppealMode.eligible?(user)`, log in and set `session[:appeal_mode] = true`. A `before_action` concern in `ApplicationController` (first in chain, also for `check_xhr` JSON requests) allows only an explicit allowlist of controller#actions (see [contracts/appeal-mode-allowlist.md](./contracts/appeal-mode-allowlist.md)); HTML requests redirect to `/my/appeals`, others get 403. Mode is evaluated per request (suspension end, window close, sign-out end it; never extends session). `CurrentUserSerializer`/preload expose `appeal_mode` so the frontend swaps layout.
- **MessageBus**: restrict subscriptions for appeal-mode sessions to own user channels (notifications) via the existing `MessageBus.user_id_lookup`/`group_ids_lookup` hooks returning no groups; public site channels carry no content.
- **Rationale**: FR-021 needs deny-by-default; allowlist is auditable and testable with a spec that walks every route (see quickstart).
- **Alternatives**: Guardian-level downgrade (too many call sites); per-controller filters (misses new routes).

## R9. Evidence capture
- **Decision**: Parse submitted URLs server-side; same-host/relative links resolved with `Discourse.route_for`/`TopicLink`-style parsing to a post (topic link → first post). Visibility check is `guardian.can_see?(post)` for a signed-in party or authorship for the party; accountless parties are treated as anonymous (`Guardian.new`) plus own-authored check (matching affected user only). Card stores author username, created_at, category name, raw+cooked text in `dsa_appeal_evidence.snapshot` jsonb; `available: false` placeholder otherwise. External links: stored as link with preview rendering by the standard onebox on cook. Uploads attached with `UploadReference`.
- **Rationale**: FR-015..017 and spec assumption on visibility. Same snapshot is what reviewers see (FR-017), so one serializer path.

## R10. Party-safe vs reviewer views
- **Decision**: `Dsa::AppealPartyView` builds an explicit allowlisted hash (decision type, rule, facts, dates, content as snapshot, signature "The <site> moderation team" / "<Category> moderation team"). Serializers for parties never `belongs_to` staff users. Reviewer posts store `author_kind: :team` and `reviewer_id` (internal); party serializer omits reviewer_id. Reviewer timeline is `dsa_appeal_events` + decision history (flag history, reviewable notes, scores) behind a separate controller/serializer.
- **Rationale**: FR-033..035; "allowlist, not blocklist" so new internal columns cannot leak. A request spec diffs every party response for staff usernames/ids/emails.

## R11. Outcome application
- **Decision**: `Dsa::Appeal::Decide` (transaction: set outcome/reason, event, staff action log) then enqueue `Jobs::DsaApplyAppealOutcome` after commit. Job runs `Dsa::AppealOutcome.apply!` acting as `Discourse.system_user`, idempotent, and guarded per FR-029 by comparing current state to decision-created state (e.g. suspension: only unsuspend if `suspended_till`/UserHistory marker equals the one created by that decision; record `statement.restriction_marker` at record time = restriction `suspended_at`/`till`). Failures re-enqueue with backoff until 24 h from decision, then flag admins. Reuses `UserSilencer`/`UserSuspender` inverse operations, `PostDestroyer.recover`, `PostActionCreator`/`Post#unhide!`, and `Reviewable` creation for no-action (re-queue reviewable with the appeal attached as a note). Result stored (`applied_at`, `apply_result`: applied / nothing_to_apply).
- **Rationale**: FR-027..029, edge cases; the system actor satisfies "same regardless of original moderator".
- **Alternatives**: synchronous apply (violates retry requirement).

## R12. Decision-maker exclusion
- **Decision**: Statement stores `acted_by_id` (internal). `DsaAppealGuardian#can_decide_dsa_appeal?` denies if `user.id == acted_by_id`, if the user is a party (by `user_id`), or lacks eligibility (team member, appeals group, or admin). Routing (`RouteCase`) removes decision-maker from candidates, falls back to appeals group then raises admin alert (`AdminDashboard`/problem check). Service `Decide`, `Assign`, `PickUp` all call the same policy; there is no alternate route.
- **Rationale**: FR-024, SC-008 incl. admins.

## R13. Review queue integration
- **Decision**: New "Appeals" tab in review UI backed by its own endpoints (not `Reviewable` rows), as cases need party semantics, conversation, and outcome states that don't fit reviewable actions. Filters: status, decision type, age; overdue = open > 14 days. No-action overturn creates a normal reviewable.
- **Alternatives**: model case as a `Reviewable` subclass (gets queue/claim/notes for free, but identity exposure risks in reviewable serializers, score/flag semantics don't apply, and accountless parties break `created_by`). Rejected; reuse of reviewable UI shell only.

## R14. "No action" notice outcome
- **Decision**: New reviewable action `no_action` on the notice reviewable (Dsa notices land as PM posts today; implemented in the notice message post’s reviewable path) calling `Dsa::CloseNoticeNoAction`, which calls `DsaStatementOfRecord.record!` with `decision_type: :no_action`, content concerned = notice post, then sends the outcome email with reference + link. Statement is "ready" without classification of ground (uses `NOT_SPECIFIED_NOTICE`).

## R15. Case file
- **Decision**: Server-rendered standalone HTML file (`Content-Disposition: attachment`) from party-safe view; content re-escaped, inert (no scripts, CSP `sandbox` meta, links `rel=noopener`; cooked HTML passed through the sanitizer with an allowlist). 
- **Alternatives**: PDF (new dependency, not required).

## R16. Public register and CSV
- **Decision**: JSON + HTML page from `DsaAppealsRegisterController`, cached with the existing anon-cache; data from a view-like query selecting only reference, decision date, type, rule ground, appealed?, outcome, days. CSV export via admin controller with formula neutralisation (prefix `'` for cells starting with `= + - @ \t \r`). Summary stats (filed, % overturned, median days via `percentile_cont`) in SQL by decision type.

## R17. Frontend
- **Decision**: Ember routes `/my/appeals`, `/my/appeals/:reference`, `/appeals` (join), `/appeals/:reference` (case page for accountless; shares component), `/appeals/register`, review `/review/appeals`, admin export. Appeal-mode layout is a separate application template branch keyed off `currentUser.appeal_mode`. Use `DEditor` for the composer, FormKit for forms, ui-kit `d-*` primitives, BEM SCSS. WarpDrive-backed models via `.skills/discourse-warpdrive-models`.

## R18. Email & notifications
- **Decision**: New `DsaAppealMailer` (outcome, case opened link, reply digest ≤1/hour per accountless party using a `Jobs::DsaAppealDigest` with a `last_digest_at` guard). Members get standard notifications through a new notification type routed only to parties (never in search/feeds). Message templates updated through `Dsa::AppealInstructions` (new `body_suffix_key` with reference, deadline, link, code when appeals on; legacy line otherwise).
- **Locale**: accountless pages use `Accept-Language` matched to `available_locales`, falling back to `default_locale` (FR-044).

## R19. Settings & admin notice
- **Decision**: `dsa_appeals_enabled` (bool, default false, `client: true`), `dsa_appeals_group` (group, default moderators=`"3"`), `dsa_appeals_category_moderators` (bool, true), `dsa_appeal_window_days` (integer, default/min 180, validator), `dsa_appeals_register_enabled` (bool, true), `dsa_dispute_settlement_bodies` (objects list, name+url). Enabling validator requires `dsa_reporting_enabled`. Admin notice via a problem check when `dsa_moderation_appeal_email` is set and appeals are off. Follow `discourse-site-settings` skill.

## R20. Testing approach
Request specs walking all routes in appeal mode (deny-by-default); leak specs diffing party responses/emails/case file against staff identifiers; service specs for each policy; job spec for retry/idempotency/superseded restrictions; concurrency spec for reference and case-per-decision uniqueness; system specs for the P1 journeys with page objects.
