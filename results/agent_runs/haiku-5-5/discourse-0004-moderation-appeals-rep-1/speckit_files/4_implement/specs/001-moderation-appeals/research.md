# Research: Moderation Appeals

**Feature**: `001-moderation-appeals` | **Date**: 2026-12-23 | **Plan**: [plan.md](plan.md)

Nobody was available to answer questions. Each open point below was decided by the planner and is recorded as a Decision with its Rationale and Alternatives. Items marked **Risk** need confirmation during implementation; they do not block the plan.

## Findings from the codebase

These facts constrain the design. Paths are project-relative.

| # | Finding | Where |
|---|---------|-------|
| F1 | Statements of reasons already exist as `DsaStatementOfRecord` (uuid id, `reviewable_id`, JSON `payload`, `status` pending/ready). Created by `DsaStatementOfRecord.record!` when a reviewable action runs and `dsa_reporting_enabled` is on. | `app/models/dsa_statement_of_record.rb`, `app/models/reviewable.rb` (~L478-500) |
| F2 | Reviewable actions that trigger a statement are declared with `dsa_classification_required: true` in `ReviewablePost` (hide, remove) and `ReviewableUser` (suspend, delete). | `app/models/reviewable_post.rb` (L70-91), `app/models/reviewable_user.rb` (L63) |
| F3 | Notices are **not** reviewables. `Dsa::Notice` stores the report and creates a private message to the group in `SiteSetting.dsa_notice_group` (`PostCreator`, `target_group_names`). No close or triage state exists. | `app/models/dsa/notice.rb`, `app/services/dsa/submit_notice.rb` |
| F4 | Notice verification is a 6-digit code keyed by a 64-hex token, stored in Redis for 30 minutes, with 5 attempts per token via `RateLimiter`. No per-email request limit exists on the code request. | `app/models/dsa/notice_verification.rb`, `lib/dsa/notice_rate_limiter.rb` |
| F5 | Outgoing notice emails with a verification code use `DsaNoticeMailer` and the job `dsa_notice_verification`. | `app/mailers/dsa_notice_mailer.rb`, `app/jobs/regular/dsa_notice_verification.rb` |
| F6 | `Dsa::AppealInstructions.message_options` is the single seam used by every decision message (post hidden/removed, silence, suspension, queued posts, post destroyer, reviewable moderation actions). It currently only adds the legacy appeal-email line. | `lib/dsa/appeal_instructions.rb` and its 8 call sites (`app/models/post.rb` L774, `app/services/user_silencer.rb` L49, `lib/post_destroyer.rb` L498, `lib/reviewable_moderation_actions.rb` L5, etc.) |
| F7 | `dsa_moderation_appeal_email` is the legacy setting (type email, default empty). | `config/site_settings.yml` L4975 |
| F8 | `Reviewable.viewable_by` returns `none` unless the user is staff or a category group moderator. Non-staff members see a reviewable only through `reviewable_by_moderator` or a `category_moderation_groups` match on `category_id`. | `app/models/reviewable.rb` L580-630 |
| F9 | The `reviewable_by_group_id` column exists but is in `ignored_columns` on `Reviewable` and `Category`. **It cannot be used for routing.** | `app/models/reviewable.rb` L12, `app/models/category.rb` L6 |
| F10 | Category moderation is `CategoryModerationGroup` (category_id, group_id). `SiteSetting.enable_category_group_moderation` gates it. | `app/models/category_moderation_group.rb`, `lib/guardian.rb` L712, `app/models/about.rb` L116-141 |
| F11 | Suspended users are refused at login by `SessionController#login_error_check` (`failed_to_login` when `user.suspended?`), and the error payload is `reason: "suspended"`. | `app/controllers/session_controller.rb` L943, L1551 |
| F12 | `CurrentUser` refuses session-derived credential operations for suspended identities. | `lib/current_user.rb` L88 |
| F13 | Suspension and silence are applied by `UserSuspender` and `UserSilencer`. Unsuspend and unsilence are available as class methods. | `app/services/user_suspender.rb` L9-28, `app/services/user_silencer.rb` L10-18 |
| F14 | Post hide and unhide are `Post#hide!` (L725) and `Post#unhide!` (L796). Recovery is `PostDestroyer#recover` (L125) and `Post#recover!` (L318). | `app/models/post.rb`, `lib/post_destroyer.rb` |
| F15 | Anonymous page caching uses `discourse_expires_in(duration)`, which sets the anonymous cache duration for the request. | `app/controllers/application_controller.rb` L565-572, `lib/middleware/anonymous_cache.rb` L50 |
| F16 | The `UserHistory` action enum includes `suspend_user`, `unsuspend_user`, `silence_user` (the staff action log). | `app/models/user_history.rb` L61-383 |
| F17 | The `JSON:API Kit` is owned by `@Flink` in `CODEOWNERS`. It must not be changed without owner approval. | `CODEOWNERS` L51-57, `CLAUDE.md` |
| F18 | Constitution at `.specify/memory/constitution.md` is still the unfilled template. There are no ratified principles and no gates. `CLAUDE.md` is used as the governing guidance. | `.specify/memory/constitution.md` |
| F19 | The PRD (`Moderation Appeals PRD v1.3`) is not in the repository. Its §11 setting names and defaults could not be read. | none |

## Decisions

### R1. Placement: core, not a plugin

- **Decision**: Implement in core under `app/models/dsa/`, `app/services/dsa/appeal/`, `app/controllers/dsa_appeals_controller.rb` and friends, gated by a new site setting `dsa_appeals_enabled`.
- **Rationale**: The statement of reasons, notice, verification and legacy appeal-email code are all core (F1-F7). Appeals depend on them and on `Reviewable`. Core keeps the single `Dsa::AppealInstructions` seam in one place (F6).
- **Alternatives considered**: A `plugins/discourse-dsa-appeals` plugin. Rejected because the feature must change core code paths (session login, `Reviewable.viewable_by`, `CurrentUser`, the header and sidebar) that a plugin would need many hooks to reach.

### R2. Site setting names

- **Decision**: `dsa_appeals_enabled` (default false, requires `dsa_reporting_enabled`, FR-043), `dsa_appeals_group` (group, default empty, FR-044), `dsa_appeals_category_routing` (default true, FR-031 and spec Assumption), `dsa_appeals_window_days` (default 180, minimum 180, FR-004), `dsa_appeals_register_visibility` (default public, FR-039).
- **Rationale**: Names follow the existing `dsa_*` pattern in `config/site_settings.yml` (F7).
- **Alternatives considered**: Use the PRD §11 names. Not possible because the PRD is not in the repo (F19). **Risk**: rename to PRD §11 names if they differ; this is a one-line change per setting before any migration ships.

### R3. A case is a Reviewable; a decision is a `DsaStatementOfRecord`

- **Decision**: One `DsaAppeal` row per statement (unique index on `statement_id`). It holds the appeal state. A `ReviewableDsaAppeal` (STI subclass of `Reviewable`, target = `DsaAppeal`) provides queue presence, assignment, notes, scores, and reviewer history.
- **Rationale**: The queue, notes, assignment and history already exist for reviewables (FR-022, FR-033, FR-034). Creating a parallel queue would duplicate them.
- **Alternatives considered**: A standalone case table with its own queue UI. Rejected: it doubles the reviewer UI and the history logic.

### R4. Case reference

- **Decision**: Add `case_reference` (string, unique, not null after backfill) to `dsa_statement_of_records`, formatted `DSA-<year>-<six digits>`. A per-year sequence is held in a `dsa_case_reference_counters` table (year, last_value), incremented with `UPDATE ... RETURNING` in the same transaction as the statement insert.
- **Rationale**: FR-001 requires numbering in order within the year. A counter row locked per year gives gap-tolerant ordering without relying on Postgres sequences being per-year. Gaps are acceptable because the spec asks only for order.
- **Alternatives considered**: A Postgres sequence per year created by a migration. Rejected: each new year needs a migration or a job.
- **Backfill**: A post-deploy job (FR-046) assigns references to existing statements ordered by `created_at, id`. Migration rules in `.skills/discourse-migration` apply (run in `db/post_migrate`, batched).

### R5. Notice "No action" needs a new reviewable (largest gap)

- **Decision**: Add `ReviewableDsaNotice` created in `Dsa::SubmitNotice#create_notice` for each notice. It has one action, `no_action`, which records a `DsaStatementOfRecord` with decision type "no action" and target = the notice's post (FR-002). Other notice triage actions are out of scope.
- **Rationale**: FR-002 and Story 3 require closing a notice with "No action" (F3). Without a reviewable there is no close state.
- **Alternatives considered**: Close notices from the notice private message via a special reply. Rejected: a PM has no structured close state for the queue. **Risk**: this widens the notice flow beyond the existing code. It must be confirmed with Trust & Safety before the notice reviewable ships, because it changes who sees notices in the queue.

### R6. Appeals-group routing needs a new visibility rule

- **Decision**: Do not use `reviewable_by_group_id` (F9). Store the routed group on `dsa_appeals` as `routed_group_id`. Extend `Reviewable.viewable_by` with one branch: `reviewables.type = 'ReviewableDsaAppeal' AND user is in dsa_appeal.routed_group_id`. The `viewable_by` early return (`return none unless staff or category_group_moderator`, F8) is relaxed for members of the appeals group only.
- **Rationale**: F8 and F9 mean the appeals group cannot see appeals today. A targeted branch keeps the change inside one predicate.
- **Alternatives considered**: Make the appeals group a `CategoryModerationGroup` on a synthetic category. Rejected: it pollutes category data and the admin UI. Restore `reviewable_by_group_id`. Rejected: it was removed from the model on purpose (`ignored_columns`), and reviving it touches unrelated queues.
- **Risk**: `viewable_by` is hot. The new branch must be indexed (`dsa_appeals(routed_group_id, status)`), and the change needs a query-count spec.

### R7. Routing and independence

- **Decision**: Route on filing. If `dsa_appeals_category_routing` is on and the decision category has `CategoryModerationGroup`s, the case goes to those groups (`category_id` = decision category). Otherwise `routed_group_id` = appeals group, and if that is unset or empty, to `Group[:admins]`. Independence (FR-030) is enforced in `DsaAppeal` decision authorisation: a reviewer who is the `decision_maker_id` can view but not decide. If the routed team has no other eligible member, the case is re-routed to the appeals group, then to admins.
- **Rationale**: FR-031 and FR-030 are explicit. Recording `decision_maker_id` on the appeal (never serialized to parties) keeps the check in one place.
- **Alternatives considered**: Filter the decision-maker out of the queue entirely. Rejected: the spec says they can see the case.
- **Decision-maker for a flag**: FR-032 says the category is the flagged post's category. The decision-maker is the staff user recorded in `reviewable_histories` for the action, or `performed_by` on `DsaStatementOfRecord`.

### R8. Suspended members: appeal mode

- **Decision**: At `SessionController#login_error_check`, skip `failed_to_login` when the user is suspended but `Dsa::Appeal::AppealMode.eligible?(user)` (an appealable statement within the window, or an open case; FR-019). Set `user.dsa_appeal_mode?` true for the request. A controller concern `DsaAppealModeRestriction` redirects every path other than the appeals routes, notifications, drafts and sign-out to `/dsa/appeals`. The `current_user` serializer returns `in_appeal_mode: true` so the frontend swaps the header, sidebar and nav for the appeals layout.
- **Rationale**: FR-019 to FR-021. An allowlist keeps the suspended session narrow.
- **Alternatives considered**: Grant the suspended user a special group. Rejected: it changes permissions broadly and persists after the suspension ends.
- **Risk**: `CurrentUser` refuses session-derived operations for suspended identities (F12). Appeal-mode requests must still be authenticated for the appeals routes. The implementation must not weaken F12 for other routes.

### R9. Verified access for parties without an account

- **Decision**: Reuse the notice verification pattern (F4) with a new `Dsa::Appeal::Verification` class. Code: 6 digits, 30 minutes, 5 attempts per code. Request limits: 3 code requests per (case, email) per hour and 10 per IP per hour, implemented with `RateLimiter`. Verified access is a signed, HttpOnly cookie that holds `party_id` and an expiry of 30 days (FR-009). The cookie is checked against the `dsa_appeal_parties` row on each request, so it is invalidated if the party row is removed.
- **Rationale**: Reusing the notice code path follows the existing pattern (F4, F5). The spec makes the rate limit an open dependency (spec Dependencies), so the numbers are set here.
- **Alternatives considered**: A Redis-backed access record for 30 days. Rejected: it is lost on Redis eviction, and a cookie with a server-side party check gives the same result.
- **Risk**: The request limit numbers are a judgement call. They follow `Dsa::NoticeRateLimiter` (3 per reporter per day) for the daily cap and are tighter per hour. Tune them with Trust & Safety.

### R10. Thread is a private message; evidence is a snapshot

- **Decision**: Each case has one private-message topic created with `PostCreator` as the system user, like `Dsa::Notice.create_with_post!` (F3). Posts from parties and reviewers are ordinary posts, so uploads, formatting, quoting and drafts work (FR-018). The party's identity (`dsa_appeal_party_id`) and the reviewer's identity (`dsa_appeal_reviewer_id`) are stored as post custom fields. The reviewer id is never serialized to parties. The case page renders its own thread serializer, which shows the team name for reviewer posts (FR-029) and the party label for party posts.
- **Rationale**: Reusing `PostCreator` gives uploads, cooking, mentions and notifications for free. The case page does not need to be the core topic page.
- **Alternatives considered**: A new `dsa_appeal_posts` table with its own cooking and uploads. Rejected: it duplicates the cooked-post pipeline.
- **Risk**: Uploads in a PM are readable only by topic participants under core ACLs. Parties without an account are not topic participants. Upload access for them must go through the case, not the topic. This needs a check in the research phase of the implementation (see the tasks phase). Also, suspended members are PM participants, so `PostCreator` must work for the suspended user in appeal mode.
- **Evidence snapshot**: A forum link is resolved with `Guardian#can_see_post?` for the party at save time. If visible, the snapshot (author username, `created_at`, category, plain text of `raw`, cooked excerpt) is stored in `dsa_appeal_evidence.snapshot` (jsonb). If not visible, or the post does not exist, it is stored as an ordinary link and the party is told (spec Edge Cases).

### R11. Outcome application and retry

- **Decision**: Decision and application are separate steps. Deciding writes `outcome`, `outcome_reason`, `decided_at`, and enqueues `Jobs::DsaAppealApplyOutcome`. The job calls the existing action (`UserSuspender.unsuspend`, `UserSilencer.unsilence`, `UserSuspender.expire` or the silence equivalent for Modify, `Post#unhide!`, `PostDestroyer#recover` then `hide!` for Modify on removed posts). It records `outcome_applied_at` on success. On failure the job re-enqueues itself every 5 minutes until `decided_at + 24.hours`, then sets `outcome_status = not_applied` and sends a system message to admins (FR-027).
- **Rationale**: A fixed re-enqueue keeps the retry visible and bounded, which Sidekiq's default backoff (about 21 days) would not be. The 1-hour target (SC-008) is met on success.
- **Alternatives considered**: Sidekiq's built-in retry. Rejected: its schedule and the 24-hour deadline do not match FR-027.
- **Independence from the original moderator** (FR-026): the apply step calls the system actions directly and does not check the original moderator's authority or whether they are still on the team.

### R12. Party notifications and digests

- **Decision**: Members get a notification (through the thread's normal notification path). Parties without an account get email. New-reply digests for them are batched by a scheduled job that runs at most once per hour per party (FR-038), keyed by a Redis timestamp.
- **Rationale**: Follows existing PM notification flow and keeps email volume bounded.
- **Alternatives considered**: Immediate emails per reply. Rejected by FR-038.

### R13. Public register and export

- **Decision**: `GET /dsa/appeals/register.json` plus an HTML page. It uses `discourse_expires_in` (F15) so anonymous requests are cached. It reads from `dsa_appeals` and `dsa_statement_of_records` with no names or content. The admin CSV export (`GET /admin/dsa/appeals/export.csv?year=`) uses the same query object so that the counts match (SC-009). The query object is `Dsa::Appeal::RegisterQuery`.
- **Rationale**: One query object guarantees the register and the export match (SC-009).
- **Alternatives considered**: Materialize a register table. Rejected for v1: volumes are small and the query object keeps one source of truth.

### R14. Admin dashboard

- **Decision**: A new admin page under the existing admin config area, built with the `discourse-admin-ui` conventions (`DPageHeader`, `d-table`). Metrics: filed count, percent overturned and median days to decision, grouped by decision type (FR-042).
- **Alternatives considered**: A core admin report (`Report.add_report`, `app/models/report.rb`). Not chosen: the dashboard needs a median and a per-decision-type breakdown in one view, and the page-level UI pattern already fits the admin-ui skill. Revisit if the admin reports UI proves simpler during implementation.

### R15. Party-facing identity

- **Decision**: Two serializers for the same case timeline. The reviewer serializer reads `reviewable_histories`, flags, notes and assignments (FR-034). The party serializer reads `dsa_appeal_timeline_events` only, which is written with no staff or flagger identity (FR-035, FR-036). Party notifications and emails are built from the party template, which has no staff identity field (FR-037). A `DsaAppealTimelineEvent` row is written at each state change, the only source for party views.
- **Rationale**: One write path, two projections. The party projection cannot leak identities because it never reads them.
- **Alternatives considered**: Filter the reviewer timeline at render time. Rejected: a filter bug would leak identities, and the spec's SC-007 is zero instances.

### R16. JSON:API Kit

- **Decision**: Do not use or change `lib/json_api_kit`. Endpoints use the same controller and JSON conventions as `DsaNoticesController` and `DsaStatementsController`.
- **Rationale**: The Kit is owned by `@Flink` (F17). Nothing in this feature requires changing it.

### R17. Locale

- **Decision**: Parties without an account see interface text in the browser language where a translation exists (spec Assumptions). Thread content is stored as written.
- **Rationale**: Matches the spec's decision on PRD open question 2.

### R18. Constitution gate

- **Decision**: The constitution is the unfilled template (F18). The gate is evaluated against `CLAUDE.md` instead. Recorded as a gate note in `plan.md`, not as a violation.

## Open items for the implementation phase

These are not blockers for the plan. They are listed so that `tasks.md` can carry them.

1. Confirm the setting names against PRD §11 (R2).
2. Confirm the notice triage scope with Trust & Safety (R5).
3. Confirm the appeals-group visibility rule and run a query-count spec on `viewable_by` (R6).
4. Confirm upload access for parties without an account (R10).
5. Confirm deleted-account address retention and the Article 21 link list (spec Dependencies).
6. Tune the verification rate-limit numbers (R9).

## Implementation decisions

Recorded during `/speckit-implement`. These are the project record for all developers (T116). Each D-item from tasks.md is listed with its status.

### Status of the D-decisions

- **D1 Helper paths.** Done as written: `lib/dsa/appeal/` holds `CaseReference`, `Verification`, `RegisterQuery`, `CaseFile`. Services stay in `app/services/dsa/appeal/`.
- **D2 Model names.** Done: `DsaAppeal`, `DsaAppealParty`, `DsaAppealEvidence`, `DsaAppealTimelineEvent` in `app/models/dsa_*.rb`.
- **D3 Replies after a decision.** Done: replies and evidence are refused once `decided` (422).
- **D4 Notice triage scope.** Only `no_action` ships. The Trust & Safety confirmation (T076) is still open. It is a release gate, not code.
- **D5 Uploads for parties without an account.** Spike result below. The party download path is not built, so no-account parties can add links only.
- **D6 Deleted-account address.** Done as written in `Dsa::Appeal::Join`. The retention practice is still to be confirmed by Trust & Safety.
- **D7 Verification limits.** Done: 6 digits, 30 minutes, 5 attempts, 3 requests per (case, email) per hour, 10 per IP per hour. To be tuned with Trust & Safety.
- **D8 Outcome retry.** Done: re-enqueue every 5 minutes until `decided_at + 24 hours`, then `not_applied` and an admin message.
- **D9 Setting names.** Done as R2. The PRD names are still not in the repository.
- **D10 Register years.** Done: all years, filterable by `year`.

### Spike result for T039 (upload access for parties without an account)

- `UploadsController` requires login for uploads. Secure reads go through `Guardian#can_see_upload?`, which checks `can_see_post?` on a post the upload is attached to. A private-message thread needs topic membership, so a no-account party cannot read an upload through the normal path.
- The fix needs no topic or upload ACL change. It is a dedicated party-download action that checks the signed access cookie (or a signed-in party) and the `DsaAppealEvidence` row for that upload.
- Interim behaviour: an upload is accepted only from the party's own signed-in account. No-account parties add links only. The dedicated download action is not built, so the upload path for no-account parties remains open.

### Decisions made while implementing

- **Case reference is assigned on every recorded statement**, regardless of `dsa_appeals_enabled`, because FR-001 says every statement gets a reference. Appeals being off only changes the messages and the UI.
- **Statement columns added beyond the data model:** `decided_by_id` (FR-030, the decision maker is the user who performed the action, not reviewable history) and `content_snapshot` (US1-2, the cooked content at decision time). Both are in `data-model.md`.
- **Decision type** is derived from the statement payload (`DsaStatementOfRecord.decision_type_for`). Account decisions take precedence over content decisions in a combined action.
- **Backfill SQL** repeats the counter logic instead of calling `Dsa::Appeal::CaseReference`, because migrations must not call application code. It sets `decision_type` and `appealable_until` only where a decision type can be derived. Rows without a derivable type are not appealable (FR-046).
- **Message and statement agree on the case reference.** Messages are built before the statement exists, so the reference is reserved inside `Dsa::AppealInstructions.within_decision` and the statement takes the same number. Only statement-recording actions open that scope.
- **Routing** (`Dsa::Appeal::Route`) falls back in this order: category groups (when category routing is on and the category has moderation groups), then the appeals group, then admins. A team with no eligible member other than the decision maker falls through to the next team (FR-030).
- **Decision maker cannot claim or decide** an appeal (FR-030). Claiming a thread is refused in `ReviewableClaimedTopicsController#create`. Deciding and reassigning are refused by the Guardian and the services.
- **Outcome message** to the thread is a system post, which reaches participants through the normal private-message notification path (T060). Parties without an account get the outcome email from `DsaAppealMailer` (T061).
- **Modify on a suspension or silence** updates `suspended_till` or `silenced_till` directly, because no end-date API exists. Overturn of an ended suspension records the outcome only.
- **Suspended members in appeal mode:** the auth provider admits an eligible suspended user (`Dsa::AppealMode.eligible?`). `with_authenticated_session` still refuses suspended identities, so session-derived credential operations are unchanged (F12). A restriction concern confines the session to the allowlist (FR-020).
- **Register and CSV** take an optional `outcome` as well as `year`, so SC-009 holds for every outcome. The register is cached through `discourse_expires_in` for 10 minutes.
- **Status codes:** a decision maker and an invalid outcome currently return 403 through the existing `InvalidAction` path. Direct service calls return 422. The contract's 422 for an invalid outcome on the reviewable action is not yet matched; see open items.

### Open items after implementation

1. **Setting names (R2, open item 1):** unchanged. Confirm against PRD section 11 before any migration ships.
2. **Notice triage scope (R5, open item 2, T076):** release gate, not verified. `ReviewableDsaNotice` must not be released until Trust & Safety confirms.
3. **Viewable query (R6, open item 3, T031, T103, T120):** a flatness spec was added. A baseline comparison and `EXPLAIN` on realistic data are not run. Index use on `dsa_appeals(routed_group_id, status)` is unverified.
4. **Upload access (R10, open item 4, T039):** see the spike result. The no-account upload path is not built.
5. **Deleted-account retention and the Article 21 link list (open item 5):** `Dsa::Article21Links` is an empty list. Trust & Safety must supply the entries.
6. **Verification limits (R9, open item 6):** D7 values, to be tuned.
7. **Full test run and lint (T117, T118):** Ruby, Postgres, Redis and node dependencies were not available, so no spec, lint or quickstart scenario was run. Syntax was checked by reading only.
