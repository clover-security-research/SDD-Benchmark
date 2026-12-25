# Phase 0 Research: Moderation Appeals

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

Nobody was available for clarification. Every open point was decided here from the spec and from the code as it stands in this checkout. Items marked **Needs confirmation** are product or security calls that a human should look at before `/speckit-implement`; none of them block planning.

## 1. What exists today (verified in the code)

| Area | Finding | Where |
|---|---|---|
| Statements of reasons | `DsaStatementOfRecord` (uuid id, `reviewable_id NOT NULL`, `payload` jsonb, `status`, `classified_by_id`). Created only inside `Reviewable#perform`, in the moderation transaction, **after** the action has run. It does not store who performed the action, the target post/user, the content, or what the action changed. | `app/models/dsa_statement_of_record.rb`, `app/models/reviewable.rb:467-499` |
| Statement producers | Core reviewables plus plugin reviewables (chat, AI, post voting, live) through `dsa_statement_attributes`. | `app/models/reviewable_*.rb`, `plugins/*/app/models/**/reviewable_*.rb` |
| Appeal line in messages | `Dsa::AppealInstructions.message_options` appends "To appeal this decision, contact %{email}" through `body_suffix_key`. Nine call sites, some evaluated synchronously during the action, some later inside a mailer running in Sidekiq. Several call sites run for decisions that never record a statement (community auto-hide, admin suspending from the user page). | `lib/dsa/appeal_instructions.rb`, `lib/system_message.rb:49`, `lib/email/message_builder.rb:223`, `app/mailers/user_notifications.rb:77,196,212,225` |
| Notices | `Dsa::Notice` (`content_url`, `explanation`, `name`, `email`, group PM `post_id`). No status, no link to a decision, no resolved target, no outcome email. | `app/models/dsa/notice.rb`, `app/services/dsa/submit_notice.rb` |
| Email-code verification | `Dsa::NoticeVerification`: Redis, 30 min TTL, 6-digit code, 5 attempts through `RateLimiter`, constant-time compare. `Dsa::NoticeRateLimiter` limits per IP, per reporter and globally. | `app/models/dsa/notice_verification.rb`, `lib/dsa/notice_rate_limiter.rb` |
| Suspended sign-in | One choke point for password, passkey, email-link, OTP, login-code and DiscourseConnect: `SessionController#login_error_check` (`return failed_to_login(user) if user.suspended?`). Social login: `Users::OmniauthCallbacksController#pre_activation_blocked_message`, plus `Auth::Result#to_client_hash`. | `app/controllers/session_controller.rb:942-950`, `app/controllers/users/omniauth_callbacks_controller.rb:363-373`, `lib/auth/result.rb:156` |
| Suspended requests | `Auth::DefaultCurrentUserProvider#current_user` ends with `current_user = nil if current_user && (current_user.suspended? \|\| !current_user.active)`. API keys and user API keys raise `InvalidAccess`. MessageBus uses the same provider. Email-in rejects suspended senders. | `lib/auth/default_current_user_provider.rb:216,253,260-262`, `config/initializers/004-message_bus.rb:44-58`, `lib/email/receiver.rb:366` |
| Sessions on suspension | `UserSuspender` calls `user.log_out!`, which publishes a logout message. **Auth tokens are not destroyed**; they are ignored while the user is suspended and become valid again when the suspension ends. | `app/services/user_suspender.rb:75`, `app/models/user.rb:1787-1790` |
| Restricted-route precedent | Forced 2FA and required profile fields redirect HTML requests only; JSON requests are not gated. The Ember side mirrors it in `restricted-routing` service. This precedent is interface-level and is **not** sufficient for FR-031. | `app/controllers/application_controller.rb:908-1004`, `frontend/discourse/app/services/restricted-routing.js` |
| Category moderation | `CategoryModerationGroup`, `Guardian#is_category_group_moderator?`, `enable_category_group_moderation` (default off). | `lib/guardian.rb:156-164`, `app/models/reviewable.rb:580-634` |
| Review queue UI | Tabs are `DNavItem`s in `components/reviewable/nav.gjs`; child routes under `review` in `app-route-map.js:193-197`. Reviewable timeline data comes from `ReviewableScore`, `ReviewableHistory`, `ReviewableNote`. | `frontend/discourse/app/components/reviewable/nav.gjs` |
| Uploads | The only owner-based access gate is a post (`access_control_post_id`). A secure upload with no access-control post is refused by `UploadGuardian#can_see_upload?`. `UploadsController` requires login to create. | `lib/guardian/upload_guardian.rb:4-7`, `app/controllers/uploads_controller.rb:9` |
| CSV export | `ExportCsvController#export_entity` → `Jobs::ExportCsvFile` → zipped CSV delivered by system message; logged with `StaffActionLogger#log_entity_export`. No formula-escaping helper exists anywhere in the codebase. | `app/controllers/export_csv_controller.rb`, `app/jobs/regular/export_csv_file.rb` |
| Reports, notices | One concern per report in `app/models/concerns/reports/`; `ProblemCheck` subclasses for admin notices. | `app/models/report.rb`, `app/models/problem_check.rb:72-107` |
| JSON:API Kit | Declarative read resources with cursor pagination; two admin-only consumers. Relationship readability is per-user only, there is no built-in create/update/destroy, no non-JSON output and no anonymous consumer. `config/api_changes/` is for renames of existing resources. | `lib/json_api_kit/`, `CODEOWNERS:51-61` |

## 2. Decisions

### D1. A `dsa_cases` record per decision, separate from the statement

- **Decision**: Add `dsa_cases`, one row per decision, created in the same transaction as the statement. It holds the reference, last appeal date, decision type, who decided, the target, what the decision changed (`measures`) and the content as decided. `dsa_appeals` (one per case, unique) holds the appeal state. "No action" cases have a case row and no statement.
- **Rationale**: The statement is a payload shaped for the EU transparency database and has `reviewable_id NOT NULL`; a "no action" has no reviewable and is not a statement of reasons. Independence (FR-041) needs the decision-maker, limited reversal (FR-051) needs the before/after markers, and the Decision panel (FR-019) needs the content as decided; none of that is in the statement. A unique index on `dsa_appeals.dsa_case_id` gives "one case, decided once" structurally.
- **Alternatives considered**: Adding ~15 columns to `dsa_statement_of_records` and making `reviewable_id` nullable (mixes regulatory payload with access-control data, weakens an existing constraint). Modelling the appeal as a `Reviewable` subclass (see D9).

### D2. References from a per-year counter row

- **Decision**: `dsa_case_counters(year PK, last_number)`, incremented with `INSERT … ON CONFLICT (year) DO UPDATE SET last_number = dsa_case_counters.last_number + 1 RETURNING last_number` inside the moderation transaction. Reference `DSA-<year>-<%06d>`; unique indexes on `reference` and `(year, number)`.
- **Rationale**: FR-001 asks for numbering in order within the year with no duplicates under concurrency. The row lock serialises allocation and a rolled-back action releases its number. A PostgreSQL sequence does not reset per year and leaves gaps.
- **Alternatives considered**: Sequence per year (needs DDL each year); `MAX(number)+1` (races).
- **Note**: Notice references are `DSA-<id>`; case references are `DSA-<year>-<6 digits>`. The formats cannot collide and messages name which one is meant.

### D3. Recording what a decision did

- **Decision**: `Reviewable#perform` snapshots the target post (`hidden`, `hidden_at`, `deleted_at`, `deleted_by_id`, raw, topic state) and the target user (`suspended_at`, `suspended_till`, `silenced_till`, latest silence/suspend `UserHistory` id) before the action and compares after it. The differences become `measures`; the pre-action content becomes `content_snapshot`. `decision_type` is the most severe measure; a decision with several measures stays one case. Decisions whose measures are none of the six spec types (post edited, profile content removed, chat message, plugin targets) get type `other`: they receive a reference and appear in the register but are not appealable in-product and keep the email line.
- **Rationale**: Derived from actual effects, so it covers every core and plugin reviewable without changing their `dsa_statement_attributes`, and it captures combined actions that the statement payload describes only partly. Chat needs no plugin change to stay on the email fallback.
- **Alternatives considered**: Mapping from `action_id` per reviewable class (drifts as actions are added; plugins would each need changes).

### D4. Getting the reference into decision messages

- **Decision**: The case number is allocated at the start of the `perform` transaction and exposed through a request-scoped `Dsa::DecisionContext` (`ActiveSupport::CurrentAttributes`). `Dsa::AppealInstructions.message_options` returns the case variant (`reference`, last appeal date, `/appeals/<reference>` link) when a context or an explicit case is present and appeals are active, otherwise today's email variant. Mailers that render later in Sidekiq (`account_suspended`, `account_deleted`) look the case up explicitly (by target user and `suspended_at`, or by reviewable).
- **Rationale**: Messages are built while the action runs, before the statement exists; all nine call sites keep their signatures. Decisions taken outside the review queue record no statement, so they are not cases and correctly keep the email line (spec assumption: "decisions with no statement are not [appealable]").
- **Alternatives considered**: Threading a case argument through `Post#hide!`, `PostDestroyer`, `UserSilencer`, `UserSuspender`, `UserDestroyer` (wide signature churn); rewriting messages after the fact (messages are already sent).
- The link is a plain URL to the case page and carries no token (FR-004).

### D5. Appeal mode: the suspended member is never `current_user`

- **Decision**:
  1. `current_user` stays `nil` for suspended accounts, exactly as today. Nothing in the provider's existing safeguard changes.
  2. The provider gains a second, separate lookup, `appeal_mode_user`, which returns the account only when **all** hold on this request: the browser auth cookie resolves to a `UserAuthToken`; the user is active and currently suspended; the token was created **after** `user.suspended_at`; `Dsa::Appeals.active?`; and the user has an open appeal or a case with `appealable_until` in the future. API keys, user API keys and shared-session headers never produce it.
  3. Only controllers under `Dsa::Appeals::` (the party endpoints) read `appeal_mode_user`. They resolve the acting party from it; no other code path sees a user.
  4. `ApplicationController` gets a `before_action` placed first: when `appeal_mode_user` is present and the controller has not declared `allow_in_appeal_mode`, HTML `GET`s redirect to `/appeals` and everything else is refused with 403. This is defence in depth on top of (1) and is what stops the member from browsing even public content.
  5. Sign-in: `login_error_check`, `pre_activation_blocked_message` and `Auth::Result#to_client_hash` let a suspended user continue only when the eligibility test in (2) (minus the token condition) passes; every other check in each login path (credentials, 2FA, activation, approval, screened IP, login-required restrictions) still runs before `log_on_user`. The response tells the client to go to `/appeals`. Ineligible suspended users get today's message unchanged (FR-036).
- **Rationale**: FR-031 requires an allow-list enforced by the system. Making the suspended member a normal `current_user` and listing what to deny would leave every existing and future endpoint, plugin and Rack endpoint to be found one by one. Keeping `current_user` nil fails closed everywhere, including MessageBus and controllers that skip `ApplicationController` filters. Evaluating eligibility per request satisfies FR-032 and FR-035. The token-age rule satisfies FR-033: tokens issued before the suspension are still on disk (they are not destroyed today) and must not open appeal mode; a token issued in appeal mode becomes an ordinary session the moment the suspension is lifted (US3 scenario 6) and stops qualifying if the member is suspended again later.
- **Alternatives considered**: A boolean `appeal_mode` on `user_auth_tokens` (would keep working across a later, unrelated suspension); a separate cookie and session store (duplicates rotation, expiry and revocation); interface-only restriction as in the 2FA precedent (rejected by the spec).
- **Consequences**: Appeal mode has no MessageBus; the appeals pages poll. Notifications for the member are ordinary `Notification` rows read through an appeals endpoint. Sign-out in appeal mode is `DELETE /appeals/session`, which destroys the token. Sites that replace the current-user provider get no appeal mode unless their provider implements `appeal_mode_user`; the default is `nil`.
- **Needs confirmation**: `log_on_user` fires the usual login side effects (`user_logged_in` event, `last_seen_at`, IP history). The plan keeps them, except replaying the anonymous action.

### D6. Email-code access for people without an account

- **Decision**: New Redis-backed `Dsa::CaseAccessCode`, modelled on `Dsa::NoticeVerification` (6 digits, 15 min TTL, 5 attempts, single use, constant-time compare), bound at creation to one party row.
  - `POST /appeals/access/request` normalises the reference and address, applies rate limits, always enqueues one job and always returns `202 { token }`. The job sends a code only when the address matches an active email party of that case (`email_digest`); otherwise it does nothing. Unknown reference, unassociated address and valid pair are indistinguishable in status, body and work done in the request (FR-012).
  - `POST /appeals/access/verify` creates a `dsa_case_accesses` row (SHA-256 of a 32-byte random token, 30 days) and sets it in an `HttpOnly`, `Secure`, `SameSite=Lax` cookie. Every failure returns the same generic 422.
  - Each request re-checks the grant: not expired, not revoked, party not removed, feature active (FR-014).
  - Parties with `user_id` are never matched by this flow (FR-009). A representative's address may belong to someone who has an account; they act as representative, not as that account.
- **Rationale**: Reuses a reviewed pattern; binding the code to a party at creation is what prevents "any verified address + any reference" (FR-011, SC-009).
- **Alternatives considered**: Reusing `Dsa::NoticeVerification` tokens directly (they prove an address, not a relationship to a case); magic links (FR-014 forbids access carried in links).
- **Deleted accounts**: when a user with cases inside their window is destroyed, the affected-member party keeps only an HMAC digest of the primary email; the plaintext address is stored when the person verifies it. A cleanup job clears the digest once the window has passed and no appeal is open.

### D7. Conversations, evidence and files live in their own tables, not in topics and posts

- **Decision**: `dsa_appeal_messages` and `dsa_appeal_evidence_items`, with no `Topic`/`Post`. A conversation is the set of messages for one root party (affected member or notice submitter) and that party's representatives. Messages are immutable once submitted. Text is cooked with the Markdown pipeline only; no mention extraction, no notification jobs, no local oneboxes, no quote expansion from other posts.
- **Rationale**: FR-020 lists every surface that must not show case content (search, lists, streams, feeds, digests, profiles, counters, integrations). Those surfaces are all built on topics and posts; content that is never a post cannot leak through them or through plugins and webhooks that observe posts. FR-027 follows for free: there is no `PostAlerter` run. Silenced members can write because nothing goes through posting permissions (FR-037).
- **Alternatives considered**: One private-message topic per party (inherits search, digests, user streams, webhooks, mention notifications, and would need each one suppressed).
- **Uploads**: a dedicated endpoint creates the upload on behalf of the party with the site's type and size rules and an `UploadReference` to the evidence item. Files are delivered only by a case endpoint after authorization. Upload URLs, short URLs and hashes are never serialized. With secure uploads enabled the upload is marked secure with no access-control post, which the generic upload routes refuse. An upload row that already exists for the same file elsewhere is referenced, not re-flagged.
- **Needs confirmation**: without secure uploads, a stored file is reachable at its content-hash path by someone who already has the identical file. The plan treats this as acceptable and tests that no such path is ever delivered; a private local store would be a separate change.
- **External links**: shown as links; a preview is fetched in a job through the existing onebox pipeline (which resolves through `FinalDestination`) only when the host is not this site.
- **Forum links** (FR-022 to FR-025): at submission the link is resolved to a post; `party_could_view` is evaluated with the submitting party's guardian (anonymous guardian for parties without an account; own content concerned in the case always counts). The snapshot (author, date, category, full text) is always stored for reviewers. Party serializers return the snapshot only when `party_could_view` was true **and** the party can still view the post now (or it is their own content); otherwise only the URL as typed, with identical shape whether the post exists or not.

### D8. Who may see what: separate serializers per audience

- **Decision**: Three serializer families with no shared base that carries identities: party (`Dsa::Party*Serializer`), reviewer (`Dsa::Reviewer*Serializer`), register (`Dsa::RegisterEntrySerializer`). Party serializers have no attribute for the decision-maker, classifier, assigned or deciding reviewer, flaggers, team notes, other parties or other conversations; team messages carry only a team display name. The case file is rendered from the party serializers.
- **Rationale**: FR-055 is about the data delivered, not what is shown. Conditional `include_*?` on one serializer is the pattern most likely to regress.
- **Team name**: "<Category> moderation team" only when the case is routed to a category team **and** the reading party can see that category; otherwise "The <site> moderation team". A reporter must not learn the name of a restricted category from the signature.

### D9. Reviewing: a dedicated Appeals tab, not a `Reviewable`

- **Decision**: New routes under `/review/appeals` with their own controller, guardian rules and UI tab. Authorization is one guardian method, `can_handle_appeal?(appeal)`, called by every reviewer action service at execution time: not the decision-maker (`dsa_cases.decided_by_id`), not the classifier (`classified_by_id`), not a party, and currently an admin, a member of `dsa_appeals_group`, or a member of a moderation group of the routed category who may apply that outcome to that post. Reassignment additionally requires admin or appeals-group membership and an eligible target.
- **Rationale**: `Reviewable.viewable_by` shows everything to every admin and moderator, reviewable serializers and counts are consumed in many places, and claims are per topic. Independence that must hold "by any means" is simpler to prove with one narrow path.
- **Routing**: content decisions (`post_hidden`, `post_removed`) with a category that has moderation groups go to that category when `dsa_appeals_category_routing` and `enable_category_group_moderation` are on; everything else goes to the appeals group. Membership is read at check time, never copied. When the category team has no eligible member the case is re-routed to the appeals group; when nobody is eligible it stays unassigned and admins are alerted (group message to admins, repeated daily while it lasts).
- **Timeline**: assembled at read time from `ReviewableScore`, `ReviewableHistory`, `ReviewableNote` and `dsa_case_events`; served only by the reviewer endpoint.
- **Backfilled cases with unknown decision-maker**: everyone who appears in the reviewable's history, plus the classifier, is treated as the decision-maker.

### D10. Applying outcomes

- **Decision**: `Dsa::Appeal::Decide` locks the appeal row, re-checks eligibility and status, records the outcome and enqueues `Jobs::ApplyDsaAppealOutcome`. The job locks the row, returns if already applied, and applies each measure only if the current state is still the state this decision created:

  | Measure | Still "ours" when | Overturn | Modify |
  |---|---|---|---|
  | Post hidden | post not deleted, `hidden`, `hidden_at` equals recorded | unhide | — |
  | Post removed | `deleted_at` and `deleted_by_id` equal recorded; topic present or removed by the same decision | recover | recover, then hide |
  | Silenced | `silenced_till` equals recorded (or the value this case set) and latest silence log entry is the recorded one | unsilence | set earlier `silenced_till` |
  | Suspended | `suspended_at` equals recorded | unsuspend | set earlier `suspended_till`, reschedule expiry job |
  | Account deleted | — | remove the screened email/IP rows this decision created; send invitation | — |
  | No action | — | flag the resolved post or profile into the review queue as the system user with a note linking the appeal; if the link does not resolve to reviewable content, reopen the notice in the team inbox | — |

  Otherwise the measure is recorded as "not changed: superseded" in `application_result`. Uphold is applied immediately as a no-op. Failures are retried with backoff for 24 hours, then `application_status = failed` and reviewers and admins are alerted.
- **Rationale**: FR-048 to FR-051. Comparing against recorded markers is what keeps a later, unrelated suspension or silence in force (US2 scenario 7).
- **Party messages**: the outcome and reason are sent when the outcome has been applied (immediately for Uphold). If application finally fails, parties are told the outcome and that it has not been applied yet.
- **Modify validation**: only offered for `post_removed`, `silenced`, `suspended`; a new end date must be in the future and strictly earlier than the current end date, checked again in the job.
- **Staff log**: the staff-only log records the real reviewer; nothing party-facing uses it.

### D11. Notices: resolved target, status and "No action"

- **Decision**: `dsa_notices` gains `status`, `closed_at`, `closed_by_id`, `dsa_case_id`, `target_type`/`target_id` (resolved from `content_url` at submission) and `outcome_sent_at`. Team members get a **No action** control on the notice message; it creates a `no_action` case (decided by the closer), links the notice and sends the outcome email. When a statement is recorded for a target that matches open notices, those notices are closed and linked to that case and their submitters become parties and get the outcome email.
- **Rationale**: FR-003 and FR-008 need the link, and the spec states it does not exist yet. Target matching is the only signal available without changing how the team acts on content.
- **Needs confirmation**: automatic linking by target; an explicit "link to decision" control is the alternative.

### D12. Settings and activation

- **Decision**: `dsa_appeals_enabled` (default false, client, validator: requires `dsa_reporting_enabled`), `dsa_appeals_group` (group, default moderators), `dsa_appeals_category_routing` (default true), `dsa_appeal_window_days` (default 180, min 180), `dsa_appeals_register_enabled` (default true, client), `dsa_dispute_settlement_information` (text, default empty). `Dsa::Appeals.active?` is `dsa_appeals_enabled && dsa_reporting_enabled`; every controller, the provider and the login paths call it. Cases are recorded whenever statements are (DSA reporting on), regardless of the appeals setting, so enabling appeals later has data from day one.
- **Rationale**: FR-064, FR-065, FR-007. Site settings are admin-only already.

### D13. Backfill

- **Decision**: A migration assigns references to every existing statement in `created_at` order per year, with `appealable_until = created_at + GREATEST(180, configured)` days, using SQL only. A once-off job then fills decision-maker, target, type and measures on a best-effort basis from reviewable history and current state, and picks up statements written by old code during the deploy. Where a measure cannot be established, Overturn is recorded without touching current state and the reviewer page says so.
- **Rationale**: FR-007; the register covers all years; migrations must not call application code (migration skill).

### D14. API style

- **Decision**: Conventional controllers that call `Service::Base` services and render `ApplicationSerializer` subclasses. The JSON:API Kit is not used and not changed.
- **Rationale**: Most endpoints are commands. Reads are party-relative projections with per-record relationship visibility, anonymous access by cookie grant, and CSV; the Kit's relationship readability is per-user only and it has no anonymous or non-JSON consumer. Using it would require framework changes, which need the code owner's approval (`CODEOWNERS`, project instructions). No change to the Kit is needed for this feature.
- **Alternatives considered**: Kit resources for the public register only (one read endpoint in a different style from the rest, for no gain).

### D15. Register, export, dashboard, admin notice

- **Decision**: `GET /appeals/register` renders from `dsa_cases` left-joined to `dsa_appeals` with exactly the seven columns; anonymous responses use the existing anonymous cache; it follows `login_required`. Export is a new `dsa_appeals_register` entity in the existing CSV export flow, admin-only, logged by the existing entity-export log entry; a new cell-escaping helper prefixes values that start with `=`, `+`, `-`, `@`, tab or carriage return. Dashboard figures are a `dsa_appeals` report (filed, share overturned, median days to decision, by decision type) listed with the moderation reports. FR-068 is a `ProblemCheck`.
- **Rationale**: Reuses existing admin flows. Register and export share one query object so the figures match (SC-011).

### D16. Frontend

- **Decision**: Ember routes `appeals` (index, `case`, `register`) and `review.appeals` (index, show); party pages call the endpoints with `ajax` and hold plain tracked state, as the notice form does; forms use FormKit; controls come from the ui-kit; CSS uses BEM. An `appeal-session` service reads preloaded data and drives the appeals layout (header, sidebar and navigation replaced; other routes replaced by `appeals`). No existing frontend model's server payload changes, so no `Fields` interface changes.
- **Rationale**: Party payloads are per-viewer projections that should not sit in a shared identity-mapped store. The layout is convenience only; enforcement is D5.

### D17. Smaller decisions

- **Evidence limit**: 10 items per submission, enforced in the service contract.
- **Case file**: one plain-text document generated on request from the party serializers; evidence listed by title, files not embedded.
- **Reply emails** (FR-057): at most one per hour per party, sent from a dedicated mailer through `Email::Sender`; unsubscribe by a per-party key that only toggles email. Locale from `Accept-Language` captured at verification, limited to enabled locales (FR-058).
- **Drafts** (FR-030): one server-side draft per party per case in `dsa_appeal_drafts`; the general drafts endpoints stay unavailable in appeal mode.
- **Not planned**: reply emails to suspended members. The spec says members are told by notification, which a suspended member only sees after signing in. **Needs confirmation**.

## 3. Rate limits (FR-013, FR-028)

All through `RateLimiter`, applied to staff as well where the key is not a staff user.

| Action | Per party / address | Per case | Per IP |
|---|---|---|---|
| Request code | 3 / hour, 10 / day per address digest | 10 / hour | 10 / hour |
| Verify code | 5 attempts per code | 20 / hour | 20 / hour |
| File appeal | 5 / day | — | 10 / hour |
| Reply | 20 / hour, 100 / day | 200 / day | — |
| Upload | 20 / hour | — | 30 / hour |
| Add representative | 5 / day | — | — |
| Case file download | 10 / hour | — | — |

## 4. Unresolved items

None block planning. Items marked **Needs confirmation** (D5 login side effects, D7 storage without secure uploads, D11 automatic notice linking, D17 emails to suspended members) and the nine departures listed in the spec's Assumptions should be reviewed by the PM, engineering lead and Trust & Safety advisor.
