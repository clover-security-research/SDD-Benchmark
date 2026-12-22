# Research: Moderation Appeals

**Feature**: `001-moderation-appeals` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions while planning, so every open point below was settled by an informed decision. Each entry has a Decision, a Rationale and the Alternatives considered. The facts about existing code come from reading the repository at commit `b69b9c02e63`.

## Existing building blocks (baseline)

| Concern | Existing code | What it gives us |
|---|---|---|
| Decisions | `DsaStatementOfRecord` (`app/models/dsa_statement_of_record.rb`), recorded only in `Reviewable#perform` (`app/models/reviewable.rb:492`) inside the perform transaction, from per-type `dsa_statement_attributes` | One row per moderation decision with a DSA payload (`decision_visibility`, `decision_account`, `decision_provision`, `end_date_*`, facts, category, ground). UUID primary key, `reviewable_id NOT NULL`. |
| Notices | `Dsa::Notice` (`app/models/dsa/notice.rb`), notice PM to `dsa_notice_group`, `Dsa::SubmitNotice`, `Dsa::RequestNoticeVerification`, `Dsa::VerifyNoticeEmail`, `Dsa::NoticeVerification` (Redis, 6-digit code, 30 min, 5 attempts per token), `Dsa::NoticeRateLimiter` | Email verification and rate limiting to reuse for accountless parties. Notice reference is `DSA-<id>`. |
| Appeal line | `Dsa::AppealInstructions.message_options` called from `Post#hide!` (post.rb:775), `PostDestroyer` (498), `ReviewableModerationActions.message_options`, `UserSilencer` (49), `ReviewableQueuedPost` (221) and `UserNotifications` (77, 196, 212, 225). Suffix applied by `SystemMessage` (lib/system_message.rb:49) and `Email::MessageBuilder` (223). | A single seam that every decision message already goes through. |
| Category teams | `CategoryModerationGroup`, `Category#moderating_group_ids`, `enable_category_group_moderation`, `Reviewable.viewable_by` (reviewable.rb:580) | Routing targets and the visibility pattern for the Appeals tab. |
| Suspended sign-in | `SessionController#login_error_check` (942) → `failed_to_login` for password, passkey, email login, login codes, SSO; `Users::OmniauthCallbacksController#pre_activation_blocked_message` (363); `Auth::DefaultCurrentUserProvider#current_user` sets `current_user = nil` for suspended users (line 262) | The exact choke points for appeal mode. Suspension does not revoke auth tokens; it only blanks `current_user`. |
| Staff actions | `UserSuspender.unsuspend`, `UserSilencer.unsilence`, `Post#unhide!`, `PostDestroyer#recover`, `User::Suspend`/`User::Silence`, `StaffActionLogger`, `UserHistory.actions` (last id 140) | The actions outcomes must reuse, and the staff log. |
| Review UI | `frontend/discourse/app/routes/app-route-map.js:193` (`review` resource), `components/reviewable/nav.gjs` (tabs + `review-nav-items` outlet) | Where the Appeals tab and routes go. |
| Reports / notices / exports | `app/models/concerns/reports/*.rb`, `admin-reports.gjs` moderation list, `ProblemCheck` + `CORE_PROBLEM_CHECKS`, `Jobs::ExportCsvFile` + `Guardian#can_export_entity?` | Dashboard figures, admin notices, CSV export. |
| Verification UI | `frontend/discourse/app/components/dsa-notice-form.gjs` (FormKit + `DOtp`) | Pattern for the join/verify UI. |

## R1. Where appeals code lives (core vs plugin)

- **Decision**: Build in core, next to the existing DSA code (`app/models/dsa/`, `app/services/dsa/`, `lib/dsa/`, `Dsa*Controller`s), behind `dsa_appeals_enabled`.
- **Rationale**: Statements, notices, the appeal email line, the sign-in block and the current-user safeguard are all core. Appeal mode has to change `Auth::DefaultCurrentUserProvider` and `SessionController`, which a plugin could only monkey-patch. The PRD ships the feature as a core setting.
- **Alternatives**: A bundled plugin. Rejected because it would need prepends on auth, reviewable and guardian core paths, and DSA reporting itself is in core.

## R2. Use of the JSON:API Kit

- **Decision**: Do not use the JSON:API Kit. New endpoints are conventional Rails controllers that call `Service::Base` services and render serializers, like `DsaNoticesController` and `DsaStatementsController`. No change to the Kit is needed.
- **Rationale**: The Kit is in development (only `UserResource` and `GroupResource` use it) and owned by `@Flink`. Appeal endpoints are internal app endpoints with custom access rules (case grants, appeal mode, identity masking) that the Kit does not model. Using the Kit would need framework changes we are not approved to make.
- **Alternatives**: Exposing cases as Kit resources. Rejected, see above. If public API access to cases is wanted later, the engineer should coordinate with `@discourse/dev-xp`.

## R3. Case reference allocation

- **Decision**: Add a counter table `dsa_case_reference_counters (year PK, last_number)`. Allocate with one statement, `INSERT ... ON CONFLICT (year) DO UPDATE SET last_number = dsa_case_reference_counters.last_number + 1 RETURNING last_number`, inside the transaction that records the decision. Format it with `format("DSA-%d-%06d", year, n)`, which grows past 6 digits on its own. Store the reference upper-case in `dsa_statement_of_records.case_reference` with a unique index. Look references up after `strip.upcase`.
- **Rationale**: The row lock on the year's counter serialises concurrent recorders, so there are no duplicates. The new year's first insert starts at 1. Because allocation is in the decision transaction, a rolled-back decision does not use up a number. A unique index is the backstop.
- **Alternatives**: A Postgres `SEQUENCE` per year (needs DDL at year rollover, and numbers are not transactional, which leaves gaps). `MAX()+1` (races). Using the UUID (not human-friendly, not in the format the spec requires).
- **Note**: Notice references stay `DSA-<id>`. Case references always have a 4-digit year segment, so the two formats cannot collide.

## R4. Getting the reference into messages that are built before the statement row exists

The messages are built while the action runs: `post.hide!` → `SystemMessage`, `PostDestroyer` → system message, `UserSilencer` → system message, and `UserSuspender` → `account_suspended` email job. All of this happens inside `Reviewable#perform`, before `DsaStatementOfRecord.record!` runs later in the same transaction.

- **Decision**: Add `Dsa::PendingDecision`, a thread-local context opened by `Reviewable#perform` around the action when appeals are active.
  - `Dsa::AppealInstructions.message_options` asks the context to **reserve** a decision lazily: allocate the reference (R3), compute `appealable_until = now + dsa_appeal_window_days`, and derive the access code (R5). It then returns appeal-link options: `body_suffix_key: "system_messages.moderation_appeal_link"`, `reference`, `appeal_until`, `case_url`, `access_code`.
  - `record!` takes the reservation if there is one, and otherwise allocates fresh. This covers decisions with no message, such as an edit.
  - Jobs that render emails later (account suspended or deleted) get `dsa_case_reference` in their args. The mailer recomputes the access code from the reference (R5) and reads `appealable_until` from the args, because the row may not be committed yet when the job is enqueued.
  - Outside a pending-decision context, for example auto-hide by flag threshold or silences outside the queue, `message_options` keeps today's email behaviour. These actions have no statement and so are not appealable (spec assumption).
- **Rationale**: This keeps the single existing seam (`message_options`), needs no reordering of actions and statements in every reviewable type, and keeps allocation transactional.
- **Alternatives**: (a) Record the statement before the action. Rejected because `dsa_statement_attributes` depends on the action's result (for example `suspended_till`). (b) Send all messages after commit. Rejected because it touches every action path and changes message timing.

## R5. Case access code

- **Decision**: Derive the code instead of storing it: `code = Base32(HMAC-SHA256(GlobalSetting.safe_secret_key_base, "dsa-case-access:#{reference}"))[0,10]`. That gives 10 Crockford base32 characters (~50 bits), displayed as `XXXXX-XXXXX`. Compare in constant time, ignoring case, spaces and hyphens. `Dsa::CaseAccessCode.for(reference)` / `.valid?(reference, input)`.
- **Rationale**: Mailers, system messages, the backfill and the case file can all produce it from the reference alone. The plaintext is never stored in the DB or in job args. Brute force is impractical (2^50) on top of the per-IP, per-email and per-reference rate limits (FR-018).
- **Alternatives**: A random code stored as a digest. Rejected because the plaintext would have to travel through job args to the email, and it adds a column for no security gain, since the decision message itself is stored. Per-case rotation is not needed in v1. Rotating `secret_key_base` would invalidate the codes, which is acceptable and documented.

## R6. Decision metadata needed for appeals

- **Decision**: Add these columns to `dsa_statement_of_records`, set by `record!`:
  - `case_reference`
  - `appealable_until`
  - `decision_type` (enum, derived from the payload: `post_hidden`, `post_removed`, `silenced`, `suspended`, `account_deleted`, `no_action`, `other`)
  - `affected_user_id`
  - `affected_email` (only for `account_deleted`, so the deleted person can still be reached and verified)
  - `decided_by_id` (the moderator who performed the action)
  - `category_id` (`reviewable.category_id`; for account decisions from a flag this is the flagged post's category, which the reviewable already carries)
  - `target_post_id`
  - `restriction_ends_at` (exact `suspended_till`/`silenced_till`, since the payload keeps only the date)
  - `snapshot` (jsonb: username, account created date, post cooked/raw excerpt, post date, topic title and category name at decision time)

  Make `reviewable_id` nullable so that `no_action` notice decisions can be recorded (R12).
- **Rationale**: Routing, independence (FR-036), My appeals, appeal-mode eligibility, the Decision panel after deletion or anonymisation, Modify validation and "later action" detection all need these as indexed columns rather than JSON digging. The DSA payload stays as the transparency record and is unchanged.
- **Alternatives**: Deriving everything from `reviewable`/`reviewable_histories` on each read. Rejected because it is slow, breaks when the reviewable or post is destroyed, and is ambiguous for the original moderator.
- `other` decisions (for example `agree_and_edit` or a rejected queued post) get a reference and are appealable. Their only choices are Uphold or Overturn, and Overturn records the outcome with application status `not_applicable`. This satisfies FR-004 and FR-011 without inventing automatic actions the spec does not define.

## R7. Backfill of existing decisions (FR-006)

- **Decision**: A pre-deploy schema migration adds the columns. An onceoff job, `Jobs::Onceoff::BackfillDsaCaseReferences`, walks statements in `created_at` order with `find_each`. For each one it allocates references by statement year through the same allocator, and sets `appealable_until = created_at + 180 days` (the minimum window). It also derives `decision_type`, `affected_user_id`, `target_post_id` and `category_id` from the reviewable, takes `decided_by_id` from the transition's `reviewable_histories.created_by_id`, and builds a best-effort snapshot. The job is idempotent: it skips rows that already have a reference.
- **Rationale**: Application code (allocator, decision-type mapping) must not run in migrations (discourse-migration skill). Fresh installs have no statements, so there is nothing to seed.
- **Alternatives**: A pure-SQL post-migration. Rejected because the decision-type mapping and snapshots need Ruby.

## R8. Appeal mode for suspended members

- **Decision**:
  - **Sign-in**: in `SessionController#login_error_check` and `Users::OmniauthCallbacksController#pre_activation_blocked_message`, a suspended user who passes `Dsa::AppealEligibility.eligible?(user)` is allowed through. That check needs appeals active, plus an open or not-yet-decided case where they are the affected party, or an appealable statement with `affected_user_id = user.id` and `appealable_until > now`. Every sign-in method goes through these two places, so password, social, passkey and email-code login are all covered.
  - **Per request**: in `Auth::DefaultCurrentUserProvider#current_user`, the safeguard at line 262 becomes "nil unless suspended **and** eligible". Eligible suspended users get `current_user` with `@env[APPEAL_MODE] = true`. Eligibility is re-evaluated on every request with one indexed `EXISTS` query, run only for suspended users and memoised per request. API keys and user API keys stay blocked for suspended users (unchanged).
  - **Server enforcement**: `ApplicationController` adds `before_action :enforce_appeal_mode` early in the chain. When `current_user` is in appeal mode, it allows only an explicit allowlist of `controller#action` pairs (contract: [appeal-mode.md](./contracts/appeal-mode.md)). Uploads, drafts and notifications are further constrained by parameters. Everything else returns 403 (JSON) or redirects to `/my-appeals` (HTML GET). The check is default-deny, so new endpoints are blocked automatically. Non-`ApplicationController` endpoints (MessageBus, Logster, Sidekiq web) are covered by `MessageBus.user_id_lookup` returning `nil` in appeal mode; the others are admin-only. Real-time updates are not delivered in appeal mode, and the My appeals page polls on focus.
  - **Leaving appeal mode**: once the suspension is lifted the safeguard no longer applies, so the next request has full access with no new sign-in (US3-AS4). If the user is still suspended but no longer eligible, the safeguard returns `nil`, which leaves them signed out (US3-AS5). Signing out (`session#destroy`) is on the allowlist.
  - **Client**: `CurrentUserSerializer` gains `appeal_mode`. An `appeal-mode` service, used by the application route `beforeModel` and the router's `routeWillChange`, redirects to `my-appeals` for any route outside the appeals routes. The application template hides the site header, sidebar and footer in favour of an `AppealsLayout` header (FR-032).
- **Rationale**: It reuses existing auth tokens and every existing sign-in method, gives server-side default-deny enforcement (spec assumption "appeal mode is enforced on the server"), and re-checks on every request (FR-033).
- **Alternatives**: (a) A separate limited session or cookie for suspended users, like accountless grants. Rejected because the spec requires the normal composer, uploads, drafts and notifications, which all depend on `current_user`. (b) Guardian-level checks only. Rejected because guardian coverage is not exhaustive and is easy to miss on new endpoints.

## R9. Case thread storage and isolation (FR-019, FR-020)

- **Decision**: The thread is a private-message topic. It is created when the appeal is filed, by `Discourse.system_user`, with a new `TopicSubtype.dsa_appeal_case` and the system user as its only allowed user. Parties and reviewers are **not** added to `topic_allowed_users`/`topic_allowed_groups`. Access goes only through the case endpoints, which check `Guardian#can_see_dsa_appeal_case?` and grants. Isolation hardening:
  - `TopicGuardian#can_see_topic?` returns false for the subtype for everyone, admins included, so `/t/:id`, `/raw`, `/posts/:id`, quoting, embedding and secure uploads by topic are refused.
  - `Search`, `TopicQuery` PM lists (admin "all PMs" views), `UserAction` creation and `PostsController#latest` exclude the subtype.
  - Posts are created with `PostCreator` (`skip_guardian: true`, `skip_jobs: true`, `skip_events: true`), followed by an explicit `Jobs::ProcessPost` enqueue for cooking, oneboxes and upload linking. This means no `PostAlerter` notifications (which carry usernames), no `:post_created` events, and so no webhooks or plugin listeners that could leak case content.
- **Post authorship**:
  - Affected member with an account: posts as themselves, which makes drafts, uploads and the composer work.
  - Accountless parties (notice submitters, representatives, deleted-account member): the system user is the author.
  - Reviewers: post as themselves, kept for audit.
  - A side table `dsa_appeal_case_posts (post_id, case_id, party_id, author_role)` records the role. All party-facing JSON is built by `DsaAppealCasePostSerializer`, which outputs only `author_label` (role or team signature), `cooked`, `created_at` and evidence cards. It never outputs `user_id`, `username`, avatar or `name`. Cooked HTML from the reviewer's own post cannot contain their identity except through quotes or mentions, so `@mentions` and quotes of staff in case threads are rendered as plain text for parties (sanitised in the serializer by stripping `.mention` links and quote `data-username`).
- **Rationale**: Reusing posts gives the cooking, uploads, oneboxes and drafts the spec asks for (FR-027, FR-031). Not listing parties on the PM avoids every normal PM surface: inbox, notifications, unread counts, user activity.
- **Alternatives**: A custom message table. Rejected because it duplicates cooking, uploads and drafts. Normal PM membership. Rejected because it leaks reviewer identities through notifications, topic JSON and avatars.

## R10. Uploads in case threads

- **Decision**: Uploads use `upload_type: "dsa_appeal_case"` and set `access_control_post` to the thread post. When `secure_uploads` is enabled, `UploadsController#show_secure` serves them only if `Guardian#can_see_dsa_appeal_case?` holds for the access-control post's case. That check honours case access grants for accountless parties through a request-scoped `Dsa::CaseAccess` on the guardian. When `secure_uploads` is disabled, case uploads behave like PM uploads do today (unguessable URLs, not listed anywhere), matching the spec's "like any upload". Admins get a notice in the appeals settings page recommending secure uploads.
- **Rationale**: It reuses the existing secure-upload path, so there is no new file-serving code.
- **Alternatives**: A dedicated proxy endpoint that streams uploads. Rejected because it duplicates the S3/local streaming logic and breaks CDN/presigned flows.

## R11. Accountless access: verification, join and grants (FR-014 to FR-018)

- **Decision**:
  - `POST /appeals/access/request-code {reference, access_code?, email}`: after `Dsa::AppealRateLimiter` (per IP, per email digest, per reference), it always creates a `Dsa::NoticeVerification` token and emails a 6-digit code, then returns `202 {token}`. The response is identical whether or not the reference exists.
  - `POST /appeals/access/verify {token, email, code, reference, access_code?}`: verifies the code with `Dsa::NoticeVerification.verify`/`consume` and then runs `Dsa::JoinAppealCase`:
    - If the email matches a notice linked to the statement (`dsa_statement_notices`), the person joins as **notice submitter**.
    - Else, if `affected_email` matches (deleted account), they join as **affected member**.
    - Else, if `access_code` is valid for the reference, they join as **representative**.
    - Otherwise the request fails with the same generic error as a non-existent reference, counting towards the per-reference limit.
  - Re-joining with the same email or user finds the existing party; unique partial indexes enforce this.
  - On success the server creates a `Dsa::AppealAccessGrant` (random 32-byte token, SHA-256 digest stored, `expires_at = now + 30 days`). It sets the token in an encrypted, http-only, SameSite=Lax cookie `_dsa_appeal_access` that holds a map `{case_id => token}`, capped at 20 entries.
  - Grants are valid only while the party is not removed and appeals are enabled (FR-015).
- **Signed-in members**: the affected member reaches their cases from their account with no grant. A signed-in user whose confirmed email (`Dsa::Notice.verified_account_email`) matches a notice on the case joins as notice submitter without a code (edge case).
- **Rationale**: This reuses `Dsa::NoticeVerification` (same 30-min expiry and 5 attempts per token) and the notice rate-limit style. A uniform response avoids leaking existence (FR-018). The access code closes the enumeration hole described in the spec assumptions.
- **Alternatives**: Magic links that carry a signed token. Rejected because the spec requires email plus code, and forwarded links would then grant access by themselves.

## R12. "No action" notice decisions (FR-007)

- **Decision**: Add `closed_at` and `outcome` columns to `dsa_notices`. `Dsa::RecordNoActionDecision` (service) does the following:
  - checks the actor is in `dsa_notice_group` (or is an admin) and the notice is open;
  - resolves `content_url` to a post with `Discourse.route_for` (topic URLs resolve to the first post; nil when it is not a forum post);
  - records a statement with `reviewable_id: nil`, `decision_type: no_action`, `decision_visibility: ["DECISION_VISIBILITY_OTHER"]`, `decision_visibility_other: "No action taken"`, `target_post_id`, `category_id` and `affected_user_id` (the post author), plus the snapshot;
  - links the notice through `dsa_statement_notices`, closes the notice PM topic with a small action post, and enqueues `DsaNoticeMailer.no_action_outcome` to the submitter.

  The notice PM topic gets subtype `dsa_notice` (registered) so the client can show a **No action** topic-footer button (`registerTopicFooterButton` in core) to notice-group members, with `dsa_notice_id` added to `TopicViewSerializer` for them only. Notice PMs created before this change are matched by `Dsa::Notice.find_by(post: topic.first_post)`.
- **Who is the affected member?** For no-action decisions the content's author has not been restricted, so they are not treated as a party who can appeal. The parties are the notice submitter(s) and representatives. `affected_user_id` is stored for routing and register purposes only and grants no access for `no_action`.
- **Rationale**: Notices have no reviewable today, and creating a reviewable just to record "no action" would put noise in the queue.
- **Alternatives**: Creating a `ReviewableFlaggedPost` per notice. Rejected because it pollutes the queue and would invent a flagger.

## R13. Routing, eligibility and assignment (FR-034 to FR-037)

- **Decision**: `Dsa::AppealRouting.route(case)` runs at filing:
  - It uses `statement.category&.moderating_group_ids` when `enable_category_group_moderation` and `dsa_appeals_route_to_category_moderators` are on and the list is non-empty. Otherwise it uses `[dsa_appeals_group]`.
  - The result is stored in `dsa_appeal_case_routed_groups`.
  - Eligible reviewers are members of the routed groups, plus admins and the appeals group for reassignment only, minus `statement.decided_by_id`, minus every party user id.
  - If the routed category team has no eligible member, the case is re-routed to the appeals group. If that group also has none, `needs_assignment = true`, and the case shows in admins' Appeals tab with a "Needs assignment" badge.

  Cases start unassigned. A reviewer **picks up** a case (`assigned_to_id`, status → `under_review`). Admins and appeals-group members can **reassign** to any eligible reviewer, which logs `appeal_reassigned`. `Guardian#can_decide_dsa_appeal_case?` re-checks independence when the decision is made.
- **Rationale**: It follows `Reviewable.viewable_by` conventions and makes independence a guardian rule, so it cannot be bypassed by the UI.
- **Alternatives**: Auto-assigning round-robin at filing. Rejected because nothing in the spec requires it, and it would add workload logic.

## R14. Applying outcomes (FR-039 to FR-041)

- **Decision**: `Dsa::DecideAppeal` (service, transaction) does the following:
  - validates the outcome against `Dsa::AppealOutcomes.allowed_for(statement)`. Modify is allowed only for `post_removed`, and for `silenced`/`suspended` when the restriction is still active. The new end date must be greater than now and less than the current end;
  - stores the decision and logs `appeal_decided` through a new `StaffActionLogger#log_appeal_decided`;
  - sets `application_status = pending` (or `not_applicable` for Uphold and `other`), and enqueues `Jobs::DsaApplyAppealOutcome` after commit.

  `Jobs::DsaApplyAppealOutcome` takes a row lock on the case, returns early unless it is `pending` (idempotent), and runs `Dsa::AppealOutcomeApplier` as `Discourse.system_user`:

  | Type | Overturn | Modify |
  |---|---|---|
  | post_hidden | `post.unhide!` | n/a |
  | post_removed | `PostDestroyer.new(system, post).recover` | recover, then `post.hide!` with no new system message (skip notice) |
  | silenced | `UserSilencer.unsilence(user, system)` | `Dsa::AppealOutcomeApplier.shorten_silence` updates `silenced_till` and logs `silence_user` with details |
  | suspended | `UserSuspender.unsuspend(user, system)` (same path as `Admin::UsersController#unsuspend`) | update `suspended_till` and log `suspend_user` with details |
  | account_deleted | record + `DsaAppealMailer.may_register_again` to `affected_email` | n/a |
  | no_action | create a `ReviewableFlaggedPost` for the post via `PostActionCreator` (system user, `illegal` type), with a reviewable note linking the case reference | n/a |

  - **Later actions (FR-041)**: before acting, the applier compares the current state with `statement.restriction_ends_at` and later `UserHistory` suspend/silence/unsuspend rows (or post hide/delete state after `statement.created_at`). If the outcome is already satisfied (for example already unsuspended), it sets `application_status = already_satisfied`. If a later separate action governs (for example re-suspended with a different end date), it sets `superseded` and does not act. Both are shown on the case.
  - **Retries**: the job uses `sidekiq_options retry: 12` with `sidekiq_retry_in` backoff summing to roughly 24 h. In `sidekiq_retries_exhausted` it sets `application_status = failed` and stores the last error. The `ProblemCheck::DsaAppealOutcomeFailures` admin notice lists failed cases. On success it logs `appeal_outcome_applied` (acting user = system) and records the `applied` case event.
- **Rationale**: It uses the same staff actions (FR-039) and runs as the system user, so it works after the moderator has left (FR-040).
- **Alternatives**: Applying inline in the decide request. Rejected because it gives no retry semantics and is slower for the reviewer.

## R15. Evidence cards (FR-023 to FR-026)

- **Decision**: `Dsa::AppealEvidenceExtractor` parses the submission's raw text with `PrettyText` (cooked links) and counts uploads plus distinct links, rejecting more than 10. For each link to this site (relative, or host = `Discourse.current_hostname`), it resolves `Discourse.route_for` to a topic or post (a topic resolves to its first post) using `Post.with_deleted`/`Topic.with_deleted`. It then checks the submitting party's guardian with `can_see_topic?(topic)`. Topic access, not post access, is what decides, so hidden or deleted posts in a visible topic are captured. The guardian is an anonymous guardian for accountless parties. For an appeal-mode member it is the member's guardian evaluated as non-suspended (`Guardian` read checks do not depend on suspension).

  If the party can see the topic, the extractor stores a snapshot (`author username`, `post created_at`, `category name`, `raw`, `cooked`) in `dsa_appeal_evidence_items`. Otherwise it stores `available: false` with no snapshot. External links stay normal links, and oneboxes come from `ProcessPost`.
- **Rationale**: This matches the spec's rules exactly and freezes snapshots at submission.
- **Alternatives**: Live-rendering the linked post. Rejected because the spec requires immutability, and it would leak later edits.

## R16. Notifications and emails (FR-042)

- **Decision**: Add `Notification.types[:dsa_appeal_update]` with the next free core id below the plugin-reserved ranges. Its data is `{ case_reference, event: "reply"|"decided"|"filed", signature }`, and it never carries a username. A client renderer in `frontend/discourse/app/lib/notification-types/dsa-appeal-update.js` links to `/appeals/cases/:reference`.
  - Reviewers get the same type for new party replies and filings on routed cases.
  - Accountless parties get `DsaAppealMailer.case_update`. Replies are batched with a Redis key `dsa-appeal-digest:<party_id>`: the first reply schedules `Jobs::DsaAppealPartyDigest` in 1 hour, and later replies within the hour are folded into it. Outcomes are emailed immediately.
  - Emails are rendered in the party's stored locale (R17).
- **Rationale**: It reuses the notification system with identity-safe data.

## R17. Language for accountless parties (FR-048)

- **Decision**: `DsaAppealsController` uses an `around_action`. For anonymous requests it picks the first `Accept-Language` locale available in `I18n.available_locales`, using the existing `HttpLanguageParser`, regardless of `set_locale_from_accept_language_header`, and falls back to `SiteSetting.default_locale`. The chosen locale is stored on the party at verification and used for their emails. The client is boot-strapped in that locale through the existing locale-in-bootstrap path for that controller.
- **Rationale**: Spec open question 2 resolves to the browser language.

## R18. Public register, export and dashboard (FR-043 to FR-045)

- **Decision**:
  - `Dsa::AppealsRegisterQuery` selects from statements left-joined to cases. Its columns are reference, decision date, decision type, community rule ground (`payload->>'incompatible_content_ground'`), appealed (case status ≠ `not_appealed`), outcome and days to decision (`decided_at - filed_at`). It can filter by year and outcome and is paginated (50 per page).
  - It backs `GET /appeals/register(.json)`, which is anonymous and skips login-required, like `DsaNoticesController`, and is 404 when `dsa_appeals_register_enabled` is off.
  - It also backs the CSV entity `dsa_appeals_register` in `Jobs::ExportCsvFile`, which is admin-only (`Guardian#can_export_entity?`), takes `year`, and has the same columns.
  - The dashboard report `report_dsa_appeals` (concern `Reports::DsaAppeals`), added to the moderation list in `admin-reports.gjs`, shows a table by decision type of filed count, % overturned and median days to decision (`percentile_cont(0.5)`).
- **Rationale**: Exports and the register share one query, so the rows are identical (US7 test).

## R19. Case file download (FR-047)

- **Decision**: `GET /appeals/cases/:reference/case-file` renders a standalone, print-friendly HTML document (`app/views/dsa_appeals/case_file.html.erb`, inline CSS, no JS) as an attachment named `<reference>.html`. Parties get the party-visible events, and posts use the same identity-masked serializer data. Reviewers get `?internal=1` with the internal timeline.
- **Rationale**: There is no PDF dependency in core, and HTML can be printed to PDF by the user.
- **Alternatives**: Adding a PDF library. Rejected because it would be a new dependency for a P3 story.

## R20. Settings (FR-002)

- **Decision**: Add settings to `config/site_settings.yml` next to the other DSA settings (area `experimental`, consistent with them):
  - `dsa_appeals_enabled` (bool, default false, client). A validator requires `dsa_reporting_enabled`, and `validate_dsa_reporting_enabled` blocks disabling reporting while appeals are on.
  - `dsa_appeals_group` (group, default `"2"`, the moderators auto group, `Group::AUTO_GROUPS[:moderators]`, matching the PRD).
  - `dsa_appeals_route_to_category_moderators` (bool, default true).
  - `dsa_appeal_window_days` (integer, default 180, min 180).
  - `dsa_appeals_register_enabled` (bool, default true, client).
  - `dsa_out_of_court_dispute_bodies` (objects: `name` required, max 200; `url` required; `description` optional, max 500; default `[]`).

  Add `ProblemCheck::DsaAppealsAvailable` for FR-003 (appeal email set and appeals disabled).
- **Feature active**: `Dsa::Appeals.enabled?` means `dsa_reporting_enabled && dsa_appeals_enabled`. When reporting is disabled, everything is 404. When only appeals are disabled:
  - no filing;
  - no new references in messages (the email line returns);
  - no appeal mode;
  - accountless grants are rejected (FR-015);
  - signed-in parties and reviewers can still read, reply to and decide existing cases (edge case).
- **Interpretation**: the edge case "existing cases stay readable by parties" conflicts with FR-015 "grant revoked if appeals are disabled". This is resolved as: account-based parties keep access; accountless browser grants are suspended while appeals are disabled and work again if appeals are re-enabled before they expire.

## R21. Frontend architecture

- **Decision**:
  - Use plain Ember routes and Glimmer `.gjs` components (business logic, so JS rather than TS, per CLAUDE.md), with data fetched through `ajax` into tracked objects. No WarpDrive models, because the payloads are case-specific, are not cached across routes, and the existing DSA UI uses the same pattern.
  - Forms use FormKit, the code entry uses `DOtp`, and the reviewer decision uses a `DModal` with FormKit.
  - Components follow BEM `dsa-appeal-*` and live in `frontend/discourse/app/components/dsa-appeals/`. The reviewer routes `review.appeals` and `review.appeal` are nested in the `review` resource, and the tab is added directly to `components/reviewable/nav.gjs` (core code, so no outlet).
  - New domain-free primitives: none needed. All controls come from ui-kit (`DButton`, `DPageHeader`, `DSelect`, `d-table` styles, `DOtp`).
- **Rationale**: It follows CLAUDE.md UI rules and the conventions of the existing DSA notice form.

## R22. Testing strategy

- **Decision**:
  - **RSpec**: model specs (counter concurrency, reference format and rollover, eligibility), service specs for every `Dsa::*` service, request specs for every endpoint, including the identity-leak sweep (assert no reviewer, moderator or flagger username, id, avatar or email in any party-facing JSON/HTML/email) and the appeal-mode sweep (iterate `Rails.application.routes` and assert that every non-allowlisted route is refused for an appeal-mode session), job specs (apply, retry or exhaust, digest), mailer specs, and onceoff job specs.
  - **System specs**: page objects for US1, US2, US3, US4, US5 and US7.
  - **QUnit**: component tests for the decision panel, evidence card, join form and register filters, plus acceptance tests for appeal-mode redirects and the review Appeals tab.
- **Rationale**: SC-005 and SC-006 require "zero findings". Exhaustive sweeps over routes and serializers are the only reliable way to keep that true as endpoints are added.
