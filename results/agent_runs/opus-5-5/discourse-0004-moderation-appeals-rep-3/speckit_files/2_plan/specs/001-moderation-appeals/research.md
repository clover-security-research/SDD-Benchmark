# Phase 0 Research: Moderation Appeals

**Feature**: `001-moderation-appeals` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions. Every decision below was taken from the code as it is today and from the spec's Assumptions. Each one lists what it rests on, so reviewers can challenge it.

## Existing building blocks (what the feature extends)

| Area | Where it lives today | What matters for appeals |
|---|---|---|
| Statements of reasons | `app/models/dsa_statement_of_record.rb`, table `dsa_statement_of_records` (uuid PK, `reviewable_id NOT NULL`, `payload jsonb`, `status`, `classified_*`) | Recorded by `Reviewable#perform` (`app/models/reviewable.rb`) **inside** the moderation transaction, **after** `perform_<action>` has run. A reviewable can collect several statements over time. Statements can outlive their reviewable (`record!` checks `Reviewable.exists?`). |
| Statement attributes | `dsa_statement_attributes` in `reviewable_flagged_post.rb`, `reviewable_post.rb`, `reviewable_queued_post.rb`, `reviewable_user.rb`, `reviewable_flagged_profile.rb`, `concerns/reviewable_action_builder.rb` | The decision type comes from payload fields: `DECISION_VISIBILITY_CONTENT_DISABLED` (hidden), `…_CONTENT_REMOVED` (removed), `DECISION_ACCOUNT_SUSPENDED`, `DECISION_PROVISION_PARTIAL_SUSPENSION` (silence), `DECISION_ACCOUNT_TERMINATED` (deleted), `DECISION_VISIBILITY_OTHER` (edited and others). |
| Decision messages | `lib/dsa/appeal_instructions.rb` → used by `Post#hide!` (`post.rb`), `PostDestroyer`, `UserSilencer`, `ReviewableModerationActions`, `ReviewableQueuedPost`, `UserNotifications` (suspension email and others) | They all add one suffix (`system_messages.moderation_appeal_instructions`, "contact %{email}"). The message options are built **inside** the transaction. Jobs (`Jobs.enqueue`) are pushed `DB.after_commit` (`app/jobs/base.rb`), so mail jobs run after the statement exists. |
| Notices | `Dsa::Notice` (`dsa_notices`), `Dsa::SubmitNotice`, `Dsa::NoticeVerification` (Redis, 6-digit code, 30 min, 5 attempts), `Dsa::NoticeRateLimiter`, `DsaNoticeMailer` | `Dsa::Notice#post` is the **notice PM** sent to `dsa_notice_group`, not the reported content. The reported content is only a `content_url`. Notice references are `DSA-<id>`. No notice "outcome" email exists yet. Notices have no link to reviewables or statements. |
| Suspended sign-in refusals | `SessionController#login_error_check`, `Users::OmniauthCallbacksController` (≈L364), `Auth::Result` (≈L156), `Auth::ManagedAuthenticator` (≈L95), `Auth::DefaultCurrentUserProvider` (L87, L216, L253, L262, L363) | The provider sets `current_user = nil` for any suspended user as a safeguard. Appeal mode has to change this one place in a controlled way. |
| Category moderation | `CategoryModerationGroup`, `Category#moderating_groups`, `SiteSetting.enable_category_group_moderation` | Provides the routed team for content decisions. |
| Review queue UI | `frontend/discourse/app/components/reviewable/nav.gjs` (`DNavItem`s + `review-nav-items` outlet), routes `review.index/show/topics/settings` | The **Appeals** tab and the reviewer case page go here. |
| Staff action log | `UserHistory.actions` (last id 140) and `StaffActionLogger` | New actions: `dsa_appeal_decided`, `dsa_appeal_outcome_applied`, `dsa_appeal_reassigned`. |
| Notifications | `Notification.types` (last id 42) | New types are needed for party replies, outcomes and reviewer alerts. |
| JSON:API Kit | `lib/json_api_kit/` (CODEOWNERS: `@Flink`) | Not needed. The new endpoints follow the classic controller + serializer style of `DsaNoticesController`. **No Kit change**, so no owner approval is needed. |

## Decisions

### R1. Where case references and access keys live, and how the decision message gets them before the statement exists

- **Decision**: Add appeal columns to `dsa_statement_of_records`: `reference` (unique), `reference_year`, `reference_number`, `access_key`, `decision_kind`, the subject/actor columns, and a frozen content snapshot. `Reviewable#perform` opens a fiber-local **`Dsa::DecisionContext`** before it calls `perform_<action>`. The context captures the pre-action snapshot and **lazily allocates** a reference and access key the first time `Dsa::AppealInstructions.message_options` asks for them. `DsaStatementOfRecord.record!` takes the allocated values; it allocates them itself when no message asked. If `perform` finishes without recording a statement, the allocation is released. The counter row is still locked in the same transaction, so this is safe.
- **Rationale**: The messages are built inside `perform_<action>`, before `record!` runs. A context in the same transaction gives one reference to both the message and the statement. A transaction rollback (failed action) also undoes the allocation, so numbers stay **consecutive within the year** (FR-001).
- **Alternatives considered**:
  - A Postgres sequence: `nextval` is not transactional, so a rolled-back action leaves gaps.
  - Rendering the reference later in the mail job: works for emails, but system-message PMs are rendered from options captured in the transaction, and matching "the" statement afterwards is ambiguous when a reviewable has several.
  - A separate `dsa_appeal_decisions` table: duplicates the statement, and the spec defines the decision *as* the statement.

### R2. Reference numbering

- **Decision**: New table `dsa_case_reference_counters(year PK, last_number)`. Allocation runs `INSERT … ON CONFLICT (year) DO UPDATE SET last_number = last_number + 1 RETURNING last_number` inside the moderation transaction. The format is `DSA-%<year>d-%<number>06d`. Numbers above 999 999 keep growing in width; the format check accepts `\d{6,}`.
- **Rationale**: Gapless, simple, and the per-year row lock only serialises moderation decisions, which are rare.
- **Notice references**: The existing notice reference `DSA-<id>` (no year) looks different and stays as it is. Case lookups only match `DSA-YYYY-NNNNNN`, so the two never collide.

### R3. Case access key

- **Decision**: 20 lowercase hex characters (80 bits) from `SecureRandom.hex(10)`, stored in `dsa_statement_of_records.access_key` and compared with `ActiveSupport::SecurityUtils.secure_compare`. It is shown grouped as `xxxx-xxxx-xxxx-xxxx-xxxx`; input accepts any case and ignores dashes and spaces. The backfill generates keys in SQL with `substr(replace(gen_random_uuid()::text, '-', ''), 1, 20)`. `gen_random_uuid()` is built in and cryptographically random; at most one version nibble falls inside the first 20 characters, leaving ≥76 bits.
- **Rationale**: Parties must see the key again on the case page (FR-006), so it cannot be stored only as a hash. It is not derived from the reference or the id, so knowing the reference does not reveal it. Access-key attempts are rate-limited per IP and per reference (R11).
- **Alternatives considered**: An HMAC of `secret_key_base` and the statement id. It needs no storage and makes the backfill trivial, but keys would silently change if the secret rotated, and old decision messages would stop working.

### R4. Decision kinds and which ones are appealable

- **Decision**: `decision_kind` enum on the statement: `post_hidden`, `post_removed`, `user_silenced`, `user_suspended`, `user_deleted`, `no_action`, `other`. It is derived from the payload, by the same mapping in Ruby and in the backfill SQL. `other` covers edits, profile edits and avatar removal. It is appealable with **Uphold / Overturn**; Overturn records the outcome and leaves restoring to the reviewer, the same as account deletion.
- **Rationale**: The spec appeals "every recorded moderation decision", but the FR-029 table only defines automatic outcomes for six kinds. Making `other` appealable without an automatic outcome satisfies Article 20 without inventing an automatic reversal for edits.
- Statements whose reviewable target is a chat message (or any target other than `Post`/`User`) get `appealable = false` and keep the email appeal line (FR-046). `Dsa::DecisionContext` is opened only for appealable targets.

### R5. "No action" decisions and linking notices to decisions

- **Decision**:
  - `dsa_statement_of_records.reviewable_id` becomes nullable, and a `dsa_notice_id` column is added. A **No action** closure records a statement with `decision_kind = no_action`, `dsa_notice_id`, and a payload marked `"source_type": "SOURCE_ARTICLE_16"` with no restriction fields.
  - Add `dsa_notices.target_post_id`, resolved from `content_url` with the internal-link resolver from R9 when the notice is submitted; the backfill fills it for existing notices. Also add `dsa_notices.dsa_statement_of_record_id` (the decision that answered the notice) and `closed_at`.
  - The "content concerned" of a no-action case is `target_post_id` when it resolves. Otherwise the panel shows the reported URL as text, never as a link.
  - When a reviewable decision is recorded on post *P*, every open notice with `target_post_id = P` is linked to that statement. Its submitter becomes an eligible **notice submitter** party, and gets a new **notice outcome email** (`DsaNoticeMailer.outcome`) with the reference, access key, deadline and case link.
- **Rationale**: FR-002 says "the notice's post as the content concerned". The notice's own `post` is the internal PM, so the only meaningful reading is the reported post. FR-003 lists a "notice outcome email" that does not exist yet, so it is new work.
- **Alternatives considered**: Asking handlers to link notices by hand. More clicks, and it would miss notices.

### R6. Case thread storage and the anonymity boundary

- **Decision**: Each case owns one **private-message topic** (`Archetype.private_message`), created by the system user with **no allowed users or groups**. It is used only as storage. Parties and reviewers never reach it through `/t/…`, `/posts/…` or search; all reads and writes go through the case endpoints (contracts), which apply `Dsa::Appeals` guardians. Every post is linked to `dsa_appeal_case_posts(post_id, author_party_id | author_reviewer_id)`:
  - Posts by **parties with an account** are created as that user, so uploads, drafts and rate limits work.
  - Posts by **accountless parties** and by **reviewers** are created as `Discourse.system_user`. The real author is stored in `dsa_appeal_case_posts` only.
  - Party-facing serialization goes through `Dsa::Appeals::PartyPostSerializer`. It whitelists fields, never includes `user_id`/`username`/`avatar_template`, and replaces the author with a role label or "<Site> moderation team".
  - Cooked HTML for party views runs through `Dsa::Appeals::AnonymizeCooked`. It rewrites quote headers (`aside.quote` `data-username`, avatar `img`, title link) and mentions (`a.mention`, `a.mention-group`) to neutral labels.
  - Case-thread posts are cooked **without same-site oneboxing**. Evidence cards (R9) replace it. Otherwise a system-authored post would onebox content with system permissions.
- **Rationale**: Reusing `Post` gives cooking, uploads (`UploadReference`), secure uploads, drafts and the editor for free. A topic with no allowed members cannot leak through standard topic, post, search, user-activity or notification routes. Making reviewer posts system-authored means even an unforeseen leak carries no reviewer identity (FR-035, SC-006).
- **Known limitation, accepted**: Admins can open any PM by URL in Discourse today, so an admin decision-maker could read the raw topic. The conflict-of-interest rule (FR-026) is enforced on every case endpoint and in the Appeals tab, which is where deciding and reviewer-only information live.
- **Alternatives considered**:
  - New `dsa_appeal_messages` tables: would have to rebuild cooking, uploads, secure-upload access and drafts.
  - A PM shared with the routed group: reviewers would post as themselves through standard routes, and anything shown in the normal topic UI (avatars, user cards, presence) would have to be scrubbed in many places.
- **Secure uploads**: When `secure_uploads` is on, upload access is checked against the post's topic. A hook is added to the secure-upload access check (`Guardian#can_see_upload` path / `UploadSecurity`). For posts in a case topic it defers to `Dsa::Appeals::CaseAccess`, which covers parties (including accountless grant cookies) and eligible reviewers.

### R7. Editor for parties

- **Decision**: The case page embeds the standard editor (`DEditor`, with the same upload pipeline as the composer) and the normal draft API, using draft key `dsa-appeal-<case_id>`. It posts to the case endpoint, not to `/posts`. Case posts cannot be edited or deleted by parties.
- **Rationale**: The full composer panel is bound to topic/PM creation and to `/posts`, which the guardian must block for this topic. `DEditor` gives the spec's "formatting, quotes, uploads". Immutable posts keep the thread and the evidence snapshots trustworthy.
- **Uploads for accountless parties**: `POST /appeals/:reference/uploads` checks party access and creates the upload with `UploadCreator` as the system user. Site upload limits apply (FR-018).

### R8. Appeal mode (suspended members)

- **Decision**: Add `Dsa::Appeals::AppealMode.eligible?(user)`. It is true when `dsa_appeals_enabled` is on, the user is suspended, and the user has an open case or an appealable decision within its window. The setting is part of the check because the spec says suspended members can no longer enter appeal mode once appeals are disabled, even with an open case. Their open case can still be decided, and they are told by email.
  - **Sign-in paths**: `SessionController#login_error_check`, the omniauth callback, `Auth::Result`, `Auth::ManagedAuthenticator`, passkey and email-code login call `AppealMode.allow_sign_in?(user)` instead of failing on `suspended?`. The response carries `appeal_mode: true`, and the client goes to `/appeals`.
  - **`DefaultCurrentUserProvider`**: For **cookie sessions only**, keep a suspended `current_user` when `eligible?` holds, and set `env["discourse.dsa_appeal_mode"] = true`. API keys and user API keys still refuse suspended users. The result is memoised per request.
  - **Server enforcement (FR-021)**: a `before_action :enforce_dsa_appeal_mode` in `ApplicationController`, **deny by default**. Only `Dsa::Appeals::AppealModeAllowlist` passes; everything else returns 403 JSON or a redirect to `/appeals` for HTML. Allowed:
    - case controllers (own cases only, checked by the guardian);
    - `SessionController#destroy`, `#current`, `#csrf`;
    - `NotificationsController` index, mark-read and totals;
    - `DraftsController` only for keys matching `dsa-appeal-<own case id>`;
    - `UploadsController#create` (types `composer`/`dsa_appeal`) and `#show`/`#show_secure`;
    - static and asset controllers needed to boot the app (stylesheets, theme JS, svg sprite, extra locales, user avatars, emojis, manifest).
  
  Plugin controllers that inherit `ApplicationController` (chat and others) are denied automatically. MessageBus only delivers the user's own channels (notifications).
  - **Ending (FR-022)**: Eligibility is checked on every request. `Jobs::DsaAppealModeExpiry` is scheduled at window end and enqueued after case decisions; it calls `user.log_out!` when the user is still suspended and no longer eligible. When a suspension is lifted, appeal mode is no longer active because `suspended?` is false.
  - **Silenced members (FR-023)**: Case posts go through `PostCreator` with `skip_guardian: true`, behind the case guardian, and never through `NewPostManager`. Silence never blocks them.
- **Rationale**: One choke point (the provider) plus one deny-by-default filter. That meets "refused by the server regardless of what the browser shows", and plugins are safe without opting in.
- **Alternatives considered**: An allowlist only in the browser (rejected by the spec). A separate limited session type (`UserAuthToken` flag): more invasive, and still needs the same filter.

### R9. Evidence cards

- **Decision**: After a case post is created, `Dsa::Appeals::CaptureEvidence` resolves same-site links to `(topic_id, post_number)`. Same-site means relative links or the site's own hosts, resolved the way `TopicLink` does (`Discourse.route_for`). Topic links use post 1. The capture runs synchronously in the same service call, so the snapshot time is the submission time.
  - The visibility check uses the **submitter's** guardian: the member's own guardian, or `Guardian.new(nil)` for accountless parties (FR-016).
  - Captured cards store a frozen snapshot: author username/name, `created_at`, category name, and cooked HTML **sanitized and run through `AnonymizeCooked` rules for mentions**.
  - Unavailable cards store only the URL plus `linked_post_id`/`linked_topic_id`, which are serialized **only** to eligible reviewers, so they can open the link with their own permissions.
  - External links get no card and keep their normal onebox (FR-018).
- The ≤10 evidence-items limit counts uploads, external links and same-site links in the submitted raw (parsed from the cooked result) per post.

### R10. Parties, access grants and verification

- **Decision**:
  - The **affected member** is the statement's `target_user_id`; they get access while signed in, without a key.
  - Every other party uses reference + access key + email verification, reusing `Dsa::NoticeVerification` (Redis; code valid 30 min; 5 attempts per token) under a separate rate limiter, `Dsa::AppealAccessRateLimiter`.
  - The role is decided as follows:
    - The email matches a linked notice's email → **notice submitter**.
    - A `user_deleted` case and the email digest matches `affected_email_digest` (SHA-256 of the normalized email, captured before deletion) → **affected party**.
    - Anything else → **representative**.
  - A signed-in member whose confirmed account email is the verified email is linked by `user_id`, and their account receives notifications.
  - Browser access is a **case access grant**: a random 32-byte token, stored as a SHA-256 digest with `expires_at = now + 30 days`. The client holds it in an encrypted, `httponly`, `same_site: :lax` cookie `_dsa_case_access` that maps references to tokens.
  - Removing a representative revokes all of their grants in the same transaction (FR-010).
- **Rationale**: Reuses the proven verification flow (spec Assumption "Email verification"). Grant digests mean a leaked database dump does not hand out live grants.

### R11. Rate limiting and anti-enumeration

| Action | Limit |
|---|---|
| Case access-key attempts (wrong reference/key pair) | 10 / hour per IP, 20 / hour per reference |
| Access code requests | 5 / hour per IP, 5 / day per email, 200 / hour globally |
| Code verification | Existing 5 attempts per token |
| Case posts | 6 / minute and 60 / day per party |
| Uploads | Site upload rules |

Every failure to open a case (unknown reference, wrong key, not a party) returns **the same** 403 body: `{"error_type":"dsa_case_access_key_required"}` (FR-013). Responses use the same code paths for unknown and existing references to avoid timing leaks.

### R12. Routing, assignment and conflicts of interest

- **Decision**: On filing, `Dsa::Appeals::RouteCase` writes `dsa_appeal_case_groups(group_id, role)`:
  - **Content kinds** (`post_hidden`, `post_removed`, `no_action`): if `enable_category_group_moderation` and `dsa_appeals_category_routing_enabled` are on and the decision's category has moderating groups, those groups are **deciding** groups. Otherwise the appeals group decides.
  - **Account kinds** and `other`: the appeals group decides. If the decision was taken in a category with moderating groups, those groups are **observers** (read and post, but not decide).
  - **Conflicted users**: the statement's `decided_by_id`, all parties with accounts, and the affected member. For backfilled statements without `decided_by_id`, also every user who transitioned the reviewable (from `reviewable_histories`).
  - **Assignee**: the eligible member of the deciding groups with the fewest open assigned cases, ties broken by user id. If the category groups have no eligible member, routing falls back to the appeals group (FR-026). If the appeals group has none either, the case stays unassigned and admins are alerted.
- **Decide permission (FR-027)**: An eligible reviewer can **Uphold** any routed case. **Overturn/Modify** also needs the guardian check for the reversing action:
  - `can_unsuspend?`/`can_suspend?(user)` (staff only; admins only for a staff target);
  - `can_unsilence_user?`;
  - `can_recover_post?`;
  - `can_review_post?` / category group moderator for unhide;
  - `user_deleted`/`no_action`/`other`: an eligible reviewer.
  
  Admins can decide any case, subject to conflicts.

### R13. Applying outcomes

- **Decision**: `Dsa::Appeals::DecideCase` stores the outcome, sets `outcome_status = pending`, logs `dsa_appeal_decided` and enqueues `Jobs::ApplyDsaAppealOutcome` after commit. The job calls `Dsa::Appeals::ApplyOutcome` as `Discourse.system_user`. It is idempotent and keyed on the case `outcome_status`.
  - **Retries**: The job retries failures itself. `Jobs::RetryDsaAppealOutcomes` runs every 15 minutes and re-enqueues `pending` outcomes younger than 24 hours. Older ones become `failed`; the routed reviewers and the appeals group get a `dsa_appeal_outcome_failed` notification (FR-031).
  - **Restriction overlap (FR-030)**: At decision time the context records `restriction_started_at` (`suspended_at`, or the silence `UserHistory.created_at`) and `restriction_ends_at`.
    - The user's current restriction started at the recorded time → reverse or shorten it.
    - No current restriction → record "already unrestricted", change nothing.
    - Otherwise → `outcome_status = needs_manual_resolution`, and reviewers are alerted.
  - **Posts**: Overturning `post_removed` recovers the post with `PostDestroyer#recover`. If the post or topic is permanently gone → `not_applicable` with a reason. Modify recovers and then hides the post.
  - **No action overturn**: Creates a flag on the content with `PostActionCreator` as the system user, type `illegal`, with a note linking the case and the appeal text. The case stays decided.
- Every applied outcome logs `dsa_appeal_outcome_applied` with the system user as actor.

### R14. Notifications and email

- **Decision**:
  - New `Notification.types`: `dsa_appeal_reply`, `dsa_appeal_decided`, `dsa_appeal_reviewer_alert`, using the next free ids at implementation time; plugins can register types too, so check first. Notification `data` holds only `reference`, `case_status`, `outcome` and `display_name` (a moderation-team label), never a username.
  - Accountless parties: `Jobs::DsaAppealDigest` runs every hour. For each email party with unread posts since `last_digest_sent_at` it sends one `DsaAppealMailer.digest` email.
  - Outcome emails: `DsaAppealMailer.outcome`.
  - Case-page and email locale for accountless parties: `HttpLanguageParser` against `SiteSetting.available_locales`, falling back to the site default (FR-039). The locale picked at verification time is stored on the party and used for its emails.

### R15. Case file

- **Decision**: `GET /appeals/:reference/case-file` returns a self-contained HTML file (`Content-Disposition: attachment`). Browsers can print it to PDF. Two renderers share one data builder, `Dsa::Appeals::CaseFileBuilder`:
  - **party**: Decision panel, party-visible events, the anonymized thread, and evidence cards;
  - **reviewer**: in-app timeline only, never downloadable by parties.
- **Rationale**: Discourse has no PDF dependency today. Adding one is out of proportion for v1.

### R16. Public register and transparency export

- **Decision**:
  - Register: `GET /appeals/register.json?year=&outcome=&page=` (public, served only when `dsa_appeals_register_enabled` and `dsa_appeals_enabled`). It reads appealable statements, `LEFT JOIN`ed to cases, and only selects reference, decision date, kind, community rule ground (`payload->>'incompatible_content_ground'`), appealed?, outcome and days to decision. 50 rows per page, keyset on `(created_at, id)`.
  - Admin page `/admin/config/appeals`: settings, a summary (filed, % overturned, median days by kind via `percentile_cont(0.5)`) and an **Export CSV** button. The export streams from `GET /admin/appeals/export.csv?year=` with `find_each`.
- **Rationale**: The volume is small (thousands of rows a year), and synchronous streaming avoids the user-export PM machinery.

### R17. Settings

All settings are in `config/site_settings.yml`, under the existing DSA block (`area: "experimental"`, matching the neighbouring DSA settings):

| Setting | Type | Default | Notes |
|---|---|---|---|
| `dsa_appeals_enabled` | bool, client | `false` | Validator: requires `dsa_reporting_enabled`. Turning reporting off also blocks new filings. |
| `dsa_appeals_group` | group | `"3"` (staff) | Falls back to staff if the group is missing or empty. |
| `dsa_appeals_category_routing_enabled` | bool | `true` | Only applies when category group moderation is on. |
| `dsa_appeal_window_days` | integer | `180` | `min: 180`, `max: 3650`. Deadline = `decided_at + setting`, computed on read. |
| `dsa_appeals_register_enabled` | bool, client | `false` | |
| `dsa_out_of_court_dispute_bodies` | objects (`name`, `url`, optional `country`) | `[]` | The case-page section is hidden when empty. |

`dsa_moderation_appeal_email` is kept. A new problem check, `ProblemCheck::DsaAppealsNotEnabled`, fires when reporting is on, the appeal email is set, and appeals are off (FR-045).

### R18. Backfill (FR-044)

- **Decision**:
  - A pre-deploy schema migration adds the columns, nullable.
  - A **post-deploy migration** backfills `reference`, `reference_year` and `reference_number`, ordered by `created_at, id` within each year, and seeds `dsa_case_reference_counters`. It also fills `access_key`, `decision_kind`, `target_user_id`, `target_post_id`, `category_id` and `decided_at` from `reviewables` (pure SQL, no application code, per the migration skill), and `dsa_notices.target_post_id` where the URL is a simple `/t/<slug>/<id>/<n>` or `/p/<id>` form.
  - A later post-deploy migration (next release) adds `NOT NULL` on `reference`/`access_key`/`decision_kind`. Until then the code treats a missing reference as "not appealable".
  - Backfilled statements have no content snapshot, so the Decision panel shows the live post (`with_deleted`) with a "captured after the decision" notice.

### R19. Frontend architecture

- **Decision**: Plain `ajax` + small tracked classes in `frontend/discourse/app/lib/dsa-appeals/`, the same pattern as the existing `dsa-*` components. **No WarpDrive models.**
  - Parties' routes are top-level (`appeals`, `appeals.case`, `appeals.register`).
  - The reviewer UI is under `review.appeals` / `review.appeal`. `reviewable/nav.gjs` gets a `DNavItem` shown when `currentUser.can_review_dsa_appeals`.
  - Appeal mode: `currentUser.dsa_appeal_mode`. An application-level `router.on("routeWillChange")` redirect goes to `appeals`, and an `appeal-mode` body class with a minimal header replaces the header and sidebar.
  - Forms use FormKit, controls come from the ui-kit (`d-*`), and CSS follows BEM (`.dsa-appeal-case__decision-panel`).
  - Admin follows the admin-ui skill (`DPageHeader`, `AdminConfigAreaCard`).
  - `CurrentUserSerializer` gains `dsa_appeal_mode` and `can_review_dsa_appeals`, so the current-user `Fields` interface and its type test must be updated in the same change (CLAUDE.md).
- **Rationale**: The data is page-scoped and read-mostly, with no cross-page identity map. WarpDrive would add schema overhead for no gain.

### R20. Testing strategy

- **RSpec**:
  - model specs: reference allocation and concurrency, kind derivation;
  - service specs for every `Service::Base` class;
  - request specs for every endpoint, including an **anonymity matrix** asserting that no reviewer/decision-maker `id`/`username`/`name`/`avatar` appears in any party JSON, email or case file (SC-006);
  - an **appeal-mode deny-by-default** spec that walks `Rails.application.routes` and asserts that every non-allowlisted route returns 403 for an appeal-mode session;
  - job specs for retries and expiry;
  - migration/backfill spec;
  - system specs for US1–US5 and US7 with page objects.
- **QUnit**: component tests for the Decision panel, evidence card, role labels, register filters, and the appeal-mode route guard.
