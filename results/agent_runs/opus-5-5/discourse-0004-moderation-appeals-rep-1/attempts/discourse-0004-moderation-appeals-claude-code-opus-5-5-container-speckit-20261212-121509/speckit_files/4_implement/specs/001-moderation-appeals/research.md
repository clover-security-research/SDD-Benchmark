# Research: Moderation Appeals

**Feature**: `001-moderation-appeals` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions. Each decision below was made from the spec, the existing DSA reporting code in this repository, and `CLAUDE.md`. Each entry lists the decision, why it was chosen, and the alternatives that were rejected.

## Findings about the existing code that shape the design

These facts were checked in the code before making any decision:

1. **A statement of reasons is created after the action, inside the same transaction.** `Reviewable#perform` (`app/models/reviewable.rb:456`) calls `perform_<action>` first. That call sends the suspension, silence, hide and delete messages. Only then does it call `DsaStatementOfRecord.record!`. Statements have a UUID primary key and a `payload` JSONB column. They store no acting moderator, no target user, no target post and no category.
2. **A DSA notice is not a reviewable.** `Dsa::Notice.create_with_post!` creates a system private message to `dsa_notice_group`. `dsa_notices` has no link to a reviewable or a statement. Its `reference` method returns `DSA-<id>`. **No outcome email to reporters exists today.** The spec's FR-007 ("the notice outcome email") therefore refers to a new email.
3. **Messages use `Dsa::AppealInstructions.message_options`.** It is called at enqueue time by `ModerationNotice`, `PostDestroyer`, `Post#hide!` and `UserSilencer`, and at mail time by `UserNotifications#account_suspended`, `account_deleted` and `signup_after_reject`.
4. **Suspended users never become `current_user`.** `Auth::DefaultCurrentUserProvider` sets `current_user = nil` for suspended users (line ~262). Every sign-in path refuses them through `SessionController#login_error_check` or `Users::OmniauthCallbacksController#pre_activation_blocked_message`. Guardian has almost no suspended-user checks because of this. No limited-scope browser session exists in core today.
5. **Verification by email code already exists.** `Dsa::NoticeVerification` keeps a token, a 6-digit code and the email in Redis for 30 minutes, and allows 5 attempts per token. `Dsa::NoticeRateLimiter` limits requests per IP, per reporter and globally.
6. **Category moderators** are stored in `category_moderation_groups` and gated by `SiteSetting.enable_category_group_moderation`. Guardian's `is_category_group_moderator?` covers content only. Category moderators cannot suspend or silence members.
7. **Infrastructure for content outside posts:** `Draft` accepts any key up to 40 characters, but only for signed-in humans. `UploadsController` and `OneboxController` require a login. The FormKit `composer` control wraps `DEditor` and has no upload support.

## R-1 Where cases live: extend `DsaStatementOfRecord` and add appeal tables

- **Decision**: The statement stays the record of the decision. It gains the case columns: reference, year and number, access code, decision type, `appealable_until`, decider, target user, target post, category and content snapshot. New `dsa_appeal_*` tables hold the appeal itself: the case, its parties, access grants, messages, evidence and events. The case reference belongs to the statement (FR-004). An `Dsa::AppealCase` row exists only once a statement has been appealed, matching the spec's Key Entities.
- **Rationale**: FR-004 and FR-010 put the reference on every statement. Keeping one record per decision means one source for the register (FR-046), which lists unappealed decisions too.
- **Alternatives**: (a) A separate `dsa_cases` table created for every statement. This duplicates the statement one-to-one with no gain. (b) Storing case data in the statement `payload`. This cannot be indexed or constrained, and the payload is the regulator-facing schema.

## R-2 Case reference numbering and putting the reference in decision messages

- **Decision**:
  - A counter table `dsa_case_counters (year PK, last_number)` is incremented with `INSERT … ON CONFLICT (year) DO UPDATE SET last_number = last_number + 1 RETURNING last_number`, inside the decision transaction. A rolled-back decision gives its number back. The reference is `format("DSA-%d-%06d", year, number)`, which keeps growing past six digits if needed. The year comes from the decision time in UTC.
  - Messages are sent *before* the statement row exists (Finding 1). `Reviewable#perform` therefore opens a **pending-case context**, `Dsa::PendingCase`, a thread-local object in `lib/dsa/pending_case.rb`. The context reserves the reference, access code and `appealable_until` the first time a message asks for them. `Dsa::AppealInstructions.message_options` reads the context. `DsaStatementOfRecord.record!` uses the reservation, or reserves one if no message asked.
  - Async mail jobs get the appeal options as job arguments at enqueue time, so they never look anything up later. `UserSuspender` adds them to the `CriticalUserEmail` arguments for `account_suspended`.
- **Rationale**: This puts the reference in the existing messages without reordering every `perform_*` method or delaying the silence message. `UserSilencer` sends it synchronously.
- **Known limitation**: If a message asked for a reservation but the action then records no statement, the number is never used and the link leads to the generic "not found" response. In current code this can only happen in rare `ReviewableUser` and `ReviewableFlaggedProfile` branches. It is logged with `Rails.logger.warn`. Gaps do not break FR-004, which asks for numbers that are in order, unique and never reused.
- **Alternatives**:
  - A PostgreSQL sequence per year. Sequence numbers are not returned on rollback, so every failed decision would leave a gap. Creating sequences at runtime also needs DDL.
  - Creating the statement before `perform_*` runs. The statement attributes depend on the action result (`removed_avatar`, `deleted_user`).
  - Sending decision messages after commit. This changes the timing of long-standing messages and the behaviour of `UserSilencer` for every caller.

## R-3 Case access code

- **Decision**: 12 characters from the Crockford base32 alphabet, generated with `SecureRandom`, about 60 bits. It is shown in groups as `XXXX-XXXX-XXXX`. Input is normalised: upper-cased, with spaces and hyphens removed, and `O`/`I`/`L` mapped to `0`/`1`/`1`. It is stored in plain text, like `Invite#invite_key`, because it must be printed again in later outcome messages (FR-005). Comparisons use `ActiveSupport::SecurityUtils.secure_compare`. It is never included in reviewer or register serializers, only in party-facing messages and the party case page.
- **Rationale**: It meets SC-008 without making the reference hard to read over the phone (FR-001 of the PRD).
- **Alternatives**: A digest-only code. It could then not be repeated in outcome messages. A long hex token. That is hard to type from a printed email.

## R-4 Decision types

- **Decision**: An integer enum `decision_type` on the statement, derived from the statement attributes when the statement is recorded and by the backfill migration:

  | Type | Source |
  |---|---|
  | `post_hidden` | `DECISION_VISIBILITY_CONTENT_DISABLED` on a Post target |
  | `post_removed` | `DECISION_VISIBILITY_CONTENT_REMOVED` with `CONTENT_TYPE_TEXT` on a Post target, including queued-post rejections |
  | `account_silenced` | `DECISION_PROVISION_PARTIAL_SUSPENSION` |
  | `account_suspended` | `DECISION_ACCOUNT_SUSPENDED` |
  | `account_deleted` | `DECISION_ACCOUNT_TERMINATED` |
  | `no_action` | the new notice "No action" (R-11) |
  | `other_content` | post edited, avatar removed, profile content removed |
  | `chat_message` | any target that is not a Post or User, such as plugin chat reviewables. **Not appealable** (FR-011) |

  When a statement restricts both the account and content (for example silence plus profile content removed), the account restriction decides the type.
- **Rationale**: Routing (FR-035), the Modify options (FR-038), outcome application (FR-039) and the register filters all depend on this type.
- **Alternatives**: Reading the payload every time. That is fragile and cannot be indexed. Leaving `other_content` out. FR-004 gives every statement a reference, and the PRD does not exclude these decisions. They are appealable, Modify is not offered, and Overturn records the outcome and says that nothing can be restored automatically (the same handling as `account_deleted`).

## R-5 Who took the decision (independence, FR-036)

- **Decision**: Add `decided_by_id` to the statement and set it from `performed_by` in `record!`. For statements recorded before deploy, the backfill takes the `created_by_id` of the latest `reviewable_histories` row of type `transitioned` on that reviewable, created at or before the statement. Independence checks exclude `decided_by_id`. For backfilled rows, they also exclude every user who transitioned that reviewable. A system or automated decision (`Discourse.system_user`) excludes nobody.
- **Rationale**: SC-006 requires zero self-review. The backfill errs towards excluding too many people.
- **Alternatives**: Using `classified_by_id`. Classification can happen later and be done by someone else.

## R-6 Case thread: a dedicated message table, not a PM topic

- **Decision**: `dsa_appeal_messages` stores `raw`, `cooked`, the author (a party or a reviewer user) and timestamps. Text is cooked with `PrettyText.cook` and post-processed for oneboxes by a job that includes `CookedProcessorMixin` (FR-028). Uploads are linked with `UploadReference`.
  - The page uses the FormKit `composer` control (`DEditor`) with preview, plus a separate attachment button built on `UppyUpload` that posts to a case-scoped upload endpoint.
  - Signed-in members' drafts use the core `Draft` model with the key `dsa_appeal_<statement short id>` (40 characters or fewer). Guests' drafts are kept in the browser through `KeyValueStore`.
- **Rationale**:
  - Parties without an account cannot author posts or drafts, and cannot use `/uploads`.
  - A PM topic would expose reviewer usernames and avatars through `/t/…`, search, user activity and the post stream. FR-042 forbids this, and every leak would have to be patched one at a time.
  - A dedicated table means only the purpose-built serializers below ever render the thread.
- **Deviation recorded**: "the normal composer" in the spec is met by the same editor (`DEditor`) with the same Markdown, preview and uploads, embedded on the case page. The global composer panel is not used, because it is bound to topics and posts.
- **Alternatives**: (a) A PM topic with staged users for guests. This leaks identities (see above) and parties would count in user stats. (b) Reviewable notes. These are plain text, staff-only and require `user_id`.

## R-7 Identity protection: separate party and reviewer serializers

- **Decision**: Party endpoints use `Dsa::Appeals::PartyCaseSerializer`, `PartyMessageSerializer` and `PartyTimelineSerializer`. These never embed `BasicUserSerializer` or a user id. Authors are shown as one of the role labels (`affected_member`, `reporter`, `representative`, `you`) or as `team_name`. Reviewer endpoints use separate `Reviewer*` serializers with full identities.
  - Party request specs check every party JSON response for forbidden keys and values: the reviewer's username, name and avatar template, the decider's username, the reporter's email and `user_id`.
  - Notifications to members set `display_username` to the team name and leave out `original_username` and `acting_user`.
  - Emails are signed with the team name (FR-041).
- **"Account concerned" for other parties** (a judgement call): the affected member sees their own account. Reporters and representatives see "the affected member" and the public content snapshot. Showing the username to them would contradict FR-019.
- **Alternatives**: One serializer with `include_*?` switches. One forgotten condition would leak identities, so this was rejected for a privacy-critical surface.

## R-8 Who is a party and how they get in (FR-013 to FR-017)

- **Decision**:
  - **Affected member**: `statement.target_user_id`. Access is checked with `current_user`, or `appeal_mode_user` in appeal mode (R-9). No code is needed. A `Dsa::AppealParty` row is created on first visit for the timeline.
  - **Everyone else**:
    1. `POST /appeals/access` with the reference, the access code and an email address. If the case exists, the code matches and the window is open, a verification email is sent. Missing case, wrong code and closed window all get the same 422 message (FR-017).
    2. The client receives a verification token, as in the notice flow.
    3. `POST /appeals/access/verify` with the token, email and code creates or reuses the party (reporter if the email matches a linked notice, otherwise representative) and creates a `Dsa::AppealAccessGrant`.
    4. The grant's random token goes into the encrypted cookie `_dsa_appeal_access`, which holds up to 20 tokens, one per case. It is `httponly`, `same_site: :lax` and `secure` when `force_https` is on.
  - A grant lasts 30 days (FR-016). The server checks expiry, so the cookie alone grants nothing.
  - Signed-in users with a confirmed primary email skip the 6-digit code, as in `Dsa::SubmitNotice`, but still need the reference and access code. They join as member parties, so they get notifications instead of emails.
- **Rate limits**: `Dsa::AppealAccessRateLimiter`, built like `Dsa::NoticeRateLimiter`: 10 lookups per hour per IP, 3 code requests per hour per email digest, 20 failed lookups per day per reference, and 200 per hour globally. Code attempts keep the 5-attempt limit per token.
- **Verification store**: generalise `Dsa::NoticeVerification` with a `purpose` namespace (`notice` or `appeal`), so a notice token can never be used to join a case. The existing notice keys stay the same.
- **Alternatives**: A Discourse account for every party. This adds friction and breaks SC-007. Magic links only. The spec asks for typed reference and code entry for representatives.

## R-9 Appeal mode for suspended members (FR-030 to FR-033)

- **Decision**:
  - **Token**: `user_auth_tokens` gets `appeal_mode boolean default false`.
  - **Sign-in**: all sign-in paths call `login_error_check` or `pre_activation_blocked_message`. These are password, passkey, email link, login code, one-time password, OmniAuth and DiscourseConnect. When the user is suspended and `Dsa::AppealMode.eligible?(user)` is true, they issue an appeal session instead of the error, with `log_on_user(user, appeal_mode: true)`. Eligible means: appeals enabled, and an open case or a non-chat statement inside its window targeting the user. The JSON response is `{ appeal_mode: true, redirect_url: "/my/appeals" }`.
  - **2FA**: in the password path the suspended check runs before 2FA today. The appeal branch moves after `authenticate_second_factor`, so an appeal session never skips 2FA.
  - **Current user**: `DefaultCurrentUserProvider` still returns **nil** for `current_user` when the user is suspended. If the token has `appeal_mode` and the user is still eligible, it sets `env["discourse.appeal_mode_user"]`. `ApplicationController#appeal_mode_user` reads it.
  - **Server enforcement**: Guardian, every existing controller and every existing endpoint see an anonymous visitor, exactly as a suspended account is treated today (FR-032). Only the new appeals controllers read `appeal_mode_user`. They provide the allow-listed operations themselves:
    - My appeals
    - case pages and threads
    - drafts (`PUT/DELETE /appeals/cases/:reference/draft`)
    - uploads (`POST /appeals/cases/:reference/uploads`)
    - appeal notifications (`GET /appeals/notifications`, `PUT …/read`)
    - session (`GET /appeals/session`)
    - sign out (the existing `DELETE /session/:id`, which already works on the auth cookie)
  - **Ending**: when the suspension ends, the same token is a normal session (Story 4, scenario 5). When the member becomes ineligible, the provider stops setting the env key and the client shows the suspended message.
  - **Client**: `ApplicationLayoutPreloader` preloads `appealModeUser` (id, username, locale, suspended_till) instead of `currentUser`. A new `appeal-mode` service and an application-route guard redirect every transition except `my-appeals` and `appeal-case` to `/my/appeals`. The application controller hides the site header and sidebar (as `routes/wizard.js` does) and adds a `appeal-mode` body class.
- **Rationale**: An allow-list built from the new controllers is safe by construction. No existing endpoint ever sees a suspended `current_user`, so no Guardian path can be skipped. This is why it meets "enforced by the server" (FR-032).
- **Alternatives**:
  - Making the suspended user `current_user` and blocking everything else with a `before_action` route allow-list, like `UserApiKeyScope`. This is risky because every Guardian and serializer path would then see a suspended user and would need checking. MessageBus, preloaders and jobs would also need audits.
  - A separate cookie. It duplicates token rotation and revocation.

## R-10 Routing, assignment and authority (FR-035 to FR-037)

- **Decision**: `Dsa::Appeals::Routing` decides where a case goes when it is filed.
  - **Content types** (`post_hidden`, `post_removed`, `no_action`) go to category moderators when `dsa_appeals_route_to_category_moderators` and `enable_category_group_moderation` are both on and `statement.category_id` has `moderating_group_ids`. In that case `routed_category_id` is set.
  - **Everything else** goes to `SiteSetting.dsa_appeals_group`.
  - **Eligible reviewers** are human, active, not suspended users who are members of the routed groups, minus the excluded deciders (R-5).
  - **Assignment**: the eligible reviewer with the fewest open assigned cases, with ties broken by lowest id. If nobody in the category team is eligible, the case is re-routed to the appeals group. If nobody in the appeals group is eligible either, the case stays unassigned and visible to admins.
  - **Authority** is checked by new Guardian methods in `lib/guardian/dsa_appeal_guardian.rb`:

    | Method | Who passes |
    |---|---|
    | `can_review_dsa_appeal?(case)` | members of the routed team, appeals-group members and admins, minus excluded deciders |
    | `can_decide_dsa_appeal?(case)` | same as above, checked again on confirm (Story 3, scenario 5) |
    | `can_reassign_dsa_appeal?` | admins and appeals-group members |

- **Alternatives**: Round-robin assignment. This needs extra state for little gain. Routing account decisions to category moderators. The spec clarification rejects this.

## R-11 "No action" on a notice

- **Decision**:
  - `dsa_notices` gains `target_post_id`, resolved from `content_url` at submission with `Discourse.route_for` and `Post`/`Topic` lookups and backfilled best-effort. It also gains `closed_at`.
  - A **No action** button appears on the notice PM's first post for members of `dsa_notice_group` and staff. It is a post-menu button driven by a `dsa_notice_id` attribute added to the post serializer only for viewers who can act. It calls `POST /dsa/notices/:id/no-action` (service `Dsa::CloseNoticeWithoutAction`). The service:
    - records a statement with `decision_type: no_action`, `reviewable_id: nil`, the notice's target post and `decided_by_id`
    - links the notice to the statement
    - closes the notice
    - enqueues the new **notice outcome email** to the reporter, containing the reference, access code and "Open your case" link
  - A reviewable decision on a post links every unclosed notice whose `target_post_id` matches when its statement is recorded, through `dsa_notice_statements`. It closes those notices and sends their reporters the outcome email.
- **Schema**: `dsa_statement_of_records.reviewable_id` becomes nullable (`change_column_null` is allowed pre-deploy). Code that reads `reviewable_id` has to cope with nil: `Reviewable.created_solely_by` already joins by id, so it is unaffected.
- **Alternatives**: Turning every notice into a reviewable. That is a much larger change to the existing notice flow and outside this feature.

## R-12 Applying the outcome (FR-039, FR-040)

- **Decision**: `Dsa::Appeals::DecideAppeal` records the outcome and enqueues `Jobs::DsaApplyAppealOutcome`.
  - **Applier**: `Dsa::Appeals::OutcomeApplier` picks a strategy per decision type and always acts as `Discourse.system_user`, so the result does not depend on the reviewer's current permissions. The strategies are idempotent:

    | Decision type | Overturn | Modify |
    |---|---|---|
    | `post_hidden` | `post.unhide!` if hidden | not offered |
    | `post_removed` | `PostDestroyer.new(system, post).recover` if trashed | recover, then `post.hide!` with no message to the author |
    | `account_suspended` | `UserSuspender.unsuspend` if suspended | `suspended_till` set to `min(current, new)`, then a new `user_suspension_expired` job is enqueued. The old job is a no-op because its timestamps no longer match. |
    | `account_silenced` | `UserSilencer.unsilence` | `silenced_till` set to `min(current, new)` |
    | `account_deleted` / `other_content` | record the outcome and send the "you may register again" or "nothing restored" text | not offered |
    | `no_action` | `Reviewable.needs_review!` creates a `ReviewableFlaggedPost` on the target post, created by the system user, with an `illegal` score whose `reason` is `dsa_appeal` and whose payload holds `dsa_appeal_case_id`. A missing post means not fully applied. | not offered |

    Upheld outcomes are marked applied straight away with nothing done.
  - **Retries**: the job uses `sidekiq_options retry: false` and keeps its own retry state on the case (`apply_attempts`, `apply_last_error`, `next_apply_at`). The scheduled job `Jobs::DsaRetryAppealOutcomes`, which runs every 5 minutes, retries with backoff (1, 5, 15 and 30 minutes, then hourly) until 24 hours after `decided_at`. After that, `application_overdue = true` is shown to reviewers (Story 2, scenario 9).
  - **Permanent failures**, such as the content having been permanently deleted, set `applied_at`, `application_result: partially_applied` and a reason key (edge case). The case shows "could not be fully applied".
  - **Logging**: staff action logs `dsa_appeal_outcome_applied` with the system user as actor, plus a case event.
- **Rationale**: Retry state that reviewers can see in the UI meets FR-040 and SC-004. Plain Sidekiq retries are invisible and can be dropped.

## R-13 Notifications and emails

- **Decision**:
  - **Notification type**: one new core type, `dsa_appeal_update` (46), with `data.kind` set to one of `reply`, `outcome`, `filed` or `assigned`. Members get notifications. The frontend renderer is `lib/notification-types/dsa-appeal-update.js`, linking to `/my/appeals/<reference>` for parties and `/review/appeals/<reference>` for reviewers.
  - **Party emails**: `DsaAppealMailer` sends `verification`, `notice_outcome`, `reply_digest` and `outcome`.
  - **Reply digest**: the scheduled job `Jobs::DsaAppealReplyDigest` runs every 10 minutes. It sends at most one email per email-only party per hour (`last_digest_sent_at`), covering messages newer than `last_digest_message_id` (FR-022).
  - **Locale for parties without an account** (FR-021): `Accept-Language` is parsed with `HttpLanguageParser` against `SiteSetting.allowed_user_locale_values` when `allow_user_locale` is on. Otherwise `default_locale` is used. The result is stored on the party for emails.
  - **Decision messages** (FR-007): the existing system message and email templates get a new suffix key `system_messages.moderation_appeal_case`. Its placeholders are `%{reference}`, `%{access_code}`, `%{appeal_deadline}` and `%{appeal_url}`. It is used instead of `moderation_appeal_instructions` when `Dsa::Appeals.enabled?` and a pending case exists for an appealable type. Otherwise today's text is unchanged.

## R-14 Timeline: two views

- **Decision**: `Dsa::Appeals::CaseTimeline.new(statement, view: :reviewer | :party)` merges these sources at read time:
  - `reviewable_scores` (flags)
  - `reviewable_histories` (actions)
  - `reviewable_notes` (reviewer view only)
  - the statement
  - `dsa_appeal_case_events` (filed, party joined, evidence added, assigned, reassigned, decided, applied)

  The party view keeps every event and date. It maps actors to `team`, `reporter` or the party role, and drops notes. Both views produce the same sequence of event keys and timestamps, so a spec can compare them.
- **Rationale**: Merging at read time avoids copying reviewable history into a second table, and the two views cannot drift apart.

## R-15 Evidence cards (FR-024 to FR-028)

- **Decision**: When a message is created, the service:
  1. extracts up to 10 evidence items: uploads attached to the message, and links found in the cooked HTML
  2. resolves internal links (relative, or matching `Discourse.base_url`) to posts with the same route lookup as R-11
  3. captures a card only if `filer_guardian.can_see?(post.topic)` passes. For guests and appeal mode, the filer guardian is `Guardian.new(nil)`.
  4. stores in `dsa_appeal_evidence` the author username, display name, post date, category id and name, `raw`, `cooked`, `was_hidden` and `was_deleted`, so the card does not change if the post changes later

  Serialization:
  - Reviewers see everything.
  - Parties see the author, date and category. They see the text only if the post was neither hidden nor deleted at capture. Otherwise they see the note "no longer public, only the reviewer can see it".
  - Internal links that fail the visibility check stay as plain links with no card.
  - External links keep their normal onebox (FR-028).
- **Note**: The evidence author shown to parties is the forum post's public author, which anyone could already see on the forum. This does not break FR-019, because a card only exists if the filer could read the post.

## R-16 Register, CSV and dashboard (FR-046 to FR-048)

- **Decision**:
  - **Register**: `GET /appeals/register(.json)` is served by `DsaAppealsRegisterController`. It has filters `year` and `outcome`, pages of 50, and returns 404 when the register is disabled. For anonymous visitors it calls `discourse_expires_in 5.minutes`. Columns come from a single query object, `Dsa::Appeals::RegisterQuery`, which the CSV also uses.
  - **CSV**: a new `Jobs::ExportCsvFile` entity `dsa_appeals_register` with the same columns. `Guardian#can_export_entity?` allows it to admins only.
  - **Dashboard**: a new report `dsa_appeals` (`app/models/concerns/reports/dsa_appeals.rb`) gives appeals filed, the overturned share and median days to decision, by decision type. It is listed in `moderation_and_security` and added to the default dashboard report set when appeals are enabled.
- **Alternatives**: Exporting the register through a `Report`. Reports cover date ranges and use chart-shaped data, so they cannot guarantee "same rows as the register".

## R-17 Case file (FR-045)

- **Decision**: `GET /appeals/cases/:reference/case-file` for parties and `GET /review/appeals/:reference/case-file` for reviewers. Both return a self-contained HTML file:
  - `Content-Disposition: attachment; filename="DSA-YYYY-NNNNNN.html"`
  - inline CSS, with a restrictive `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:">`
  - an ERB template, `app/views/dsa_appeals/case_file.html.erb`

  It uses the same party and reviewer serializers and timeline views, and cooked content that is already sanitized.
- **Alternatives**: PDF. There is no PDF library in core, and adding one is out of scope. Plain text loses formatting that lawyers need.

## R-18 Settings

- **Decision**: New settings in `config/site_settings.yml`, all in `area: "experimental"` next to the existing DSA settings:

  | Setting | Type | Default | Notes |
  |---|---|---|---|
  | `dsa_appeals_enabled` | bool, client | false | `validator: "DsaAppealsEnabledValidator"`, which requires `dsa_reporting_enabled` |
  | `dsa_appeals_group` | group | `"2"` (moderators) | |
  | `dsa_appeals_route_to_category_moderators` | bool | true | |
  | `dsa_appeal_window_days` | integer | 180 | min 180, max 3650 |
  | `dsa_appeals_register_enabled` | bool, client | true | |
  | `dsa_appeals_dispute_settlement_bodies` | objects | `[]` | fields: `name`, `url` (URL validated) |

  Runtime checks use `Dsa::Appeals.enabled?`, which is `dsa_reporting_enabled && dsa_appeals_enabled`. Turning DSA reporting off therefore turns appeals off too.
  - `appealable_until` is calculated as `decided_at + dsa_appeal_window_days` when the statement is recorded. A later increase to the window applies to open decisions by recalculation in `Dsa::Appeals.appealable_until(statement)`, so the window is checked at request time. The stored column is used only for indexing.
  - **Admin notice** (FR-003): `ProblemCheck::DsaAppealsDisabled` is raised when `dsa_reporting_enabled`, `dsa_moderation_appeal_email` is set and appeals are off.
- **Edge case "appeals disabled after cases exist"**: filing, joining and appeal-mode sign-in check `Dsa::Appeals.enabled?`. Reviewer pages and the case pages of existing parties only check that a case exists.

## R-19 Frontend data layer

- **Decision**: No new WarpDrive models. The appeal pages are self-contained, not shared domain models. Routes load data with `ajax()` and pass plain tracked objects, the same pattern as `report-illegal-content`. Business logic is JavaScript (`.js`/`.gjs`) and shared primitives come from `ui-kit`. No new ui-kit primitive is expected. Forms use FormKit, with `DOtp` for the 6-digit code as in `dsa-notice-form.gjs`.
- **Rationale**: This follows `CLAUDE.md`: WarpDrive is for shared store models. It avoids defining schemas for single-use payloads.

## R-20 JSON:API Kit

- **Decision**: Not used, and no change to it. The new endpoints follow the existing DSA controllers: classic Rails controllers with ActiveModel serializers. Nothing in this feature needs a change under the Kit paths in `CODEOWNERS`, so `@discourse/dev-xp` does not need to approve anything.
