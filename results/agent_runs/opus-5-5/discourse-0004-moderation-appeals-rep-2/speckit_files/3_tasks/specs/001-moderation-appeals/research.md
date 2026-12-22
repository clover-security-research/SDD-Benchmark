# Research: Moderation Appeals

**Feature**: `001-moderation-appeals` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

No stakeholder was available. Every open point below was decided by the planner from the spec, the PRD intent recorded in it and the existing code. Each entry uses **Decision / Rationale / Alternatives considered**. Items marked *(planner decision)* resolve something the spec leaves open and should be reviewed during `/speckit-analyze`.

## Existing code this feature builds on (survey)

| Area | Where | Relevant facts |
|---|---|---|
| Statement of reasons | `app/models/dsa_statement_of_record.rb`, `db/migrate/20261009113440_*`, `20261013062937_*` | UUID primary key, `reviewable_id NOT NULL`, `payload` jsonb (DSA transparency-database shape), `status` pending/ready, `classified_by_id`. Recorded in `Reviewable#perform` (`app/models/reviewable.rb` ~l.477) **after** the `perform_*` method, inside the same transaction, from each reviewable's `dsa_statement_attributes`. No actor, target, category or decision type columns. |
| Decision messages | `lib/dsa/appeal_instructions.rb` and its callers: `app/models/post.rb#hide!`, `lib/post_destroyer.rb`, `app/services/user_silencer.rb`, `app/services/user_suspender.rb` (→ `Jobs::CriticalUserEmail` `account_suspended`, rendered in `app/mailers/user_notifications.rb`), `app/models/reviewable_queued_post.rb`, `lib/reviewable_moderation_actions.rb` | Messages are built **during** the `perform_*` call, i.e. before the statement exists. `ModerationNotice.enqueue` and `SystemMessage.create` capture `message_options` at call time; the suspension email recomputes options at send time. |
| Notices | `app/models/dsa/notice.rb`, `app/services/dsa/*`, `app/controllers/dsa_notices_controller.rb`, `app/mailers/dsa_notice_mailer.rb` | A notice is stored with `content_url` and becomes a **group PM** (`notice.post` is the PM post, not the reported content) to `dsa_notice_group`. Reference today is `DSA-<id>`. There is a receipt email but **no outcome email and no close control yet**. |
| Email verification | `app/models/dsa/notice_verification.rb`, `lib/dsa/notice_rate_limiter.rb` | Redis token, 6-digit code, 30 min TTL, 5 attempts per token, per-IP / per-reporter / global limits. |
| Sign-in | `app/controllers/session_controller.rb#login_error_check`, `email_login`, passkeys, `app/controllers/users/omniauth_callbacks_controller.rb`, `lib/auth/default_current_user_provider.rb` | Suspended users are refused at login and `current_user` is forced to `nil` for suspended users on every request; API keys raise `InvalidAccess`. |
| Review queue | `frontend/discourse/app/components/reviewable/nav.gjs`, routes `review.index/topics/settings/show` | Nav is `DNavItem` based – a new tab fits naturally. |
| Category moderation | `CategoryModerationGroup`, `Guardian#is_category_group_moderator?`, `SiteSetting.enable_category_group_moderation` | Category moderators can act on posts in their categories; they cannot suspend/silence. |
| Staff log, reports, CSV, admin notices | `UserHistory.actions` (last value 140), `app/models/concerns/reports/*.rb`, `Jobs::ExportCsvFile` (`*_export` entity methods + `Guardian#can_export_entity?`), `app/services/problem_check/*` + `app/models/problem_check.rb` | Standard extension points. |
| JSON:API Kit | `lib/json_api_kit`, `app/controllers/json_api_kit` (CODEOWNERS: Flink) | Used for the versioned public API only. This feature exposes internal app endpoints; **no Kit change is needed** and none is planned. |

---

## R1. Where the feature lives

- **Decision**: Core, beside the existing DSA code: models under `app/models/dsa/` (`Dsa::` namespace, tables prefixed `dsa_`), services under `app/services/dsa/appeals/`, library code under `lib/dsa/`, controllers `app/controllers/dsa_appeals_*_controller.rb` and `app/controllers/review_appeals_controller.rb`, frontend under `frontend/discourse/app/{routes,templates,components}/dsa-appeals*`.
- **Rationale**: Statements of reasons, notices, verification and review-queue integration are all core; the feature changes core sign-in and decision messages. A plugin would need many new extension points.
- **Alternatives**: New bundled plugin – rejected (would need core hooks into `Reviewable#perform`, sign-in, current-user provider and decision messages anyway).

## R2. What a "decision" is in the data model

- **Decision**: Extend `dsa_statement_of_records` (the decision) with reference, decision type, actor, targets, category at decision time, appeal window, access-code digest and restriction snapshot. Make `reviewable_id` nullable so a "no action" notice closure can be a decision without a reviewable. Store the content concerned in a separate bigint-keyed table `dsa_decision_snapshots`.
- **Rationale**: The spec states the decision *is* the statement of reasons. A separate bigint snapshot table is required because `UploadReference.target_id` is bigint while statements use UUIDs; uploads in the snapshot must be protected from orphan cleanup.
- **Alternatives**: New `dsa_decisions` table 1:1 with statements – rejected, duplicates identity and complicates the register. Putting the snapshot in `payload` – rejected, `payload` is the transparency-database shape and cannot hold upload references.

## R3. Case reference allocation (FR-004, edge cases)

- **Decision**: Table `dsa_reference_counters(year PK, last_number)`. Allocation does `INSERT … ON CONFLICT (year) DO UPDATE SET last_number = last_number + 1 RETURNING last_number` inside the decision transaction. Format `DSA-%04d-%06d` (`%06d` naturally widens to 7 digits past 999,999). Unique index on `reference`. Year is `Time.now.utc.year` at allocation.
- **Rationale**: Gap-free per-year sequence that rolls back with the decision; the row lock serialises concurrent decisions only for the few milliseconds until commit.
- **Alternatives**: PostgreSQL sequence per year – rejected (gaps on rollback, needs DDL every year). `MAX(number)+1` – rejected (races).

## R4. Getting the reference into decision messages

- **Decision**: In `Reviewable#perform`, when appeals are active, open a `Dsa::DecisionContext` (an `ActiveSupport::CurrentAttributes`-style, block-scoped holder) *before* calling `perform_*`. It lazily allocates the reference and a fresh access code the first time a message builder asks for them. `Dsa::AppealInstructions.message_options` returns `{ body_suffix_key: "system_messages.moderation_appeal_link", reference:, appeal_url:, access_code:, appeal_deadline: }` when a context is open and the decision type is appealable, else today's email-line options (unchanged for chat and for actions outside the review queue). After `perform_*`, `DsaStatementOfRecord.record!` consumes the context's reference/code. If no statement is recorded (attributes `nil`), the counter increment is undone in the same transaction (the row is still locked by us, so no other allocation can have happened). `UserSuspender` passes the captured options into the `CriticalUserEmail` job args so the email does not recompute them after the context has closed.
- **Rationale**: Messages are produced inside `perform_*`, before the statement exists; this keeps every existing message path, only changing the options source.
- **Alternatives**: Delay all decision messages until after commit – rejected, touches every moderation path and changes timing users rely on. Send a second "you can appeal" message – rejected, FR-009 says the appeal link *replaces* the email line.

## R5. Decision types and which are appealable *(planner decision)*

- **Decision**: `decision_type` is derived at record time by a new per-reviewable hook `dsa_decision_type(action_id:, attributes:)` with a default mapping from the payload:

  | Payload | Target | `decision_type` | Appealable in v1 |
  |---|---|---|---|
  | `DECISION_VISIBILITY_CONTENT_DISABLED` | `Post` (flagged/AI post) | `post_hidden` | yes |
  | `DECISION_VISIBILITY_CONTENT_REMOVED` + text | `Post` | `post_removed` | yes |
  | `DECISION_VISIBILITY_CONTENT_DISABLED` | queued post (`ReviewableQueuedPost` reject) | `post_rejected` | yes – Overturn records the outcome and tells the member they may post again; no Modify |
  | `DECISION_PROVISION_PARTIAL_SUSPENSION` | user | `silenced` | yes |
  | `DECISION_ACCOUNT_SUSPENDED` | user | `suspended` | yes |
  | `DECISION_ACCOUNT_TERMINATED` | user | `account_deleted` | yes |
  | notice closed with No action | resolved post / URL | `no_action` | yes |
  | chat reviewables (`Chat::ReviewableMessage`, AI chat message) | chat message | `chat_message` | no (spec) |
  | edit (`agree_and_edit`), avatar removal, post-voting comments, AI tool actions, anything else | – | `other` | no |
- **Rationale**: The spec's decision-type list covers posts and accounts; edits and avatar removals have no safe automatic "undo" and are rare. Queued-post rejection is common and is a "content removed" decision for the member, so it must be appealable (DSA Art. 20), but it has no published post to restore. `other` decisions still get a reference and register row (SC-001, FR-051) and keep the appeal-email line, exactly like chat.
- **Alternatives**: Make `other` appealable with manual-only outcomes – deferred to a later version; keeps v1 outcome table exhaustive.

## R6. Case access code and links (FR-011, FR-016)

- **Decision**: Each decision has one case access code: 10 random characters from Crockford base32 shown as `XXXXX-XXXXX` (50 bits). Only an HMAC-SHA256 digest (keyed with `Rails.application.secret_key_base`) is stored. The plaintext exists only while messages are being built (decision messages, notice outcome emails) and when the affected member or a reviewer rotates it (shown once in the response). Appeal link: `/appeals/<reference>?code=<code>`. Join attempts are rate-limited per IP and per reference (10/hour) in addition to email verification limits.
- **Rationale**: Reference is public (register) and sequential, so a separate secret is required; storing only a digest means a DB leak does not open cases.
- **Alternatives**: Per-party codes – rejected, the spec wants a single forwardable code that the party (or a reviewer) rotates. Storing the code encrypted for re-display – rejected, unnecessary for signed-in members who never need it.

## R7. Email verification for accountless parties (FR-012)

- **Decision**: Generalise `Dsa::NoticeVerification` into `Dsa::EmailVerification` with a `purpose:` namespace (`notice`, `appeal:<statement_id>`); keep `Dsa::NoticeVerification` as a thin wrapper so notice code is unchanged. Add `Dsa::AppealRateLimiter` mirroring `Dsa::NoticeRateLimiter` (per email, per IP, site-wide; per-party limits for filing/replying). The verification mail reuses `DsaNoticeMailer#verification` with an appeals template variant.
- **Rationale**: Same rules as the existing notice flow (FR-012 says "consistent with").
- **Alternatives**: `EmailToken` – rejected, it is tied to `User`.

## R8. Party access after verification (FR-014)

- **Decision**: `dsa_appeal_access_grants` rows (party, SHA-256 token digest, `expires_at = now + 30 days`, `revoked_at`). The browser holds an encrypted, `httponly`, `SameSite=Lax` cookie `_dsa_appeal_access` containing a small map `{statement_id => raw_token}` (bounded to 20 entries, oldest dropped). Each request re-validates against the DB, so removal/rotation takes effect immediately.
- **Rationale**: Grants are scoped to one case and one party; DB check gives immediate revocation (FR-014, FR-016).
- **Alternatives**: Signed self-contained cookie – rejected, cannot be revoked immediately.

## R9. Party identity matching (FR-013)

- **Decision**: On verification, role is decided in order: email equals a notice email on the decision → `notice_submitter`; email equals the affected user's current email, or HMAC matches `affected_email_hmac` stored at decision time (deleted accounts) → `affected_member`; otherwise `representative`. A signed-in user who is the decision's `target_user_id` is the affected member without a code.
- **Rationale**: Implements FR-013 without keeping plaintext emails of deleted accounts.

## R10. Case thread: dedicated model, not a PM topic *(key design decision)*

- **Decision**: Case thread messages are stored in `dsa_appeal_messages` (raw + cooked via `PrettyText.cook` with the post sanitiser, uploads tracked by `UploadReference` targeting the message). Rendered with dedicated serializers that emit only role labels for authors. The editor is the standard `DEditor` via the FormKit `composer` control (same Markdown toolbar, previews, emoji and upload button as the composer); drafts use the existing `Draft` model with key `dsa-appeal-<reference>` for signed-in users and `localStorage` for accountless and appeal-mode parties.
- **Rationale**: A PM topic would leak reviewer and reporter identities through dozens of existing surfaces (post stream, participants, user cards, topic details, MessageBus payloads, notifications, emails, edit history, search, user activity, badges, summaries, mentions, bookmarks) – FR-017/FR-021/SC-006 would require patching all of them, and accountless parties have no user to put into a PM. A dedicated model is invisible to all those surfaces by construction; mentions are not processed, so they cannot notify anyone (edge case "Mentions").
- **Alternatives**: Group PM with serializer patches – rejected (unbounded leak surface). Chat channel – rejected (no accountless access, same identity problem).

## R11. Uploads in cases (FR-024)

- **Decision**: New endpoint `POST /appeals/:reference/uploads` uses `UploadCreator` with the site's size/extension rules (`authorized_extensions`, `max_attachment_size_kb`, `max_image_size_kb`), `for_private_message: true` semantics (marked secure when `secure_uploads` is on), owned by the party's user or `Discourse.system_user` for accountless parties. Trust-level limits are not consulted (edge case). Uploads are attached to messages via `UploadReference`. When secure uploads are on, `Guardian#can_see_upload?` is extended so uploads referenced only by appeal messages/snapshots are served only to people with case access; otherwise they behave like PM attachments today (unguessable SHA URL).
- **Rationale**: Reuses upload validation; matches existing privacy model for PM attachments.
- **Alternatives**: Separate storage – rejected, duplicates FileStore logic.

## R12. Appeal mode for suspended members (FR-029–FR-032) *(key design decision)*

- **Decision**: Appeal mode is a **separate, restricted session**, not a normal login. When sign-in would fail only because the user is suspended and `Dsa::AppealMode.eligible?(user)` (appeals active, and an open case or in-window appealable decision targeting the user), the sign-in endpoints call `Dsa::AppealMode::StartSession` *after* all other checks (password/passkey/OAuth/email-code verification, 2FA, `active`, approval, IP/email screening) instead of `failed_to_login`. It creates a `dsa_appeal_sessions` row and sets the encrypted, `httponly` cookie `_dsa_appeal_session`. The normal auth cookie is **not** issued, so `current_user` stays `nil` everywhere, `Guardian` is anonymous for all existing endpoints, API keys/user API keys never see it, and no staff/reviewer power can exist (FR-031).
  - Server enforcement: `ApplicationController` `before_action :enforce_dsa_appeal_mode` – when a valid appeal session cookie is present, every controller/action not in an explicit allow-list (`Dsa::AppealMode::ALLOWED_ENDPOINTS`: appeals controllers for own cases, appeal uploads, own appeal notifications, sign-out, `/srv/status`, assets, `about.json`/`site.json` boot data, locales) returns 403 for XHR/JSON and redirects HTML to `/my-appeals`. MessageBus is not needed (polling, see R14).
  - Appeals controllers resolve the actor as `Dsa::AppealActor` (signed-in user, appeal-session user, or access-grant party) and authorise through `Dsa::AppealGuardian`.
  - Session ends: each request re-checks `user.suspended?` and eligibility; if the suspension ended the cookie is cleared and the client reloads into the normal login prompt (no automatic full login – the user signs in normally; this is the "next page load" in FR-032). Sign-out deletes the row and cookie.
  - Frontend: preloaded `dsaAppealMode` boot data; `dsa-appeal-mode` service switches the application template to the appeals layout (no header/sidebar) and the application route redirects every transition outside `appeals.*` to `appeals.mine`.
- **Rationale**: Making the suspended member a real `current_user` (PRD) would require auditing every endpoint, guardian check, API key path and MessageBus subscription to keep the suspension meaningful (Deviation 5). A separate session that the rest of the app ignores is secure by default; SC-007 is then provable by a request spec over the route table.
- **Alternatives**: Real session + middleware deny-list – rejected (fail-open on new endpoints). Real session + `Guardian` flag – rejected (hundreds of checks).

## R13. Routing and independence (FR-033–FR-036, FR-043)

- **Decision**: `Dsa::Appeals::Routing` returns ordered candidate groups: post-level types (`post_hidden`, `post_removed`, `post_rejected`, `no_action`) whose `category_id` (recorded at decision time) has `CategoryModerationGroup`s, when `enable_category_group_moderation` and `dsa_appeals_category_moderators` are on → those groups; then `dsa_appeals_group`; then admins. `Dsa::Appeals::Eligibility.ineligible_user_ids(decision)` = statement `performed_by_id` ∪ `classified_by_id` ∪ users in `reviewable_histories` that transitioned/performed on the reviewable ∪ `user_histories.acting_user_id` with that `reviewable_id` ∪ `reviewable_scores.user_id` (flaggers) ∪ notice closers ∪ users whose email matches a notice ∪ party user ids. Routing picks the first group with at least one eligible human member (non-suspended). Auto-assignment is **not** done; the case is routed to the team and eligible members pick it up (status `open` → `under_review`). Reassignment by admins/appeals-group members accepts only eligible users of routed or fallback teams.
- **Rationale**: FR-035 exclusions computed from recorded facts; routing by category at decision time (FR-033).
- **Alternatives**: Round-robin auto-assign – rejected for v1 (not required by spec; reviewers pick up).

## R14. Real-time updates and notifications (FR-021, FR-042, FR-045)

- **Decision**: MessageBus channel `/dsa-appeals/<statement_id>` published with `user_ids:` = signed-in parties + reviewers with access, payload `{ type: "message"|"status", id }` only; clients re-fetch via authorised endpoints, so no content or identity travels over MessageBus. Accountless and appeal-mode clients poll the case endpoint every 30 s while the page is visible. New `Notification.types[:dsa_appeal]` (next free value) with `data: { reference, kind, team_label }` for account holders (affected member, signed-in submitters/representatives, reviewers). Accountless parties: `Jobs::DsaAppealReplyDigest` (scheduled every 10 min, at most one email per party per case per hour, FR-045) with a signed unsubscribe link (`reply_emails_enabled = false`); outcome emails are always sent.
- **Rationale**: Minimal-payload pattern avoids leaking through MessageBus; avoids MessageBus for sessions without `current_user`.

## R15. Anonymising staff (FR-021, FR-022)

- **Decision**: Single presenter `Dsa::Appeals::AuthorPresenter` decides labels: team authors → `"The <site> moderation team"` or `"<Category> moderation team"` (when routed to a category team); parties other than the affected member → role label; the affected member → their username/avatar (allowed). All party-facing serializers (`DsaAppealCaseSerializer`, `DsaAppealMessageSerializer`, `DsaAppealEventPartySerializer`), notifications, emails and the case file go through it. Party-facing serializers never include `user_id`, timestamps of edits or reviewer avatars. Reviewer-facing serializers (`ReviewDsaAppeal*`) include identities.
- **Rationale**: One choke point, testable with a "no reviewer identifier in any party response" spec (SC-006).

## R16. Evidence cards (FR-025–FR-028)

- **Decision**: `Dsa::Appeals::CaptureEvidence` parses cooked HTML links; local links (relative or `Discourse.current_hostname`, resolved with `Discourse.route_for` → `/t/:slug/:topic_id(/:post_number)` or `/p/:id`) become `forum_post` evidence; topic links resolve to post 1. Visibility check uses the submitter's guardian: signed-in party → `Guardian.new(user).can_see_post?` (appeal-mode member: same user guardian, read-only check); accountless → anonymous guardian; plus explicit allowance for the decision's content concerned when FR-019 entitles the party, and for the affected member's own posts. Visible → snapshot `{author_username, author_name, created_at, category_name, topic_title, cooked}` captured now; otherwise `available: false`, no snapshot, and the raw URL is exposed only to reviewers. External links render through the normal cooked onebox/link preview. Limit 10 evidence items (uploads + links) per submission, validated in the service contract.
- **Rationale**: Deviation 3 in the spec.

## R17. Applying outcomes (FR-039–FR-041)

- **Decision**: `Dsa::Appeals::Decide` (service) records the outcome, writes `appeal_decided` to the staff log and enqueues `Jobs::DsaApplyAppealOutcome`. The job runs `Dsa::Appeals::ApplyOutcome`, which acts as `Discourse.system_user` but checks scope against the decision's `restriction_snapshot`:
  - suspension: only unsuspend/shorten if `user.suspended_at` equals the snapshot's `suspended_at` (same suspension), using `UserSuspender`-equivalent unsuspend path (`StaffActionLogger#log_user_unsuspend` with context) or updating `suspended_till` and rescheduling `user_suspension_expired`;
  - silence: same with `silenced_till` / the silence `UserHistory` id;
  - post hidden: `post.unhide!` only if still hidden and `hidden_at` matches;
  - post removed: `PostDestroyer#recover` only if `deleted_at` matches; Modify = recover then `post.hide!` with message suppressed;
  - account deleted / post rejected: record only; party notified they may register/post again;
  - no action: create/reopen a `ReviewableFlaggedPost` for the resolved post via `Reviewable.needs_review!` scored by system as illegal-content, add a note linking the case; if the notice URL did not resolve to a post, reopen the notice PM with a system note.
  Results are stored as `outcome_report` (applied / skipped with reason). `appeal_outcome_applied` is logged with the deciding reviewer as the authority. Failures raise for Sidekiq retry; `Jobs::DsaRetryAppealOutcomes` (scheduled every 15 min) re-enqueues pending ones and, 24 h after `decided_at`, marks `outcome_state = failed` and alerts the appeals group by system PM (reference only, no party data).
- **Rationale**: FR-040 edge cases; the system applies on recorded authority so it works after the original moderator leaves.
- **Authority check (FR-038)** at decide time: post-level → `guardian.can_review_topic?(topic)` / category moderator of the recorded category or staff; account-level → `guardian.can_suspend?(user)` / `can_silence_user?(user)` (i.e. staff with site-wide authority).

## R18. Notice "No action" (FR-006, Story 5)

- **Decision**: Add `closed_at`, `closed_by_id`, `outcome`, `statement_of_record_id`, `resolved_post_id` to `dsa_notices`. The notice PM topic shows a **No action** button (members of `dsa_notice_group` and staff) via `TopicViewSerializer#dsa_notice`. The modal (FormKit) asks for a community rule/category classification (reusing the DSA classification UI data) and lists other open notices that resolve to the same post (all selected by default). `Dsa::CloseNoticeWithNoAction` records a `no_action` decision (reviewable-less statement), links all selected notices, closes the PM and sends `DsaNoticeMailer#outcome` (new) to each submitter with reference, deadline and the appeal link + code. "Content concerned" = the post resolved from `content_url` (snapshot taken), else the URL itself.
- **Rationale**: Spec FR-006 and Story 5 #5; the "notice outcome email" referenced in FR-009 does not exist yet, so it is introduced here.

## R19. Appeal window (FR-008)

- **Decision**: Store `appeal_window_days` on the decision at record time. Effective deadline = `created_at + max(stored, current setting)` days, end of that UTC day. Lowering the setting never shortens; raising extends open windows. Setting validated `min: 180`.

## R20. Transparency outputs (FR-051–FR-053)

- **Decision**: `Dsa::Appeals::RegisterQuery` (single SQL source) feeds the public register (`GET /appeals/register.json`, paginated 50/page, filters `year`, `outcome`), the CSV export (`Jobs::ExportCsvFile#dsa_appeals_register_export`, admin-only via `Guardian#can_export_entity?`) and the dashboard report `Reports::DsaAppeals` (`app/models/concerns/reports/dsa_appeals.rb`, moderation dashboard; filed, % overturned, median days to decision per decision type). Days to decision = whole days between `filed_at` and `decided_at`. Register is anonymous-readable, cached for 5 min (`Discourse.cache`), and contains no user, content or link fields.
- **`login_required` sites** *(planner decision)*: the register, the Appeals entry page, the join/verification endpoints and case pages for access-grant parties skip `redirect_to_login_if_required` (as `DsaNoticesController` already does), because accountless notice submitters and representatives must be able to reach them and the register is a legal transparency page. They expose nothing beyond what their own access rules allow.

## R21. Case file (FR-048)

- **Decision**: `GET /appeals/:reference/case-file` returns a self-contained, print-friendly HTML document (`Content-Disposition: attachment; filename="DSA-YYYY-NNNNNN.html"`), rendered from the same party-facing serializers (Decision panel, party-facing events, thread) through an ERB template with only sanitised cooked HTML. Users print to PDF from the browser if they need a PDF.
- **Rationale**: Reuses party-facing presenters (no reviewer timeline data can leak). No PDF dependency in core.
- **Alternatives**: Server PDF rendering – rejected (new dependency, no existing pattern). JSON – rejected, not human-readable.

## R22. Backfill (FR-005)

- **Decision**: Schema migration adds columns; a **post-deploy migration** (pure SQL) assigns references to existing statements ordered by `created_at, id` per UTC year with `ROW_NUMBER()`, derives `decision_type` from `payload`, fills `target_user_id`/`target_post_id`/`category_id` from `reviewables`, `performed_by_id` from the latest `reviewable_histories` transition, sets `appeal_window_days = 180`, and seeds `dsa_reference_counters`. Content snapshots for backfilled in-window post decisions are captured by a one-off `Jobs::DsaBackfillDecisionSnapshots` (marked `source: backfill`, best effort from the current post). Backfilled decisions have no access code until the affected member rotates one; members reach them through My appeals.

## R23. Locale for accountless parties (FR-046)

- **Decision**: Store `locale` on the party from `HttpLanguageParser.parse(request.env["HTTP_ACCEPT_LANGUAGE"])` (restricted to `I18n.available_locales`, falling back to `SiteSetting.default_locale`) at verification; appeals controllers serving accountless/appeal-mode requests use the request's header locale regardless of `set_locale_from_accept_language_header`; emails use the stored party locale.

## R24. Site settings (FR-001–FR-003)

- **Decision**: Add to `config/site_settings.yml` next to the DSA settings (area `experimental`): `dsa_appeals_enabled` (bool, default false, client), `dsa_appeals_group` (group, default `"2"` = moderators), `dsa_appeals_category_moderators` (bool, default true), `dsa_appeal_window_days` (integer, default 180, min 180), `dsa_appeals_register_enabled` (bool, default true, client), `dsa_out_of_court_dispute_bodies` (objects: `name` string ≤200 required, `url` string required). `Dsa::Appeals.enabled?` = `dsa_reporting_enabled && dsa_appeals_enabled`. Admin notice: `ProblemCheck::DsaAppealsDisabled` (appeal email set, appeals off). Follow `.skills/discourse-site-settings`.

## R25. Frontend data handling

- **Decision**: Routes load JSON with `ajax` into tracked POJOs/classes local to the feature; no WarpDrive models in v1. Business-logic files are `.gjs`/`.js`; any new shared primitive (none expected) would go in `ui-kit`. Forms use FormKit; lists use `d-table`-style ui-kit primitives where available; CSS in `frontend/discourse/app/static/...`/`app/assets/stylesheets/common/dsa-appeals.scss` with BEM block `dsa-appeal`.
- **Rationale**: Data is page-scoped and permission-shaped per actor; a cached store would risk serving reviewer data to party views.

## R26. Testing strategy

- **Decision**: RSpec model/service/job/request specs per component; a **route-table request spec** for appeal mode (every route × appeal-session cookie → only allow-listed succeed; SC-007); an **identity-leak spec** that renders every party-facing response/email/case file for a case decided by a named reviewer and asserts the reviewer's username, name, id, avatar and the flagger's identity are absent (SC-006); system specs with page objects for Stories 1–6; QUnit component tests for decision panel, evidence card, thread and appeal-mode layout. Follow `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.
