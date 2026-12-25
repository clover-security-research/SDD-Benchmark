# Research: Moderation Appeals

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

This file records the technical decisions taken for the plan. Nobody was available to answer questions, so every choice below was made from the existing code and is open to change. Items marked **Verify** are facts the code search did not settle; each has a fallback so implementation is not blocked.

## Existing code this feature builds on

| Area | Where it lives today | How appeals use it |
|---|---|---|
| Statement of reasons | `app/models/dsa_statement_of_record.rb`, `DsaStatementOfRecord.record!`, written from `Reviewable#perform` (`app/models/reviewable.rb`, ~line 478) when `dsa_reporting_enabled` | Decision record. Gets the case reference and the appeal deadline. |
| Per-action statement attributes | `Reviewable#dsa_statement_attributes` overridden in `reviewable_flagged_post.rb`, `reviewable_queued_post.rb`, `reviewable_post.rb`, `reviewable_user.rb` | Decision type and content facts. A new "no action" path is added here for notice closures. |
| Classification | `DsaStatementOfRecord::Classify`, `status: pending/ready` | Only `ready` statements are appealable (see D1). |
| Notice intake | `Dsa::SubmitNotice`, `Dsa::Notice` (`dsa_notices` table, PM to `dsa_notice_group`) | Notice submitters are parties. |
| Email verification | `Dsa::NoticeVerification` (Redis, 30 min, 6-digit code), `Dsa::RequestNoticeVerification`, `Dsa::VerifyNoticeEmail`, `Jobs::DsaNoticeVerification`, `DsaNoticeMailer.verification` | Reused unchanged for appeal sign-in and join (FR-009, FR-011). |
| Rate limiting | `Dsa::NoticeRateLimiter` | Reused for verification requests (spec: "no new limits"). |
| Appeal wording in messages | `Dsa::AppealInstructions.message_options` (mailbox line, `system_messages.moderation_appeal_instructions`), called from `post.rb`, `post_destroyer.rb`, `user_silencer.rb`, `user_notifications.rb`, `reviewable_queued_post.rb`, `reviewable_moderation_actions.rb` | The single switch point for FR-003 and FR-047. |
| Sign-in refusal for suspended users | `SessionController#login_error_check` and `#failed_to_login` (`app/controllers/session_controller.rb` ~943, ~1551); `Auth::Result` (`lib/auth/result.rb` ~156); `Auth::DefaultCurrentUserProvider` (`lib/auth/default_current_user_provider.rb` ~87, 216, 253, 262, 363); `CurrentUser` (`lib/current_user.rb` ~88) | Appeal mode changes these checks (D7). |
| Moderation effects | `UserSuspender.unsuspend` (`app/services/user_suspender.rb` ~28), `UserSilencer.silence/unsilence` (`app/services/user_silencer.rb`), `PostDestroyer` (recover), `Post#hide!` / unhide | Outcome application (D9). |
| Review queue | `Reviewable` STI (`Reviewable.types`, `Reviewable.sti_names`), `Reviewable.viewable_by` (`app/models/reviewable.rb` ~580), `ReviewablesController`, `frontend/discourse/app/components/reviewable/*.gjs` | Appeals appear as a new reviewable type (D2). |
| Category routing | `CategoryModerationGroup`, `SiteSetting.enable_category_group_moderation` (`config/site_settings.yml` ~1332) | Routing rule FR-027 (D3). |
| Staff action log | `StaffActionLogger`, `UserHistory` `custom_staff` with `custom_type` (`app/models/user_history.rb` ~86, ~453) | `appeal_decided`, `appeal_outcome_applied`, `appeal_reassigned` (D10). |
| Locale | `set_locale_from_accept_language_header` site setting (`config/site_settings.yml` ~2038) | Browser-language interface text (FR-049). |
| Link previews | `Oneboxer` (uses `FinalDestination` for outbound fetches) | External link previews (FR-018). |
| Admin dashboard/export | Admin routes and `d-table` / `DPageHeader` pattern (see discourse-admin-ui skill) | Dashboard and CSV export (FR-040, FR-041). |

## Decisions

### D1. Case reference and decision record

- **Decision**: Add a `case_reference` column (unique, string) to `dsa_statement_of_records`. Assign it when the statement row is created in `DsaStatementOfRecord.record!`, using a counter table `dsa_case_reference_counters (year PK, last_number)` and `INSERT ... ON CONFLICT (year) DO UPDATE SET last_number = last_number + 1 RETURNING last_number`, inside the same transaction. Format `DSA-%{year}-%{number padded to 6}`. Raise (and roll back the decision) if the number would exceed 999999.
- Also add `affected_user_id` (the account the decision concerns, from `reviewable.target_created_by_id` when present) and `performed_by_id` (the moderator who took the action; `nil` for automated or system decisions). Both are needed for FR-028 and for "every decision about them" (User Story 1).
- A decision is **appealable** only when its statement is `ready` (classified, so it has a community rule) and it was recorded inside the window (D5). A `pending` statement still gets a reference (FR-001 says the reference is assigned when the decision is recorded), but it is not appealable.
- **Rationale**: One counter row per year gives gap-free, per-year numbering that is safe under concurrency. It needs no DDL per year, unlike per-year Postgres sequences.
- **Alternatives considered**: Per-year Postgres sequences (needs pre-created objects, fragile across years). Deriving the number from `id` (not per year, not sequential by year). Assigning the reference only on classification (violates FR-001 timing).

### D2. Appeal case as a reviewable type

- **Decision**: One `dsa_appeal_cases` row per appealed decision (unique on `statement_of_record_id`). Each case has one `ReviewableAppeal` (STI subclass of `Reviewable`) whose polymorphic `target` is the `DsaAppealCase`. The reviewable carries the queue item, reviewable notes, history, scores and the existing action framework (`Reviewable#perform`, `actions_for`). `ReviewableAppeal#dsa_statement_attributes` returns `nil`, so decisions on appeals do not create new statements.
- Register `ReviewableAppeal` in `Reviewable.types`. Override `target_post`/`can_review_target?` for non-post targets.
- **Rationale**: The queue, claims, notes, action buttons, filters and history already exist. A separate queue would duplicate them (FR-026 asks for an Appeals tab inside the review queue).
- **Alternatives considered**: A standalone admin queue (duplicates the review UI and the notes/history behaviour). Storing the appeal as a `ReviewableFlaggedPost` (wrong target and wrong lifecycle).
- **Verify**: `Reviewable` `target` is declared as a polymorphic association that accepts a non-`Post` class without special casing in the preloads of `viewable_by`. If not, the preload list needs a branch for `DsaAppealCase`.

### D3. Routing and visibility

- **Decision**: `dsa_appeal_cases.routed_to` is an enum `category_team | appeals_team`, plus `routed_category_id`. At filing time (FR-027): if `SiteSetting.enable_category_group_moderation` is on and the decision's category has moderation groups, route to `category_team`; otherwise `appeals_team`. Admins can decide any case.
- Extend `Reviewable.viewable_by` with a `ReviewableAppeal`-specific clause: visible to the appeals group members when `routed_to = appeals_team`, and to members of the category moderation groups when `routed_to = category_team`. Existing moderator and category clauses are left as they are.
- Add `dsa_appeals_group` (group setting, default `1`, same default as `dsa_notice_group`).
- **Rationale**: Reuses the existing category-group mechanism; the appeals team is a single configurable group.
- **Alternatives considered**: Storing a `reviewable_by_group_id` (that column is currently ignored in `Reviewable` and was dropped, so re-enabling it is a larger change).

### D4. Conflict of interest and assignment

- **Decision**: When a case is filed, select an assignee: the first member of the routed team (ordered by user id) who is not `performed_by_id` of the decision. If none, assign to the appeals group; if the appeals group has no available member, leave unassigned and notify admins (Edge Cases). Store `assigned_to_id` on the case. Reassignment (FR-037) writes `appeal_reassigned` to the staff log and a case event.
- Reviewers who are the decision-maker get no decision actions on that case (FR-028). Enforced in `ReviewableAppeal#actions_for` and again in the service that performs the decision (server-side check, not UI only).
- **Verify**: Whether the Reviewable claim mechanism can be reused for `assigned_to_id`. If not, `assigned_to_id` stays a case column, which is the plan.

### D5. Appeal window and eligibility

- **Decision**: `dsa_appeal_window_days` integer site setting, default `180`, `min: 180`. A decision is appealable while `statement.created_at + window > now` and no case exists for it. "Restriction ended" does not affect eligibility (FR-004).
- **Rationale**: Matches FR-004 and keeps the setting's floor enforced by the setting system, not by code.

### D6. Parties, verification and access

- **Parties**: `dsa_appeal_parties` with role `affected_member | notice_submitter | representative`. Account parties are keyed by `user_id`. Non-account parties (email-verified visitors) are keyed by a lowercase email. Notice submitters are matched to `dsa_notices.email` for notices linked to the decision (see open item O1).
- **Verification**: Reuse `Dsa::NoticeVerification` and `Jobs::DsaNoticeVerification` (the same 6-digit code, 30-minute token, rate limiting). Extend `create` with optional `purpose` and `case_reference` keys stored alongside `email` and `code`, and have `consume` return them. Notice flows pass neither key and behave as before. For "open case", the code is sent only when the email is a party. For "join", it is sent for any email. The HTTP response is identical in both paths and for unknown references (FR-014, no enumeration).
- **Access grant**: `dsa_appeal_access_grants (token_digest, case_id, email, verified_at, expires_at)`. The token is random, stored only as a SHA-256 digest, and sent in an `HttpOnly`, `Secure`, `SameSite=Lax` cookie scoped to the appeal path. `expires_at = verified_at + 30 days` (FR-010). Expired grants are ignored on read; a daily cleanup deletes them.
- **Rationale**: Reusing the notice verification keeps one verification behaviour across the product (FR-009). A DB-backed grant survives restarts and is auditable, which Redis with TTL would not guarantee.
- **Alternatives considered**: Redis-only grants (risk of eviction losing access before the 30 days). A new sign-in method (spec excludes it).

### D7. Suspended members and appeal mode

- **Decision**: Appeal mode is **derived**, not stored. `Dsa::AppealMode.eligible?(user)` = appeals enabled, `user.suspended?`, and the user has an open case or an appealable decision (D5). `Dsa::AppealMode.active?(user)` = eligible and the user is signed in. It ends automatically when the suspension ends, when the last appealable decision passes its window, or at sign-out (FR-024), because each check is computed on the request.
- Changes:
  - `SessionController#login_error_check` and `failed_to_login`: allow sign-in when `Dsa::AppealMode.eligible?`. Otherwise the existing suspension message (FR-025).
  - `Auth::DefaultCurrentUserProvider` and `CurrentUser`: a suspended user in appeal mode is treated as current, and only for appeal surfaces (see next bullet). Other suspended users stay logged out, as now.
  - `ApplicationController`: a `before_action` redirects appeal-mode users to My appeals for HTML and returns 403 for JSON when the controller is not on an allowlist. Allowlist: the appeals controllers, session logout, uploads create, drafts, notifications, and the bootstrap endpoints the client needs (`session/current`, `site`, MessageBus).
  - `CurrentUserSerializer`: `appeal_mode` boolean, included only when the user is suspended (the Fields interface and type test are updated with it).
- **Composer decision**: The spec lists "the composer" as an appeal surface. The composer that creates forum topics and posts is not enabled, because the Guardian still refuses forum posting to suspended users. Appeal explanations and thread replies use a FormKit form on the appeal routes, with the same Markdown rendering. This is the reading recorded in the plan (spec "composer" is read as "the appeal text editor").
- **Verify**: Every sign-in method (password, email link, email code, passkey, OAuth and OIDC via `Auth::Result`) reaches `login_error_check` or `Auth::Result` before a session is created. `lib/auth/managed_authenticator.rb` (~95) is a separate account-linking check and must be reviewed.

### D8. Evidence and cards

- **Decision**: `dsa_appeal_evidence_items` with `kind = upload | external_link | forum_link`, `position`, and a `card` jsonb snapshot for forum links (author username, created_at, category name and id, cooked text, post id, topic id). Limit 10 per case, enforced by the service and by a database check on the count in the service transaction (FR-016). Upload evidence references `uploads` and uses the existing upload size limits.
- A forum link becomes a card only when `guardian.can_see_post?(post)` is true for the party (FR-017). A link to a missing or purged post stays a plain link (Edge Cases).
- External links store the `Oneboxer` preview snapshot at filing (FR-018).
- The card snapshot is written once and never refreshed (FR-020).

### D9. Outcome application and retry

- **Decision**: `Dsa::AppealOutcome::Apply` is a service with one step per decision type, following the table in FR-030. It uses existing services and methods (`UserSuspender.unsuspend`, `UserSilencer.unsilence`, a silence/suspension end-date update for Modify, `PostDestroyer` recover, `Post#unhide!`/`hide!`, reopening the notice's reviewable). Each step is idempotent (checks the current state first).
- A failing apply enqueues `Jobs::DsaAppealOutcomeApply` with `Jobs.enqueue_in` every 5 minutes until `first_attempt_at + 24h`. After that, the case gets `apply_failed_at`, admins are notified, and the case page shows "not yet applied" (FR-032, SC-008). A successful apply shows "Outcome applied".
- Restriction already ended: the outcome is recorded, nothing else changes (Edge Cases). Account deleted: the outcome is recorded only (FR-030).
- Modify validation: the new end date must be after now and before the current end date (FR-030, "new, earlier date").
- **Verify**: `Jobs::UserSuspensionExpired` (scheduled at the original `suspended_till`) must not unsuspend a user early after a Modify. If it does, the job needs a guard.

### D10. Staff log, timeline and events

- **Decision**: Staff log uses `StaffActionLogger` custom entries with `custom_type` set to `appeal_decided`, `appeal_outcome_applied`, `appeal_reassigned` (FR-046). The case timeline is `dsa_appeal_events (case_id, event_type, actor_user_id, party_id, metadata jsonb, created_at)` with types `filed`, `party_joined`, `evidence_added`, `assigned`, `decided`, `applied`, `apply_failed`, `reassigned`. The timeline shows flaggers and moderators to reviewers and admins only (FR-035, FR-036).

### D11. Thread

- **Decision**: A dedicated `dsa_appeal_messages` table, not a Discourse topic or PM. Posts are cooked with `PrettyText` (sanitized). Display names follow FR-034 and FR-035: reviewer messages show the team name (`Moderation team` or the category team name); the affected member shows their username (it is their own account); notice submitters and representatives show their role label only, never their name or email.
- **Rationale**: PMs cannot hold unverified-email participants, and the name rules cannot be expressed with normal post authors without leaking reporter identity.
- **Alternatives considered**: A PM per case (cannot include email-only parties; leaks names through participants and notifications). Reusing `Post` with a system user (loses the per-role display rules).

### D12. Public register, export and dashboard

- **Decision**: Register rows come from `DsaStatementOfRecord` with `case_reference` (so every recorded decision appears, FR-039), left-joined to `dsa_appeal_cases`. Columns: reference, decision date, decision type, community rule ground, appealed flag, outcome, days to decide. No usernames and no content. Public JSON endpoint is anonymous and cached; filters: year and outcome. Admin CSV export and dashboard use the same query.
- Dashboard metrics (FR-041): appeals filed, percentage overturned, median days to decision (`percentile_cont(0.5)`), grouped by decision type.
- Indexes: `dsa_statement_of_records (created_at)`, `dsa_appeal_cases (statement_of_record_id)` unique, `dsa_appeal_cases (decided_at)`.

### D13. Case file

- **Decision**: HTML attachment generated from the decision details, the case history as parties may see it (team names only), and the thread. Served only to parties (signed in or with an access grant). Non-parties get the same 404 response as a missing reference (FR-042, FR-014).

### D14. Language

- **Decision**: Interface text on appeal pages uses the existing `set_locale_from_accept_language_header` behaviour for anonymous visitors and the user's locale for signed-in users. Missing translations fall back to English. User text is never translated (FR-049).

### D15. Frontend structure

- **Decision**: New Ember routes under `/appeals` (My appeals, case page, join, register, case file) and an admin route under `admin.dsa.appeals`. UI built from `ui-kit` primitives and FormKit; BEM styles; sentence-case strings and translatable placeholders. Appeal pages use plain `ajax` calls with typed response shapes, because they are not WarpDrive-backed core models. If a WarpDrive model is introduced later, the discourse-warpdrive-models skill applies.
- **Appeal mode layout**: the application template swaps the header and sidebar for the appeals layout when `currentUser.appeal_mode` is true (FR-023).

### D16. Settings and admin notice

- `dsa_appeals_enabled` (bool, `default: false`, `client: true`, `area: "experimental"`, validator requires `dsa_reporting_enabled`; FR-043).
- `dsa_appeal_window_days` (integer, `default: 180`, `min: 180`).
- `dsa_appeals_group` (group, default `1`).
- `dsa_dispute_settlement_body_links` (objects list, `default: []`; FR-048).
- Admin notice (FR-045): when `dsa_moderation_appeal_email` is set and `dsa_appeals_enabled` is off, show a notice suggesting it be turned on. Added as a problem check in `app/services/admin_notices`.

## Open items to verify during implementation

These are facts the search did not settle. Each has the fallback named above, so none blocks the plan.

- **O1. Notice to reviewable link.** A notice creates a PM (`dsa_notices.post_id`), and the reviewable the moderator acts on is created by the flag path. The code search did not find a column that links a notice to its reviewable or to a decision. **Plan**: add `dsa_notice_id` (nullable) to `dsa_statement_of_records`, set when a "no action" decision is recorded from a notice. Notice submitters are parties only for decisions with this link. If the flag path cannot provide the notice id, the fallback is to add `dsa_notice_id` to the reviewable at notice closure. Check first in `ReviewableFlaggedPost` and `PostActionCreator`.
- **O2. Sign-in methods.** Confirm each sign-in path calls `login_error_check` or `Auth::Result` (D7).
- **O3. Expiry job.** Confirm `Jobs::UserSuspensionExpired` honours the current `suspended_till` (D9).
- **O4. Polymorphic target.** Confirm `Reviewable` accepts `DsaAppealCase` as a target (D2).
- **O5. Forum link resolution.** Find the existing helper that maps a forum URL to a post (used by the onebox and quote code) and reuse it rather than writing a parser.

## Summary of NEEDS CLARIFICATION

The Technical Context in `plan.md` had no unresolved `NEEDS CLARIFICATION` markers after this research. Items O1 to O5 are verification tasks with stated fallbacks, not clarifications for the user.
