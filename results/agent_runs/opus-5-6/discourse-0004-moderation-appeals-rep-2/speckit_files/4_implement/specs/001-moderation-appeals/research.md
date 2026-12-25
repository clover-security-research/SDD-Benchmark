# Phase 0 Research: Moderation Appeals

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

Each entry gives the decision, the reason and what was rejected. Nobody was available to answer questions, so entries marked **⚠ Confirm** contain a product or legal choice made here that a lead should check before release.

## What the code does today

These facts were read from the code and shape every decision below.

| Fact | Where | Consequence |
|---|---|---|
| A statement of reasons is written inside the `Reviewable#perform` transaction, *after* the action has run | `app/models/reviewable.rb` (`perform`), `app/models/dsa_statement_of_record.rb` (`record!`) | Messages sent by the action cannot know the decision yet |
| Some messages are sent synchronously inside that transaction (silence PM, revise-and-reject PM, account-deleted email). Others are enqueued, and `Jobs.enqueue` waits for commit | `user_silencer.rb`, `reviewable_queued_post.rb`, `reviewable_action_builder.rb`, `lib/moderation_notice.rb`, `app/jobs/base.rb` | Synchronous senders must be deferred until after commit |
| All appeal lines come from one helper | `lib/dsa/appeal_instructions.rb`, 8 call sites | One place to change |
| Suspended users never become `current_user`: the provider sets it to nil "under no conditions" | `lib/auth/default_current_user_provider.rb` | A default-deny base for appeal mode |
| With no `current_user`, `refresh_session` deletes the auth cookie | same file | Must learn about appeal mode |
| There is no exporter of statements | no consumer of `status: :ready` | "Not reported externally" only needs a separate table |
| `users.suspended_till` and `silenced_till` hold one value each, whichever decision set them | `app/models/user.rb` | Ending one decision's restriction needs a rule for overlaps |
| Hidden posts are soft-deleted by the system after 30 days | `PostDestroyer.destroy_old_hidden_posts` | An overturn on day 60 must also restore the post |
| `Upload` rows are shared by checksum, and local files sit in `public/uploads`, served by nginx | `lib/upload_creator.rb`, `config/nginx.sample.conf` | Case files need their own rows and unguessable paths |
| The secret key base may be generated and kept in Redis | `app/models/global_setting.rb` | Long-lived codes must not be derived from it |
| Category moderators can only use the review queue for their categories | `Reviewable.viewable_by`, `Guardian#is_category_group_moderator?` | Matches spec routing |
| `unsuspend`/`unsilence` by the *system* user does not cancel a penalty in trust level 3 maths | `app/models/trust_level3_requirements.rb` | Overturned penalties must be excluded explicitly |

## R1. Where the feature lives

**Decision**: Core, in the existing `Dsa` namespace (`app/models/dsa`, `app/services/dsa`, `lib/dsa`), with `Dsa::` models on `dsa_*` tables, `Service::Base` services, thin controllers and `ApplicationSerializer` subclasses.

**Rationale**: The PRD says core. DSA reporting, notices and verification already use this layout.

**Alternatives considered**:
- A plugin: appeal mode changes the auth provider, `ApplicationController` and MessageBus set-up, which plugins cannot do safely.
- The JSON:API Kit: its endpoints assume user or key authentication, while case pages also serve accountless parties through a cookie. Extending the Kit needs its owner's approval, and nothing here requires it.

## R2. Case record separate from the statement of reasons

**Decision**: A new `dsa_cases` table with one row per decision. It points at *either* a `dsa_statement_of_records` row *or* a "no action" `dsa_notices` row, enforced by a check constraint. The appeal is a separate `dsa_appeals` row, unique per case.

**Rationale**: "No action" outcomes never enter the statements table, so FR-003 holds by construction, including for any future exporter. The unique key gives "at most one appeal, one outcome" (FR-008).

**Alternatives considered**: Adding columns to the statements table (no-action rows would need filtering out of every present and future consumer); one combined case-and-appeal table (most cases are never appealed, and the state would be ambiguous).

## R3. References

**Decision**: `reference_year` + `reference_number`, rendered `DSA-<year>-<number padded to 6>`. Numbers come from a `dsa_case_counters` row per UTC year, using `INSERT … ON CONFLICT DO UPDATE … RETURNING` as the last write in the transaction.

**Rationale**: Ordered, gapless and rolled back with the decision. Taking the row lock last keeps contention short. Padding is a minimum, so number 1,000,000 needs no special case. Notice receipts are `DSA-<number>`, with no year, so the format alone tells them apart.

**Alternatives considered**: A Postgres sequence per year (gaps, and DDL at new year); `MAX()+1` (races).

## R4. Recording a decision before its message goes out

**Decision**: `Reviewable#perform` opens a `Dsa::DecisionContext` (an `ActiveSupport::CurrentAttributes` class, as `EmberAssets` already uses) before running the action. The context:

1. generates the statement UUID up front,
2. captures the content, category, author, author's email, reporters and who could read the content, *before* the action changes them,
3. is read by `Dsa::AppealInstructions.message_options`, which returns only `dsa_decision_id` when appeals are on.

`record!` then uses that UUID and creates the `dsa_cases` row in the same transaction. Every sender carrying a `dsa_decision_id` is deferred with `DB.after_commit` to a job, `Jobs::DsaDecisionMessage`, which looks the case up **at send time**:

- Case found, and the recipient is its affected member → new appeal text.
- Otherwise → today's email line, or nothing if no address is set.

**Rationale**: The order is fixed without rewriting every action, and rolled-back actions send nothing. The recipient check covers FR-006: authors of replies deleted alongside a post, and accounts in `other_user_ids`, have no recorded decision of their own.

**Alternatives considered**: Recording the statement before the action (its attributes depend on the result); passing an argument through each action (`User::Suspend` and `User::Silence` contracts drop unknown parameters, and plugins override these methods).

**Nested actions**: Deleting a user can call `perform` on another reviewable. The context is a stack, so each decision keeps its own data.

## R5. Decision types, affected member and plugin content

**Decision**: `Dsa::DecisionType.for(reviewable, payload)` maps the statement payload to `post_hidden`, `post_removed`, `post_rejected`, `post_edited`, `silenced`, `suspended`, `account_deleted`, `no_action` or `other_decision`. `Reviewable` gains two overridable methods: `dsa_affected_user` (default `target_created_by`, captured before the action) and `dsa_decision_appealable?(action_id)` (default true).

**Rationale**: Plugin reviewables record statements too. The chat reviewable returns false when only a message was removed, so that decision has a reference and a register entry but no deadline and keeps the email line (FR-001 with FR-006). Its suspensions and silences remain appealable. The AI tool reviewable must override `dsa_affected_user`, because its target is a tool action.

**Alternatives considered**: Matching on `decision_facts` text (fragile).

## R6. Access codes and what the decision message contains ⚠ Confirm

**Decision**: A code is 16 Crockford base32 characters (80 random bits), shown as `XXXX-XXXX-XXXX-XXXX`, and unique to one party of one case. Only its SHA-256 digest is stored. The private link carries the code in the URL **fragment**: `/appeals/DSA-2026-000123#code=…`.

When appeals are on, a recorded decision always produces a dedicated **email** (`DsaCaseMailer`) with reference, deadline, private link and typed code. The code is created while the email is rendered and never appears in job arguments. The **on-site private message** has the reference, deadline and case link, and says that the code is in the email and that a new one can be issued on the case page.

**Rationale**: FR-005 wants the code in every message, and FR-014 forbids codes that can be read back from the site's data. A private message is stored site data that staff can read, so both cannot hold for the on-site copy. The emailed copy is the one people forward, and it is complete. A signed-in member does not need the code. Fragments never reach server logs, referrers or link scanners' requests.

**Alternatives considered**:
- Code in the private message: any moderator who can read it, including the original decision-maker, could join as a "representative".
- Deriving the code from the application secret: every code dies when that secret changes, which happens on sites where it lives in Redis.

**Consequence**: The dedicated email ignores email notification preferences, because it is a legal notice. The private message's own notification email is suppressed to avoid duplicates.

## R7. Decisions that send no message today ⚠ Confirm

**Decision**: When appeals are on and an action records an appealable decision without sending its author anything (keep hidden, keep deleted, edit, plain reject, profile content removed), send one generic `moderation_decision_recorded` message through the path in R4.

**Rationale**: A deadline that starts without the member knowing makes the right to appeal empty. Posts hidden automatically by flags are the common case: the member was messaged before any decision existed, and staff confirmed it later.

**Alternatives considered**: Relying on My appeals alone. That meets the letter of FR-005 but not its purpose. If product disagrees, removing one step in `Reviewable#perform` drops it.

## R8. Case thread storage

**Decision**: A dedicated `dsa_case_messages` table. Text is cooked with `PrettyText.cook` using a restricted feature list: no mentions, hashtags, quotes with avatars, oneboxes or upload markdown.

**Rationale**: FR-026 lists surfaces the thread must never reach: search, activity, feeds, notifications, webhooks and more. Posts and private messages are wired into all of them, including plugins, and admins can read any private message. A separate table reaches none of them. It also makes three requirements simple: silenced members can post (nothing calls `PostCreator`), accountless parties can post without a staged user, and there is no edit history to leak.

**Alternatives considered**: A private message (every surface would need its own exclusion, now and in future plugins); chat (a plugin).

**Cost**: A small composer and message list instead of the topic view. `DEditor` provides the editing surface, with its mention, hashtag and upload features turned off.

## R9. Evidence files

**Decision**: Files still go through `UploadCreator`, so type, size, SVG cleaning, metadata stripping and plugin scanning hooks apply. A new `private_file: true` option makes it (a) skip checksum de-duplication, (b) use a random 160-bit name, and (c) set `secure: true`, so S3 objects get the private ACL or tag. Files are served only by `GET /appeals/:reference/files/:id`, after the case access check, with `Content-Disposition: attachment` and `nosniff`, except raster images. The storage URL is never sent to a client.

`UploadSecurity` and `UploadsController` learn that an upload referenced by `Dsa::EvidenceItem` stays secure, even with `secure_uploads` off, and is never served by the generic endpoints.

**Rationale**: Reuses every existing check. On S3, privacy is enforced by the bucket. On local storage nginx serves `public/uploads` directly, so protection there rests on an unguessable path that is never disclosed. `UploadReference` protects files from the orphan clean-up.

**Alternatives considered**: A new private directory (Docker installs persist only the uploads and backups paths, and existing sites would not have the nginx rule); storing bytes in Postgres (backup size); requiring `secure_uploads` (S3 only).

**Residual risk**: On local storage, someone with database or disk access can obtain a working URL. They already have the file.

## R10. Appeal mode for suspended members

**Decision**: Keep `current_user` **nil** for suspended members everywhere. The provider additionally exposes `appeal_user`, set only when the request has a valid browser session token (no API key, user API key, shared session or impersonation) and `Dsa::AppealMode.active_for?(user)` is true *now*. Then:

- `ApplicationController` prepends `enforce_appeal_mode`: with an `appeal_user`, any action not on an explicit allowlist is refused, with 403 for JSON and a redirect to My appeals for page loads.
- MessageBus refuses the connection when `appeal_user` is set. Case pages poll instead (R11).
- `refresh_session` rotates the token for `appeal_user` rather than deleting the cookie.
- Only the appeals controllers read `appeal_user`.

**Rationale**: Everything else in core and plugins sees a signed-out visitor, so a forgotten endpoint fails closed. Staff, group and trust-level privileges cannot exist because no `Guardian` is built for the member. State is computed per request, so an overturned suspension restores normal access on the same token (FR-041, FR-042), and a member with nothing left to appeal is signed out by the existing cookie deletion.

**Alternatives considered**: Returning the user with a flag (every `current_user` check in core and all plugins would have to remember it); a separate session type (normal access could not return without signing in again).

**Sign-in**: `login_error_check` and the social login equivalent stop refusing a suspended member only when appeal mode applies. IP, approval, activation and second-factor checks run as before. `log_on_user` then sets `appeal_user` instead of `current_user`, drops any pending `sso_payload` and skips replayed anonymous actions, so the session cannot sign in to other sites (FR-040). The `one_time_password` endpoint stays refused because it is a hand-off from an API key, not a usual sign-in method.

**Proof (SC-008)**: A request spec walks every route in the application, including plugins, and fails if any action outside the allowlist answers a session in appeal mode.

## R11. Live updates

**Decision**: The case page polls `GET /appeals/:reference/updates?after=<event id>` every 20 seconds while visible. No MessageBus channel, typing indicator or presence.

**Rationale**: Accountless parties have no MessageBus identity and appeal mode blocks it. One mechanism for everyone means no channel whose membership could leak (FR-060).

**Alternatives considered**: MessageBus for members and polling for others (two paths to secure, little benefit at this pace).

## R12. Accountless access

**Decision**: A new Redis-backed `Dsa::CaseVerification` follows `Dsa::NoticeVerification` but uses its own key prefix and binds each code to `purpose + reference + email`. Codes last 30 minutes, are single-use and allow 5 attempts. Success creates a `dsa_case_accesses` row and a per-case cookie holding a random token. The cookie is encrypted, `HttpOnly`, `SameSite=Lax`, scoped to `/appeals/<reference>` and lasts 30 days. Only the token's digest is stored.

The request-code step always answers 202 and always sends an email if within limits. The verify step returns one identical 422 for unknown reference, wrong access code, unmatched address or wrong email code.

**Rationale**: Separate prefixes and binding meet FR-016 in both directions. Always sending means the *presence* of an email reveals nothing. Database rows allow immediate revocation (FR-017, FR-020).

**Rate limits**: Own keys, never `dsa-notice-*`: 5 per hour per address, 10 per hour per IP address, 30 failed attempts per hour per case. When the per-case limit is reached, requests with *invalid* credentials get the generic failure and valid ones still work, so an outsider cannot lock parties out using a public reference.

**Alternatives considered**: Sending a code only when details match (an attacker with their own mailbox would learn whether they do); a signed stateless cookie (cannot be revoked).

## R13. Who can read what

**Decision**: One class, `Dsa::CaseViewer`, resolves the request into exactly one role: `affected_member`, `notice_submitter`, `representative` or `reviewer`, with their permissions. Party and reviewer responses use **different serializer classes** (`Dsa::PartyCaseSerializer`, `Dsa::ReviewerCaseSerializer`) with no shared parent holding identities. Being a party wins over being staff.

**Rationale**: With one serializer and conditional attributes, a missed condition leaks a moderator's name. With two, the party version has no such field to leak. An admin who is a party must not see internal notes about their own case (FR-061).

**Alternatives considered**: `include_*?` conditions on a shared serializer.

**Read permission for evidence** (`Dsa::EvidenceVisibility`): a member's normal `Guardian`, ignoring their suspension. For a *suspended staff member* it uses signed-out permissions plus their own posts, because FR-040 removes staff powers. Accountless parties are signed-out visitors. The post is always captured on the server, and each viewer's version is decided when it is shown.

## R14. Independence and routing

**Decision**: `dsa_cases` stores `decision_maker_ids` and `reporter_ids` as arrays. `Dsa::ConflictOfInterest.for(case, user)` combines them with the person who confirmed the rule, all parties, and any party or notice whose email belongs to the user. It is checked when listing eligible reviewers, on pick-up, assignment and reassignment, on replying, and again inside the locked decision transaction. There is no admin exemption.

Routing (`Dsa::AppealRouter`) tries the category team (content decisions only, with category moderation and category review on), then the appeals group, then admins. It takes the first level with an eligible, active, unsuspended person who can see the category. An hourly job re-routes open appeals whose team has nobody eligible left and alerts admins.

**Rationale**: Arrays keep the answer correct after staff changes and record deletions. Conflicted staff can still *read* a case they could otherwise see, as the spec scenario implies ("when they view the case"), unless they are a party.

**Picking up is not a lock**: Any eligible reviewer may decide, and the page warns when someone else holds the case. This is what the simultaneous-decision scenario needs.

## R15. Applying outcomes

**Decision**: `Dsa::Appeal::Decide` locks the appeal row, re-checks eligibility, records the outcome once and commits. It then enqueues `Jobs::DsaApplyAppealOutcome`, which runs `Dsa::ApplyOutcome` in one transaction: lock the appeal, return if `applied_at` is set, lock the user or post, apply, set `applied_at`. Effects run as the **system user**. A five-minute scheduled job re-enqueues unapplied outcomes for 24 hours, then marks the appeal as needing attention and alerts admins.

**Suspension and silence** (`Dsa::RestrictionLedger`): each case stores the restriction it imposed (kind, start, end, `user_history_id`). To apply:

1. If a later penalty or a manual lift has replaced this case's restriction, change nothing and record "nothing to apply".
2. Otherwise the new end is the latest end among the member's *other* recorded, un-overturned, un-lifted decisions of the same kind that is still in the future, or none.
3. For Modify, use the later of the reviewer's date and step 2.
4. Never exceed the current end.

**Posts**: Compare the post's current state with the one recorded at the decision. If it was later moderated or deleted by its author, there is nothing to apply. A post soft-deleted by the 30-day hidden-post clean-up counts as a result of the hiding, so it is recovered *and* shown. For "removed → hidden", the post is recovered and hidden in one transaction so it never appears publicly, using a new `notify_author: false` option on `Post#hide!`. The clean-up skips posts hidden this way, since otherwise the outcome would silently become a removal.

**Rationale**: Separating record from effect gives "one decision" and "applied at most once" independently. Acting as the system user keeps the reviewer's name out of events, webhooks and logs a party might see, and gives a category reviewer no powers of their own (FR-047). The staff action log names the reviewer.

**Silent changes**: Modify writes `suspended_till` or `silenced_till` directly, logs it and re-enqueues the expiry job. It does not call `UserSuspender` or `UserSilencer`, which send messages (FR-055).

**Alternatives considered**: Applying inside the decision transaction (a failure would undo the recorded decision); clearing the restriction outright (would end another decision's suspension).

## R16. Overturned decisions no longer count

**Decision**: Add nullable `user_histories.overturned_at`, set on the penalty's row. Exclude such rows in `TrustLevel3Requirements#penalty_counts`, `User#number_of_silencings` and `#number_of_suspensions`. For content decisions, exclude posts and reviewables with an overturned case from flagged-post and rejected-post counts. Staff views show an "Overturned on appeal" label.

**Rationale**: FR-056 needs both the mark and the arithmetic. Reporters' accuracy scores are left alone: the spec is about the affected member.

**Alternatives considered**: Deleting the history row (destroys the audit trail).

## R17. Notices

**Decision**: `dsa_notices` gains an outcome (`no_action`, `action_taken`), who closed it and when, plus a join table to cases for "action taken". The controls appear on the notice's private message for members of the notice group and admins. `Dsa::ReportedContent.resolve(url)` finds a local post, topic (its first post) or user profile.

Whether the submitter could read the content is worked out from their account if the notice's email belongs to one, otherwise as a signed-out visitor. For "no action" it is evaluated at closing. For "action taken" it uses the readability recorded with the decision.

Overturning "no action" calls `needs_review!` with the **system user** as reporter and adds a review note linking the case. Going around `PostActionCreator` avoids auto-hiding and flag messages, so the author learns nothing. If the URL did not resolve, the case is flagged for staff follow-up.

**Rationale**: Follows FR-003 and FR-004 without touching the notice message, which holds personal data.

## R18. Backfill

**Decision**: The pre-deploy migration that creates the tables also inserts one case per existing statement in SQL, numbered by `created_at` within each year, with counters set to match. A `db/post_migrate` step repeats the insert for statements written by old code during the deploy. Decision-makers are everyone in the review item's transition history, its score reviewers and the classifier. Content is the closest available version and is flagged `snapshot_exact: false`.

**Rationale**: The statements table dates from October 2026, so it is small. Numbering in the migration, before new code starts, keeps references in order. The rare statement from the deploy gap gets the next free number, a slight departure from strict order.

**Limit**: Accounts deleted before this release have no captured address and were never sent a code, so their former owners cannot join online. Admins can still see these cases.

## R19. Settings

| Setting | Type | Default | Notes |
|---|---|---|---|
| `moderation_appeals_enabled` | bool, client | false | Validator requires `dsa_reporting_enabled`; `requires_confirmation: simple_on_disable` with text about open cases |
| `moderation_appeals_group` | group | 2 (moderators) | Description states that members can lift suspensions and silences |
| `moderation_appeals_category_review` | bool | true | Used only with category moderation |
| `moderation_appeals_window_days` | integer | 180 | `min: 180` |
| `moderation_appeals_register_enabled` | bool, client | true | |
| `moderation_appeals_dispute_settlement_links` | objects (name, url) | [] | URL validated as http(s) |

`validate_dsa_reporting_enabled` also refuses to switch reporting off while appeals are on. Site settings are already admin-only (FR-068).

Case *recording* runs whenever DSA reporting is on, whatever the appeals setting, so that decisions made before appeals are enabled have exact snapshots. It is invisible to users (FR-071).

## R20. Register, export and dashboard

**Decision**: A paginated JSON endpoint and Ember page over `dsa_cases` left-joined to `dsa_appeals`, selecting only the seven allowed columns. The admin CSV uses the same query object. Cells beginning with `=`, `+`, `-`, `@`, tab or carriage return are prefixed with an apostrophe. The dashboard uses the existing admin reports framework: appeals filed, percentage overturned and median days to decision, each by decision type.

**Rationale**: One query object is what makes the export match the register (US7). "Days to decision" runs from filing to decision.

## R21. Case file

**Decision**: A single HTML attachment rendered on the server from the **party serializer's** output. Message text is included as escaped source rather than cooked HTML, with `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'` as both header and meta tag.

**Rationale**: Using the party serializer means the file cannot show more than the page. Escaped text cannot run code (FR-064).

**Alternatives considered**: PDF (new dependency); plain text (poor for legal teams).

## R22. Retention and erasure

**Decision**: A daily job erases party emails and revokes their access 180 days after the decision, or after the window closes if no appeal was filed. A hook on real destruction of a `Post` (not soft deletion) blanks its text in snapshots and evidence. `UserAnonymizer`, `UserMerger` and `UserDestroyer` update or detach case records.

⚠ **Confirm** the 180 days with legal, as the spec already asks.

## R23. Frontend

**Decision**: Ember routes under `/appeals` and `/review/appeals`, built from ui-kit and FormKit, with plain `ajax` calls. In appeal mode the server preloads `appealMode`, and `application.gjs` renders a separate `AppealModeLayout` instead of header, sidebar, footer navigation and plugin outlets. Drafts are saved on the server per party.

**Rationale**: The client layout is a convenience only, since R10 enforces the rules. Server drafts work for both members and accountless parties and leave nothing readable on a shared computer.

**Alternatives considered**: The existing `Draft` model (needs a user account); WarpDrive models (case data is not shared with other pages).

## Unknowns resolved

No `NEEDS CLARIFICATION` items remain. Three points await confirmation but do not block work: R6 (code only in the email copy), R7 (extra message for silent decisions) and R22 (retention period).
