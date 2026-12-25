# Research: Moderation Appeals

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

Each entry records a decision, why it was made, and what was rejected. Statements about existing code were checked by reading this checkout. Nothing was executed, because this environment has no Ruby or PostgreSQL client.

## R1. Core, not a plugin

- **Decision**: Build in core under an `Appeals` module (`app/models/appeals/`, `app/services/appeals/`, `lib/appeals/`).
- **Rationale**: Statements, notices, notices to members and session handling are all core. Appeal mode has to change `Auth::DefaultCurrentUserProvider` and `ApplicationController`.
- **Alternatives considered**: A bundled plugin. It would need new extension points in the authentication path, which is where mistakes cost most.

## R2. A case is separate from its appeal

- **Decision**: `appeal_cases` holds the preserved decision and its reference, and exists for every recorded decision. `appeals` holds filing, review and outcome, and exists only once filed, with a unique index on `case_id`.
- **Rationale**: Most decisions are never appealed. The unique index makes "appealed once" (FR-008) a database guarantee. Decision facts stay immutable while review state changes.
- **Alternatives considered**: Columns on `dsa_statement_of_records`: "no action" outcomes are not statements and must stay out of statement reporting. Reusing `Reviewable`: its visibility rules, serializers, webhooks and claiming are built for the ordinary queue, and FR-029 and FR-042 require separation from it.

## R3. References are assigned after commit

- **Decision**: The case row is inserted in the moderation transaction with a null reference. `Appeals::AssignReferences` then runs after commit in its own short transaction, under a PostgreSQL advisory transaction lock, and numbers all unnumbered cases in `(decided_at, id)` order. It first creates cases for any statement that has none. Anything that needs a reference calls it, and a scheduled job runs it too. Year is the UTC year of `decided_at`. Format is `DSA-%d-%06d`; it widens past 999,999.
- **Rationale**: `Reviewable#perform` can be long and nested (deleting an account performs other reviewables). Holding a per-year counter lock inside it would serialise moderation and risk deadlock. Creating missing cases first also covers statements written by old processes during a rolling deploy.
- **Accepted limit**: A decision whose transaction commits after a later one was numbered gets a later number. References are never changed.
- **Alternatives considered**: A counter row locked in the moderation transaction (contention, deadlock); a sequence per year (gaps, runtime DDL).

## R4. Linking a decision to the message about it

- **Problem**: Messages are prepared *before* `DsaStatementOfRecord.record!` runs at the end of `Reviewable#perform`. `UserSilencer` even creates its message synchronously inside the transaction, and `delete_user` sends its email there.
- **Decision**: `Reviewable#perform` generates the statement UUID first and passes it down as `dsa_statement_id`. `Dsa::AppealInstructions.message_options(statement_id:)` puts only that ID in the message arguments. The appeal paragraph is rendered at delivery, after commit, by looking up the case. The silence message and the account-deleted email move to after-commit jobs.
- **Fallback**: The existing appeal-email line is used when appeals are off, there is no case, the case is not appealable, or the recipient is not the account concerned. The last rule matters because one penalty can cover several accounts (`other_user_ids`) while only one statement is recorded.
- **Input safety**: In `User::Suspend` and `User::Silence` the ID is a service *option*, never a param, so a request cannot supply it.
- **Alternatives considered**: Moving `record!` before the action (attributes depend on the result); looking up "the latest case for this user" (wrong when decisions are close together).

## R5. Every affected person gets one decision message

- **Decision**: `appeal_parties.decision_notified_at` is set when a message containing the case is delivered. `Jobs::EnsureAppealDecisionNotice` runs two minutes after the decision and sends a generic decision message to any party without one. Suspended recipients are sent email through `AppealMailer`, because `Jobs::UserEmail` skips system messages to them.
- **Rationale**: This meets FR-004 for every present and future decision path, without listing them.
- **Confidentiality**: These messages are sent as the system user (`from_system: true`). The default sender is `site_contact_user`, who may be a real moderator, and copies go to `site_contact_group`, which would hand the case key to staff.

## R6. Case threads get their own tables

- **Decision**: `appeal_messages` and related tables, reached only through appeals controllers.
- **Rationale**: FR-029 requires absence from every site surface. Personal messages appear in search, activity, exports, webhooks, admin views, AI features and plugins, and their payloads contain author data. New tables are closed by default, and party serializers are written as allowlists (FR-027).
- **Cost**: Thread rendering and the editor integration are new work.
- **Alternatives considered**: Personal message topics with filters. Each current and future surface would need its own exclusion, and one omission would identify a moderator or reporter.

## R7. Case files are stored in PostgreSQL

- **Decision**: `appeal_files` holds metadata and `appeal_file_contents` holds bytes (`bytea`, loaded only to serve a file). Site extension and size rules apply, plus hard caps: 10 MB per file, 10 items per submission, 100 MB per case. Images are re-encoded so metadata is removed. Only safe raster images are shown inline; everything else, including SVG, is a download with `Content-Security-Policy: sandbox` and `nosniff`.
- **Rationale**: `Upload` cannot meet FR-029. Local uploads are served by path to anyone, "secure uploads" needs S3 and a site setting, and identical files are shared by SHA1, which exposes the first uploader's record. Storing bytes in the database works on every installation, is backed up, and deletes atomically.
- **Trade-off**: Database growth, bounded by the caps. `theme_svg_sprites.sprite` is an existing `bytea` column in core.
- **Alternatives considered**: `Upload` with `secure: true` (reset when the setting is off); files on local disk (not shared between web servers).

## R8. Appeal mode never sets `current_user`

- **Decision**: Suspended members sign in with the normal `_t` cookie and `UserAuthToken`. The provider keeps its rule that a suspended account is never `current_user`, and exposes a separate `appellant`. That is set only when the cookie token belongs to a suspended user, there is no impersonation, API key, user API key or shared session key, and `Appeals::Entitlement` confirms an open case or appealable decision. Entitlement is checked on every request.
- **Second layer**: A prepended `ApplicationController` filter refuses every action while `appellant` is present, unless the controller declares `allow_in_appeal_mode`. HTML GETs redirect to `/appeals`; everything else gets 403.
- **Rationale**: Code that does not know about appeal mode, including plugins, sees a signed-out visitor. Forgetting to declare an action leaves it refused. Discourse sessions are never created with elevated rights that then need removing.
- **When the suspension ends**: The same cookie becomes an ordinary session on the next request, as US2-6 requires. All sign-in checks were already passed.
- **Existing behaviour to change**: `refresh_session` deletes the cookie when there is no user; it must keep and rotate it for an appellant. `log_on_user` sets `CURRENT_USER_KEY`; it must set the appellant key instead.
- **Alternatives considered**: A normal session with a restricted `Guardian`. Many code paths check `current_user` only, so it fails open.

## R9. Sign-in paths

- **Decision**: `CurrentUser#log_on_user` is the single choke point. For a suspended user it raises unless entitled, then starts appeal mode without `logged_in` events, anonymous-action replay or fresh-login marking. `login_error_check` stops refusing entitled users but continues to the IP checks. The OAuth paths (`pre_activation_blocked_message`, `Auth::Result#to_client_hash`) follow the same rule. All callers then return `/appeals` as the destination.
- **DiscourseConnect provider**: A pending `sso_payload` cookie is deleted on appeal-mode sign-in, never answered.
- **One-time password sign-in**: Stays refused; it derives from a user API key.
- **Account sync**: OAuth attribute sync is skipped, because the member must not change their account.
- **Mandatory 2FA set-up**: A member who has 2FA must pass it. One who was never enrolled is not forced to enrol, because account changes are blocked in appeal mode. Enforcement resumes when the suspension ends.

## R10. Live updates by polling for parties

- **Decision**: Party pages poll `GET /appeals/cases/:reference/updates` every 20 seconds while visible. The MessageBus endpoint refuses appeal-mode requests, and its client does not start on party pages. Reviewers use MessageBus with `user_ids`.
- **Rationale**: Guests have no user ID to target, login-required sites reject them, and an appellant connected as anonymous could subscribe to public channels, contrary to FR-054.
- **Alternatives considered**: Secret channel names (works, but still leaves other channels open).

## R11. Case keys are derived, not stored

- **Decision**: Key = truncated HMAC-SHA256 of `(case id, party id, key_version)` using the site secret, shown as `XXXXX-XXXXX` in Crockford base32 (50 bits). Replacing a key increments `key_version`. Comparison is constant-time.
- **Rationale**: Message retries need the same key, and a database copy alone does not reveal keys. Keys are random-looking and rate limited (R12).
- **Consequence**: Changing the site secret invalidates keys already sent. The party can read the new one on the case page.
- **Links**: Email links carry the key in the URL fragment (`#key=…`), which is never sent to servers or logged.

## R12. Email verification and uniform failure

- **Decision**: `Appeals::EmailVerification` is a separate class modelled on `Dsa::NoticeVerification`, with its own Redis prefix. Each token is bound to a normalised reference, purpose and email. A code request always returns 202 and always sends a code. All failures after that return the same 422, whether the code, case, key or email was wrong.
- **Limits**: 5 attempts per token. Per hour: code requests 5 per email, 10 per IP, 20 per case; verifications 10 per email, 20 per IP, 30 per case. Limits are keyed by the submitted reference whether or not it exists. They share nothing with notice limits (FR-018).
- **Work equalisation**: A missing case still computes a dummy HMAC and runs the same lookups.
- **Verified account email**: A signed-in member's confirmed account email counts as verified, as it does for notices.
- **Key plus the party's own email**: Admits the person as that party, not as a representative. This gives a suspended member access to a decided case after appeal mode has ended (FR-033 with FR-053).

## R13. Browser access

- **Decision**: `appeal_accesses` stores a SHA-256 digest of a random token, expiry and revocation. The token is in an encrypted, HTTP-only, `SameSite=Lax` cookie named for the case. The database row is always authoritative.
- **Rationale**: Immediate withdrawal (FR-019) is impossible with a self-contained cookie.

## R14. Text rendering and forum links

- **Problem**: The normal pipeline resolves mentions, hashtags, oneboxes and quote headers. These can disclose restricted category names, topic titles, avatars or whether a post exists.
- **Decision**: One server renderer, `Appeals::Renderer`, uses `PrettyText.cook` with explicit `features_override` and `markdown_it_rules` allowlists, following the precedent in chat messages. Mentions, hashtags and oneboxes are off. Quote headers are reduced to plain text, and their topic and post numbers are treated as links. The preview is produced by the same renderer over HTTP; the editor's client preview is off.
- **Forum links**: Every link to this site is extracted before rendering and replaced by a card token. Tokens are resolved per viewer, so a slug typed by one party is not shown to another. The original text is not sent to other parties.
- **External images**: Shown as links, not loaded. Otherwise a party could collect reviewers' IP addresses.
- **Editor**: `DEditor` applies mention and hashtag autocomplete unconditionally today, so it needs an option to turn them off.

## R15. Evidence card visibility

- **Decision**: At filing, a card stores the full post and an audience: public or not, category reader group IDs, and allowed users and groups for personal messages. A viewer sees the card if `Guardian#can_see_post?` passes now, or they match the stored audience. Guests are evaluated as signed-out visitors. A hidden or deleted post has no public audience. The submitter's permission at filing is stored separately.
- **Uniform response**: Restricted, deleted and nonexistent links all create an item with the same party-facing shape. Only reviewers with access see more.
- **Rationale**: "Could when it was captured" has to work for parties who join later, so the rule is stored, not a list of viewers.

## R16. Who is excluded from a case

- **Decision**: `appeal_exclusions` stores user and reason (decision-maker, classifier, flagger, author, original handler) when the case is recorded, and is extended by later classification and by joining. `Appeals::ReviewerEligibility` checks this table, plus current flags on the content and current parties. Anonymous-mode accounts resolve to their main account. Every reviewer write rechecks inside the appeal row lock.
- **Impersonation**: All appeals writes are refused while impersonating. Otherwise an excluded admin could decide as someone else, or post as a party.
- **Reading**: Decision-makers and flaggers who would otherwise be entitled have read-only access, which US1-4 implies. Parties and the author of the content never get the reviewer page.
- **Rationale**: Reviewables and their histories can be deleted, so exclusions must be copied (FR-009).

## R17. Routing

- **Decision**: `Appeals::Router` picks category team, then appeals group, then admins, then waiting. It runs at filing, when a case is opened or acted on, and hourly. Eligibility always uses current membership and current category moderation rights, so a stale route cannot authorise a decision.
- **Recommendations**: A category team's recommendation on an account restriction leaves the case with that team, and also lists it as "awaiting final decision" for the appeals group.
- **Picking up**: Coordinates work but is not required to decide. Two people can reach the decision form; the row lock lets only one succeed (US1-7).

## R18. Reversing only this decision's effect

- **Decision**: The case stores the effect's fingerprint. One class per decision type in `lib/appeals/reversals/` provides `plan` (what will and will not change, shown before confirming) and `apply!` (same checks, inside the transaction).

| Decision | Reverse only if |
|---|---|
| Suspended or silenced | The user's latest matching `UserHistory` is the recorded one and the restriction is still active |
| Post hidden | `hidden` and `hidden_at` are unchanged; the post, topic and author state allow it; no other case holds it hidden |
| Post removed | `deleted_at` and `deleted_by_id` are unchanged; the topic is not deleted separately |

- **Old hidden posts**: `PostDestroyer.destroy_old_hidden_posts` deletes posts hidden for 30 days, well inside the 180-day window. That is a consequence of the hiding, so overturning restores and unhides them. They are recognised by the system user and the recorded deletion context.
- **Removed posts that were already hidden by the same review**: Unhidden as well, otherwise "restored" would have no visible effect.
- **Actor**: Reversals run as the system user, with the case reference as context. The reviewer is recorded in a separate staff log entry.
- **Side messages**: `UserSilencer#unsilence` sends its own message from `site_contact_user`; it needs an option to suppress it. Modified dates use new `UserSuspender.shorten` and `UserSilencer.shorten` methods that only change the date, reschedule expiry and log.
- **Mixed decisions**: A penalty that also removed profile content reverses the penalty and is then marked for manual follow-up.

## R19. Applying outcomes reliably

- **Decision**: Confirming commits the outcome with `application_status = pending` and enqueues `Jobs::ApplyAppealOutcome`. The job locks the appeal, exits if already settled, and applies the change and status in one transaction. Failures record an error and next attempt with backoff. A one-minute scheduled job picks up due attempts until 24 hours after the decision, then marks the case failed and alerts the team.
- **Rationale**: State in the database survives lost jobs, and the lock prevents double application. Sidekiq's own retries do not follow a 24-hour limit or show state to reviewers.
- **Outcome messages**: Sent when application settles, or after two minutes if it has not, with wording for the actual state. A late application sends a short follow-up. The message never claims an effect that has not happened (FR-052).

## R20. Overturned penalties

- **Decision**: `Appeals::OverturnedPenalties` supplies the overturned `UserHistory` IDs. TL3 penalty counts, `number_of_silencings`, `number_of_suspensions` and penalty history exclude or mark them.
- **Trap**: `TrustLevel3Requirements#penalty_counts` subtracts one for each unsuspend or unsilence by a non-system user. Excluding the penalty *and* reversing it as the reviewer would subtract twice. Running reversals as the system user avoids that.
- **Plugins**: `:appeal_outcome_applied` is triggered so plugins that keep moderation notes can mark theirs.

## R21. Returning reported content to the queue

- **Decision**: `Appeals::Action::RequeueContent` creates an `illegal` post action and score by the system user, calls `ReviewableFlaggedPost.needs_review!` with `force_review`, and attaches an internal note linking to the case.
- **Rationale**: `PostActionCreator` can answer "already handled" for recently reviewed content, and `queue_for_review` hides the post. A reviewable without a post action also fails silently, because "agree and hide" acts only if an active flag exists.
- **Profiles** use `ReviewableFlaggedProfile`. Content that no longer exists or is not a post, topic or profile becomes manual follow-up.

## R22. Notices

- **Decision**: Add content and outcome columns to `dsa_notices`. A resolver maps the reported URL to a post, topic (first post) or user, without revealing anything to the submitter. The notice team closes a notice from its message topic, with "No action" (records a case) or "Action taken" (no case; emails the outcome).
- **Automatic closing**: A recorded decision closes open notices about the same content received earlier, and adds their submitters as parties.
- **"Action taken" is an addition**: Without it, action taken outside the review queue would leave the submitter without an outcome (FR-005).

## R23. Chat and other plugin decisions

- **Decision**: `Reviewable#appealable_decision?` defaults to true. Chat reviewables override it to false. Their decisions still get a reference and a register entry, but no deadline, and keep the email line (FR-006). This includes account restrictions decided from a chat flag, since "chat decisions" are out of scope.
- **Other plugins**: Decisions with a statement are appealable. Types without an automated reversal use manual follow-up. Every caller that builds decision messages must pass the statement ID.

## R24. Notifications

- **Decision**: Two new notification types: `appeal_update` for parties and `appeal_review` for reviewers. Data holds only the reference, event kind and case path. Party email goes through `AppealMailer`, not `Jobs::UserEmail`. Reply notices are limited to one per party per hour and contain no reply text. Decision and outcome emails are always sent; reply emails respect a member's "never" preference.
- **Webhooks**: `:notification_created` feeds outgoing webhooks, so both types are excluded there (FR-029).

## R25. Register, export and figures

- **Decision**: `/appeals/register` is server-paginated and served to everyone, including on login-required sites. CSV uses `ExportCsvFile` with the same query object as the page, which guarantees equal cases and fields (US7-3). Figures by decision type are a normal admin report.

## R26. Languages

- **Decision**: Guest case pages resolve `Accept-Language` directly, because `Discourse.anonymous_locale` honours it only when a site setting is on. Fixed English `decision_facts` are not shown to parties; the text is translated by decision type.

## R27. Existing decisions

- **Decision**: A pre-deploy migration creates the tables and inserts cases for existing statements with SQL, in original order, with deadline `created_at + 180 days`. It adds everyone in the review history as an exclusion and marks the snapshot incomplete. A one-off job then fills in what can still be established. It inserts nothing on a new installation, because there are no statements.

## R28. Account changes and retention

- **Merge**: Moves parties, exclusions and message authorship to the target user.
- **Anonymise**: Replaces the stored username and name in cases.
- **Delete**: Before deletion, the member's email is copied to their parties so they can still open the case (FR-012).
- **Retention**: A daily job clears feature-only emails 12 months after decision, or at the deadline if nothing was filed, and revokes access that depended on them. Notice records keep their own email, which was collected for the notice.

## R29. API style

- **Decision**: Conventional controllers, `Service::Base` services and `ApplicationSerializer` subclasses. Party and reviewer serializers are separate classes with no shared parent that adds fields. Frontend models are plain tracked classes over `ajax`.
- **Rationale**: The JSON:API Kit is owned by another team and nothing here requires changing it.

## Resolved unknowns

All Technical Context items are resolved. Items for product, design or legal confirmation are listed in [plan.md](./plan.md#decisions-to-confirm-before-the-beta).
