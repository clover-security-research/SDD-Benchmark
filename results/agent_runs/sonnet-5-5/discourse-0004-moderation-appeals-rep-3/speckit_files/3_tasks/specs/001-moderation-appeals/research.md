# Research: Moderation Appeals

No `NEEDS CLARIFICATION` markers remained in the spec; the items below record technical decisions. Existing code inspected: `DsaStatementOfRecord`, `Dsa::Notice*`, `Dsa::AppealInstructions`, `ReviewableModerationActions`, `Reviewable#perform` (DSA statement recording), `UserSuspender`, `SessionController#login_error_check`, `config/site_settings.yml` (DSA block), CODEOWNERS.

## D1. Not using the JSON:API Kit
- **Decision**: Classic controllers + `ActiveModel::Serializer`s + `Service::Base`.
- **Rationale**: CLAUDE.md forbids Kit changes without owner (`@Flink`) approval; none are needed. Existing DSA endpoints (`DsaNoticesController`) use the classic pattern.
- **Alternatives**: Kit resources — rejected (risk of needing framework changes; no precedent in DSA code).

## D2. Case = extension of statement of reasons + new tables
- **Decision**: Add `case_reference` (unique), `decision_type`, `decision_at`, `appeal_deadline_at` (derived from window) and optional subject columns to `dsa_statement_of_records`; appeals data lives in `dsa_appeal_cases` (one per statement, unique FK), `dsa_appeal_parties`, `dsa_appeal_messages`, `dsa_appeal_evidence`, `dsa_appeal_accesses`, `dsa_appeal_events`.
- **Rationale**: FR-001/FR-005: one reference/case per decision, whether or not appealed. The window is computed at read time from the setting (so it can only extend) while a stored deadline would go stale — store only `decision_at`.
- **References**: `DSA-<year>-<6 digits>` from a per-year counter row (`dsa_case_reference_counters`, `UPDATE … RETURNING` under row lock) — race-free sequential numbering and year rollover (edge case). Backfill in a post-migration batch job using statement `created_at`.
- **Alternatives**: PG sequence per year (needs DDL at rollover) — rejected; random numbers — rejected (spec says sequential).

## D3. Thread storage
- **Decision**: Dedicated `dsa_appeal_messages` (raw, cooked, author user or party, role, team label) rather than a hidden Topic/Post.
- **Rationale**: Topics/posts surface in search, latest, feeds, profile activity, user actions, sitemap, etc.; a separate table is undiscoverable by construction (FR-034). Cooking with `PrettyText`; uploads linked with `UploadReference`; accountless uploads through a case-scoped upload endpoint with normal limits.
- **Alternatives**: PM topic with extra guards — rejected (too many leak surfaces, staff avatars/usernames embedded in post serializers).
- **Composer**: a purpose-built composer using `DEditor` and FormKit instead of the topic composer; drafts via the existing `Draft` with key `appeal_<case id>`.

## D4. Identity protection
- **Decision**: All party serialization goes through `Dsa::Appeals::Attribution`, mapping author → `{label}` (team name or role) with no ids; separate `PartyCaseSerializer` / `ReviewerCaseSerializer`; timestamps of staff-only events omitted from party timeline; case file (HTML/PDF-less printable page + `.txt`/`.html` download) rendered only from `PartyTimeline`. Contract tests assert absence of staff usernames/ids/avatars in all party payloads, emails and the case file.
- **Rationale**: Resolves PRD conflict recorded in spec Assumptions.

## D5. Accountless access
- **Decision**: Reuse `Dsa::NoticeVerification` (6-digit code, token) for case access; on success create `dsa_appeal_accesses` (hashed browser token, 30-day expiry) and set a signed, httponly, SameSite cookie scoped to `/dsa/appeals`. Role is notice submitter if the verified email matches a `dsa_notices` row linked to the case, else representative. Lookups return one generic response for unknown or invalid references; `RateLimiter` per IP and per email (code request, attempt, lookup, join, submit, upload).
- **Alternatives**: Magic links only — rejected; spec requires reference + emailed code.

## D6. Appeal mode (server enforced)
- **Decision**: `Dsa::Appeals::AppealMode.active_for?(user)` = suspended AND setting on AND (open case OR a statement with decision within window) for that user. `SessionController#login_error_check` skips the suspended failure when active; session is marked `appeal_mode`. `ApplicationController` `before_action :enforce_appeal_mode` allow-lists appeals controllers, notifications, drafts, uploads for appeals, logout, and current-user bootstrap; HTML requests elsewhere redirect to `/appeals`, others get 403. `Guardian` additionally returns false for `can_see?`-style checks so serializers cannot expose data via any other endpoint. Mode re-evaluated per request so suspension end, window close, or sign-out ends it (FR-020).
- **Risks**: Many entry points (MessageBus, `/session/current`, preloads). Mitigation: allow-list default-deny plus request specs hitting representative endpoints (topics JSON, users JSON, search, posts, MessageBus subscribe).
- **Frontend**: appeals layout replaces header/sidebar when `currentUser.appeal_mode` (serializer field, with `Fields` interface and type test updated per CLAUDE.md).

## D7. Routing and decision-maker exclusion
- **Decision**: `RouteCase` selects category moderator groups (`CategoryModerationGroup`) of the statement's category (flagged post's category for account decisions) when `dsa_appeals_category_routing` is on, else `dsa_appeals_group`. Decision-maker id stored on the case (from statement/reviewable history, not shown to parties). `Guardian#can_take_appeal?`/`can_decide_appeal?` and `DecideCase` both reject the decision-maker including admins; assignment picks the least-loaded other member, falling back to appeals group, then other admins, else unassigned + admin alert (edge cases).

## D8. Outcome application
- **Decision**: `DecideCase` (transactional: set outcome, event, enqueue) → `Jobs::DsaApplyAppealOutcome` calling `ApplyOutcome` per decision type per FR-028; idempotent via `applied_at`/`apply_attempts`; retries with backoff until 24 h then admin alert (PM/notice + staff log). Guards implement the edge-case rules (later restriction in force check compares `user_histories`/`suspended_at` to the statement; expired/restored → annotate and mark applied; modify requires earlier end date; past date acts as overturn with a pre-confirm warning from the API).
- **No action overturn**: re-create/restore a pending reviewable for the notice post with the appeal attached as a note.
- **Deleted account**: record only; email the retained address.
- **Staff log**: new `UserHistory` action types (appeal decided, outcome applied, reassigned).

## D9. Decision messages
- **Decision**: Extend `Dsa::AppealInstructions.message_options` to return reference, last-appeal-date and link when appeals enabled and the decision is in-app appealable; unchanged otherwise (Story 7 #3). Reference is allocated when the statement is recorded in `Reviewable#perform`, before messages are generated, so the options can include it. Chat decisions keep the email line.

## D10. Register, export, stats
- **Decision**: `dsa_appeals_register_enabled` page and JSON served as anonymous-cacheable; data from a query over cases/statements selecting only permitted columns (reference, date, type, rule, appealed, outcome, days); filters year/outcome. Admin CSV streams via same query object; stats by decision type (filed, % overturned, median days via `percentile_cont`). Register refresh ≤1 h through anonymous cache TTL.

## D11. Notifications and email
- **Decision**: In-app via a new notification type for appeal reply/outcome (members); accountless and suspended members get email via a dedicated mailer; reply emails to accountless parties debounced hourly via a scheduled job (FR-035). Locale for accountless pages from `Accept-Language` (FR-036). Suspended members use `CriticalUserEmail`-style delivery.

## D12. Settings and validation
- **Decision**: `dsa_appeals_enabled` (validator requires `dsa_reporting_enabled`; warns when open cases), `dsa_appeals_group` (default moderators), `dsa_appeals_category_routing` (true), `dsa_appeals_window_days` (180, min 180), `dsa_appeals_register_enabled` (true), `dsa_appeals_settlement_links` (objects list, empty). Validators in `lib/site_settings/validations.rb`; disabling reporting while appeals on is refused. Admin notice when `dsa_moderation_appeal_email` is set and appeals off.

## D13. Testing strategy
RSpec model/service/request/job/system specs including an identity-leak audit and decision-maker-exclusion property-style cases; QUnit component/acceptance tests for My appeals, case page, review tab; migration spec for backfill.
