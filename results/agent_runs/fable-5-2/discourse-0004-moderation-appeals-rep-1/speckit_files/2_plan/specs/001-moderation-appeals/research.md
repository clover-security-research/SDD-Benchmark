# Research: Moderation Appeals

**Feature**: `001-moderation-appeals` | **Date**: 2026-12-23 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions during planning. Every decision below was taken from the
spec and from reading the code in this checkout. Decisions that deserve a human look before
implementation are collected in [Open points for confirmation](#open-points-for-confirmation).

All `file:line` references are to this checkout at commit `b69b9c02e63`.

## What already exists

| Piece | Where | What it gives us | Gap for this feature |
|---|---|---|---|
| Statement of reasons | `app/models/dsa_statement_of_record.rb`, recorded in `Reviewable#perform` (`app/models/reviewable.rb:478-499`) | One row per qualifying review-queue action, with a DSA payload | No reference, deadline, performer, target post or target user. `reviewable_id` is `NOT NULL`. Several statements can share one reviewable |
| Notice form | `app/controllers/dsa_notices_controller.rb`, `app/services/dsa/submit_notice.rb`, `app/models/dsa/notice.rb` | Accountless submission; the notice becomes a group message to `dsa_notice_group` | No status, no close action, no outcome email, `content_url` is never resolved to a post |
| Email verification | `app/models/dsa/notice_verification.rb` | 6-digit code in Redis, 30 minutes, 5 attempts per token, single-use consume | Not bound to a purpose; nothing persists after verification |
| Appeal email line | `lib/dsa/appeal_instructions.rb`, consumed by `lib/system_message.rb:49-52` and `lib/email/message_builder.rb:223-226` | A `body_suffix_key` paragraph on decision messages | Carries only an email address |
| Suspension refusal | `SessionController#login_error_check` (`:942`), `Users::OmniauthCallbacksController#pre_activation_blocked_message` (`:363`), `Auth::Result#to_client_hash` (`lib/auth/result.rb:156`), and the provider safeguard in `lib/auth/default_current_user_provider.rb:262` | Suspended accounts never get `current_user` | Suspended members cannot appeal |
| Category teams | `category_moderation_groups`, `Guardian#is_category_group_moderator?` (`lib/guardian.rb:156`) | Per-category reviewing groups | Reviewables have no "routed to a configured group" column (`reviewable_by_group_id` is ignored) |

## Decisions

### D1. Suspended members get a scoped appeal session, never `current_user`

- **Decision**: A suspended member who authenticates successfully is not logged on. Instead the
  platform issues an **appeal-mode grant**: a server-side row plus an HttpOnly cookie that only the
  appeals controllers recognise. `current_user` stays `nil` for the whole session.
  - The safeguard at `lib/auth/default_current_user_provider.rb:262` ("under no conditions do
    suspended or inactive accounts get current_user") is left untouched.
  - The grant is issued at the one place every sign-in method ends, `CurrentUser#log_on_user`
    (`lib/current_user.rb:17`). If the user is suspended there, no `UserAuthToken` is created: an
    eligible member gets a grant, anyone else is refused. This fails closed for sign-in paths that
    nobody remembered.
  - The existing suspension checks listed above are relaxed to "suspended **and not eligible for
    appeal mode**", so the rest of each flow still runs. In `SessionController#create` the suspension
    check sits before the second factor (`:431` vs `:437`), so an eligible member continues to the
    second-factor, activation, approval and IP checks exactly as any other member.
  - Eligibility is recomputed on every appeals request: account active, still suspended, feature on,
    and at least one open case or one decision inside its window.
- **Rationale**: FR-028 demands that appeal mode refuses everything else "for every request and every
  access channel". There are hundreds of controllers, plugins, MessageBus, user API keys, email-in
  and MCP that treat a non-nil `current_user` as a full member. Making a suspended user's
  `current_user` non-nil and then subtracting permissions would have to be right in every one of
  them, now and in future plugins. With no `current_user`, a member in appeal mode is an anonymous
  visitor everywhere outside the appeals endpoints, which is what a suspended member is today.
  Staff and group privileges confer nothing because there is no user to hold them.
- **Alternatives considered**:
  - *Real session plus a Guardian "appeal mode" flag* (the PRD's shape, tightened): rejected,
    deny-list across an open-ended surface.
  - *Real session plus an allow-list `before_action` in `ApplicationController`*: better, but
    MessageBus, the user API, plugin Rack endpoints and jobs that read `user.suspended?` sit outside
    it.
  - *Client-side layout switch only*: explicitly ruled out by the spec.
- **Consequences**:
  - The appeals pages cannot use endpoints that need `current_user` (`/posts`, `/uploads`,
    `/drafts`, `/notifications`). Posting, uploads, drafts and unread state get case-scoped endpoints
    (D4, D9). "The normal composer" is delivered as the same editor component, not the composer
    service.
  - On a public site a member in appeal mode can still read public pages by direct request, as any
    signed-out visitor can. FR-028 only forbids content that is not public.
  - **Suspension ends while the grant is live (FR-030, US3 scenario 5)**: the next HTML page view
    exchanges the grant for a normal session through `log_on_user`, once, after re-running the
    checks a sign-in would (active, approved, not suspended, IP screening). The grant is destroyed in
    the same step. The grant lives no longer than `maximum_session_age` and is revoked by
    `User#log_out!`, password change and account deactivation. If any check fails the member simply
    has to sign in again.

### D2. Accountless parties use the same grant mechanism, scoped to one party on one case

- **Decision**: `dsa_appeal_accesses` holds both kinds of grant: `appeal_mode` (one user, all of
  their cases) and `case_party` (one party row, 30 days). The cookie stores random tokens; the table
  stores only SHA-256 hashes. Every appeals request resolves a **principal** (`current_user`, an
  appeal-mode grant, or case-party grants) and then asks one access object which party, if any, that
  principal is on the requested case.
- **Rationale**: One resolution path for all three kinds of principal means one place to get
  FR-018 right. Server-side rows make "access ends immediately when the party is removed" (FR-011,
  FR-013) a row update rather than a cookie we cannot recall.
- **Alternatives considered**: signed stateless cookies (cannot be revoked); staged user accounts for
  accountless parties (creates accounts for third parties, and drags in every user-scoped feature).

### D3. Requesting access is uniform and standing is re-checked from the database

- **Decision**: `POST /appeals/access/request` always answers `202` with a fresh token, whatever the
  reference, address or invitation. A code email is enqueued only when the address has standing on
  that case, or when a valid invitation for that case accompanies the request. `POST
  /appeals/access/verify` consumes the verified token and then recomputes standing from the database
  before creating a grant. A verified address without standing gets the same generic failure as a
  wrong code. Nothing about standing is stored in Redis.
- **Reuse**: `Dsa::NoticeVerification` is reused with a `purpose:` namespace so a token minted for
  the notice form cannot be spent on case access and vice versa. Its 30-minute lifetime and 5
  attempts per token are unchanged.
- **Rate limits** (FR-014), all through `RateLimiter`: code sends per address (3 per day, hashed),
  per case reference (10 per hour), per IP (5 per hour) and global (100 per hour, mirroring
  `Dsa::NoticeRateLimiter`); verification attempts per token (existing 5) and per IP (20 per hour).
  A rate-limited request returns the normal 429, which depends only on the requester's own volume.
- **Reference format**: only `\ADSA-\d{4}-\d{6,}\z` is treated as a case reference. A notice
  reference (`DSA-<id>`, `app/models/dsa/notice.rb:33`) can never match, so it gets the same uniform
  response and cannot open a case.
- **Signed-in members** whose confirmed primary address equals a party's address are treated as that
  party without a code, the same rule the notice form already applies
  (`Dsa::Notice.verified_account_email`).

### D4. Case conversations are dedicated records, not topics or personal messages

- **Decision**: New `dsa_appeal_messages` table (raw, cooked, conversation party, author party or
  reviewer). Messages are immutable once posted.
- **Rationale**: FR-043 to FR-045 require that conversations never surface in topic lists, search,
  feeds, digests or user activity, and that nothing links a reply to the reviewer. Topics and posts
  are indexed, listed, streamed, mailed, webhooked and serialized with their author in dozens of
  places, and every plugin adds more. A separate table is absent from all of those by construction.
  It also works for parties with no account, lets silenced members post without touching
  `PostCreator` (FR-031), and keeps the reviewer's id in a column that party-facing serializers do
  not read.
- **Immutability**: FR-043 lists "edit history" among the things that must not leak. With no edits
  there is no history. A case record that parties can download should not change after the fact
  anyway.
- **Alternatives considered**: personal-message topic with the team as a group (what the PRD
  sketches) — rejected for the leak surface above and because `PostCreator` refuses suspended
  authors (`lib/post_creator.rb:106`); a new archetype — same surface, more work.
- **Cooking**: `PrettyText.cook` with a restricted feature set (no oneboxes, mentions, hashtags or
  uploads) and no `CookedProcessorMixin` pass. Research found that local oneboxes are baked into
  `cooked` using the *author's* access and then shown to every viewer (`lib/oneboxer.rb:392-455`),
  which is exactly the leak FR-021 forbids. Links to this forum are captured as evidence cards
  instead (D8).

### D5. One conversation per party, split serializer families

- **Decision**: Each message and evidence item carries `conversation_party_id` (the principal
  party; a representative's posts carry the id of the party they act for). Party-facing JSON is
  produced only by `Dsa::Appeals::Party*Serializer` classes, reviewer-facing JSON only by
  `Dsa::Appeals::Reviewer*Serializer` classes. Party serializers have no attribute that reads a
  reviewer, flagger, assignee or decision-maker id; the author of a team message is always the team
  name.
- **Team name**: "`<site title>` moderation team", or "`<category name>` moderation team" when the
  case is routed to a category team.

### D6. The statement of reasons is extended; the case row is created on filing

- **Decision**: Add the case reference, deadline, decision type, subject links, decision-maker,
  restriction snapshot and content snapshot to `dsa_statement_of_records`. Parties, invitations and
  events attach to the statement, so they exist before an appeal is filed (a notice submitter must
  be able to open the decision and a member must be able to hand on an invitation first). A
  `dsa_appeal_cases` row is created when the appeal is filed, unique per statement.
- **Statement id is chosen before the action runs**: `Reviewable#perform` generates the statement's
  UUID up front and passes it down as `dsa_statement_id`. See D7.
- **`reviewable_id` becomes nullable** because a "no action" decision comes from a notice, not a
  reviewable.
- **Decision type** comes from a new overridable hook on `Reviewable`, `dsa_appeal_subject`,
  returning the decision type, the affected user and the post concerned. Core reviewable types
  implement it. A type that does not (for example reviewables whose target is not a post or an
  account) yields a decision that still gets a reference and a register row but is marked
  **not appealable in-product**. This is how chat-message decisions are excluded without core naming
  them.
- **Decision types**: `post_hidden`, `post_removed`, `silenced`, `suspended`, `account_deleted`,
  `no_action`, `other`. `other` covers statements with no row in the FR-039 table (content edited,
  queued post rejected, avatar or profile content removed). They are appealable, with Uphold or
  Overturn only, and an overturn is recorded with "nothing applied automatically" so the reviewer
  remedies it by hand. See open point 3.

### D7. Decision messages look up the statement after commit

- **Problem**: FR-003 needs the reference, deadline, link and invitation inside the decision
  message, but the statement is created *after* `perform_*` returns (`app/models/reviewable.rb:467`
  then `:492`), and several messages are built before that: the silence message
  (`app/services/user_silencer.rb:48-64`) and the account-deleted email
  (`app/models/concerns/reviewable_action_builder.rb:239-255`) are built synchronously inside the
  transaction.
- **Decision**: Message options carry only `dsa_statement_id`. The text is resolved when the message
  is actually built, by `Dsa::Appeals::DecisionMessage.options_for(statement_id, recipient)`:
  - statement exists, appeals are enabled, the decision is appealable and the recipient is its
    affected member → reference, last day to appeal, link and a freshly minted invitation code;
  - otherwise → today's behaviour (`Dsa::AppealInstructions.message_options`, the email line when
    configured).
  The two synchronous senders move to after-commit delivery when a `dsa_statement_id` is present
  (the silence message through `Jobs::SendSystemMessage`, the account-deleted email through a job
  that carries the address). Post hidden, post removed and suspension messages are already sent
  from jobs (`lib/moderation_notice.rb:18-24`, `app/services/user_suspender.rb:85-91`).
- **Who never gets it**: messages to responders whose replies were removed
  (`flags_agreed_and_post_deleted_for_responders`) and anything sent to flaggers are built without a
  `dsa_statement_id`, so they cannot carry a reference or link. Automatic hides that do not come
  from a review-queue action have no statement and keep today's line.
- **Rationale**: No reference is allocated for an action that ends up producing no statement
  (`ReviewableUser` returns `nil` for some targets), so numbering stays gapless and no message can
  point at a case that does not exist.
- **Alternatives considered**: allocate the reference lazily when the first message asks for it
  (dangling references when no statement follows); send a second, separate "how to appeal" message
  (the spec asks for it in the decision message).

### D8. Evidence cards snapshot at submission and record what the submitter could see

- **Decision**: A link to this forum, added as evidence or found in a posted message, is resolved
  with `Discourse.route_for` to a post (a topic link resolves to its first post). The snapshot
  (author, date, category, raw and cooked text) is always stored, together with
  `submitter_could_see`, computed once at capture with the submitter's ordinary read access:
  `Guardian.new(user)` for a member (never a staff guardian: a member's own guardian with staff
  roles ignored), the anonymous guardian for accountless parties and for members in appeal mode.
  A deleted post counts as not visible.
  - Parties are shown the snapshot only when `submitter_could_see` is true; otherwise a fixed
    "link to unavailable content" placeholder with no author, title, category or URL echo beyond
    what they typed.
  - Reviewers are shown the snapshot only if their own guardian can see the post now (including
    deleted posts where they may see those). When the post row is gone, the stored topic and
    category ids are used; if those are gone too, only admins and appeals group members see it.
  - A reviewer who cannot see it can press "ask for a second look", which records a timeline event
    and notifies the appeals group.
- **Rationale**: FR-020 to FR-023 and SC-010. Storing the snapshot unconditionally serves the
  reviewer; gating display on the recorded flag keeps the party from learning anything through the
  card.
- **Capture is uniform**: the response to adding a link does not differ between "does not exist",
  "not visible" and "not a post"; all yield the placeholder.
- **External links** are stored as evidence with a preview fetched through `Oneboxer` with
  `external_only: true` (existing SSRF protections apply).

### D9. Evidence files are stored privately, outside the upload store

- **Finding**: `Upload` rows are not private on most sites. The local store always writes under
  `public/uploads` (`lib/file_store/local_store.rb:7-10`), nginx serves images there without
  touching Rails, `UploadsController#show` checks nothing for non-secure uploads, and with secure
  uploads off the path is the file's content hash. Secure uploads exist only with S3, and a secure
  upload with no access-control post is readable by every signed-in user
  (`lib/secure_upload_endpoint_helpers.rb:17-24`). `UploadsController#create` requires
  `current_user`.
- **Decision**: Evidence files are validated with the site's existing rules (authorized extensions,
  `max_attachment_size_kb` / `max_image_size_kb`, additionally capped at 10 MB) and stored in a
  dedicated table, `dsa_appeal_evidence_files` (binary column). They are served only by the appeals
  controller after the case access check, with `Content-Disposition: attachment` for anything not
  inline-safe, `Content-Security-Policy: sandbox`, `X-Content-Type-Options: nosniff` and
  `Cache-Control: private, no-store`, following `UploadsController#send_file_local_upload`
  (`app/controllers/uploads_controller.rb:400-418`).
- **Rationale**: FR-024 and FR-006 of US6 ("someone who cannot see the case cannot retrieve it")
  must hold on every site, including the default local-store install. Volume is bounded: 10 items
  per conversation, rate-limited, low case counts. Database rows are included in backups, work on
  multi-server and multisite installs, and never have a public URL.
- **Alternatives considered**:
  - *Ordinary uploads*: fail the requirement on local-store sites.
  - *Secure uploads only*: would make file evidence unavailable on most sites.
  - *Encrypt, then store as an ordinary upload*: keeps the upload store but adds key management and
    a custom crypto path.
  - *A new private directory*: not shared across app servers, not in backups, and needs an nginx
    change on existing installs.
- **Note**: this repository has no precedent for binary columns. See open point 1.
- **No inline uploads in message text**: files are attached as evidence items and shown beside the
  message.

### D10. Case references come from a per-year counter row

- **Decision**: `dsa_case_counters (year PK, last_number)`. Inside the transaction that records the
  statement: `INSERT … ON CONFLICT (year) DO UPDATE SET last_number = last_number + 1 RETURNING
  last_number`. A unique index on `case_reference` backs it.
- **Rationale**: FR-001 asks for consecutive numbers per year. The row lock serialises concurrent
  decisions and a rollback returns the number, so there are no gaps and no duplicates. A Postgres
  sequence would leave gaps and has no natural yearly reset.
- **Year**: the UTC year of the decision. Numbers past 999999 widen the field rather than wrap.

### D11. An outcome only undoes the decision it belongs to

- **Decision**: When the statement is recorded it stores a small **restriction snapshot**; applying
  an outcome compares it to current state under a row lock and acts only on a match.

  | Decision | Snapshot | "Still this decision" when | Overturn | Modify |
  |---|---|---|---|---|
  | Post hidden | `posts.hidden_at` | post exists, not deleted, hidden, same `hidden_at` | `Post#unhide!` | — |
  | Post removed | `posts.deleted_at` | post exists, same `deleted_at` | `PostDestroyer#recover` as the system user | recover, then hide without a notice |
  | Silenced | id of the `silence_user` history row, `silenced_till` | user silenced, latest silence history row is that id, no later unsilence | `UserSilencer.unsilence` | set an earlier `silenced_till` |
  | Suspended | `suspended_at`, `suspended_till` | user suspended and `suspended_at` equal | `UserSuspender.unsuspend` | set an earlier `suspended_till`, re-enqueue the expiry job |
  | Account deleted | — | — | record only, invite to register | — |
  | No action | resolved post id | post exists | reopen in the review queue with a system score and a note linking the case | — |

- **No match** (expired, lifted by hand, replaced by a later decision, post deleted by its author,
  account gone): nothing is changed. The outcome is still recorded with an application result of
  `nothing_to_apply` or `partially_applied` and a reason code that both the reviewer and the parties
  are shown (FR-040, edge cases "two decisions, one restriction" and "the thing to restore has
  changed").
- **Modify** needs a new small primitive, since nothing in core shortens a penalty today
  (`User::Suspend` and `User::Silence` both refuse an already-penalised user). The new date must be
  strictly earlier than the snapshot's end date; a date in the past ends the restriction at once.
- **Applying runs as the system user** in a job, so a category team member needs no permission they
  lack today for the mechanics. The staff action log names the reviewer who decided.
- **Replies removed together with a post** are not restored automatically; the reviewer is told.
  They are separate posts with their own authors and, where a statement exists, their own cases.

### D12. Deciding is a locked, once-only transition; applying is a retried job

- **Decision**: `Dsa::Appeals::DecideCase` locks the case row, refuses anything but an undecided
  case, re-checks reviewer eligibility inside the lock (FR-034), validates the outcome against the
  decision type, writes the outcome and enqueues `Jobs::DsaApplyAppealOutcome` after commit. The job
  locks the case again and is idempotent on `application_status`. On error it re-enqueues itself
  with backoff until 24 hours after the decision, then marks the case `failed`, raises an admin
  notice and notifies admins (FR-041).
- **Outcome messages are sent by the job, not by the decision**: on success, parties are told the
  outcome, the reason and what was changed. If applying fails for 24 hours they are told the outcome
  and reason and that it has not been applied yet. An upheld case has nothing to apply and notifies
  at once (FR-042).

### D13. Routing is stored as a rule and eligibility is computed live

- **Decision**: A case stores `routing` (`category_team` or `appeals_group`) and `category_id`, not a
  list of people or groups. Eligibility is evaluated on every request:
  - admin, or
  - `category_team`: member of any group currently moderating that category (and
    `enable_category_group_moderation` and `dsa_appeals_category_moderators` on), or
  - `appeals_group`: member of `dsa_appeals_group`;
  - and never a party to the case (by account, or by any of the account's addresses matching a
    party address), and never the recorded decision-maker;
  - when the decision-maker is unknown: only admins and appeals group members.
- **Rationale**: "A person who leaves the team loses access at once" and "if the category's groups
  are removed the case falls back to the appeals group" (edge case "team changes") follow without
  any synchronisation. A category whose team has no eligible member behaves as `appeals_group`.
- **Assignment** is by pick-up or by reassignment (admins and appeals group members), never to an
  ineligible person. An hourly job re-evaluates undecided cases: clears assignees who are no longer
  eligible, moves cases whose category team cannot hear them to the appeals group, and alerts admins
  about cases nobody can hear (FR-035).
- **Queue access** needs its own guardian check. `can_see_review_queue?` is false for a category
  moderator with an empty review queue (`lib/guardian/user_guardian.rb:340-353`) and knows nothing
  about `dsa_appeals_group`.
- **What a reviewer is shown** (FR-037): flaggers and review notes only to those who may see flags
  and the review item today; account records only to staff; post content only where their guardian
  can see the post; email addresses of parties to nobody but admins.

### D14. "No action" on a notice

- **Decision**: New service `Dsa::CloseNoticeWithNoAction`, offered as a button on the notice's
  group message to members of `dsa_notice_group` and admins. It records a statement of type
  `no_action` (status ready, minimal payload), adds the submitter as a party, marks the notice
  closed, posts a system small action in the notice message and emails the submitter the outcome
  with the reference, last day, link and an invitation.
- **Content concerned**: `content_url` is resolved to a post when it points at this forum. The
  snapshot is stored for reviewers; the submitter is shown it only if the content was visible to
  them when the notice was closed (signed-in confirmed account → that member's guardian, otherwise
  anonymous), the same rule as D8. They always see the URL and explanation they submitted.
- **Notices that led to a restrictive decision** (FR-008): when a statement is recorded for a post
  that open notices resolve to, those notices are closed as actioned and their submitters become
  parties to that decision.

### D15. Notifications, emails and live updates

- **Members**: a new core notification type (`dsa_appeal_update`) whose data holds only the case
  reference, an event key and the team name, and whose link is the case page. Suspended members
  cannot see the notification menu, so they additionally receive the email below.
- **Everyone without a usable account, and suspended members**: `DsaAppealMailer`, sent directly
  through `Email::Sender` like `DsaNoticeMailer` (the generic `UserEmail` job drops mail to
  suspended users, `app/jobs/regular/user_email.rb:113-119`). New-reply emails contain no
  conversation text, only the reference, the team name and the link; at most one per case per hour
  per party, with a signed stop link (FR-047). Outcome emails contain the outcome and the reason and
  are not subject to the stop link.
- **Locale**: the party's locale is captured from the request when they verify (`I18n.locale`,
  already resolved by `with_resolved_locale`) and mailers wrap in `I18n.with_locale`. Appeals pages
  for accountless visitors honour `Accept-Language` regardless of
  `set_locale_from_accept_language_header`, falling back to the site default (FR-055).
- **Live updates**: MessageBus publishes a content-free "case changed" ping, to the affected
  member's user id and to currently eligible reviewers' user ids. Clients refetch through the
  authorised endpoint. Accountless and appeal-mode clients have no MessageBus identity and refresh
  on focus and on a slow poll.

### D16. Register, export and dashboard

- **Register**: a read-only query over statements left-joined to cases; no table of its own. Public
  when the site is public, behind sign-in when `login_required` (the controller keeps
  `redirect_to_login_if_required`), 404 when `dsa_appeals_register_enabled` is off or appeals are
  off. Paginated and rate-limited per IP. The serializer has exactly seven fields.
- **Export**: a new `dsa_appeals_register` entity in `Jobs::ExportCsvFile`, admin-only through
  `Guardian#can_export_entity?` (`lib/guardian.rb:563-576`), sharing the register's query object so
  rows and columns cannot drift.
- **Dashboard**: three `Report`s (appeals filed, share overturned, median days to decision), each
  broken down by decision type, registered as KPI tiles (`AdminDashboardHighlights::KPI_REPORTS`).
- **Admin notice** (FR-053): a `ProblemCheck` that reports when `dsa_moderation_appeal_email` is set
  and `dsa_appeals_enabled` is off. A second check reports cases nobody can hear and outcomes that
  failed to apply.

### D17. Frontend shape

- **Routes**: `appeals` (index = My appeals or, signed out, the access form), `appeals.case`,
  `appeals.access`, `appeals.register`; `review.appeals` and `review.appeals.show`. Server routes
  render the Ember shell, following `DsaNoticesController#index`.
- **Appeal mode layout** (FR-029): the server preloads a small `dsaAppealSession` blob
  (`store_preloaded`) when an appeal-mode grant is valid. The existing `restricted-routing` service
  (`frontend/discourse/app/services/restricted-routing.js`, enforced in `routes/application.js`)
  confines the client to the `appeals.*` routes, and the appeals layout hides the site header and
  sidebar through the application controller properties and hider helpers the wizard and invite
  routes use. Server-side, HTML requests for any other page are redirected to `/appeals`. These are
  conveniences; enforcement is D1.
- **Editor**: FormKit with the `composer` control (the standard editor). `DEditor` reads
  `currentUser` preferences without a nil guard (`frontend/discourse/app/ui-kit/d-editor.gjs:210`),
  so principals without `currentUser` need a small guard there, or the plain textarea control as a
  fallback. See open point 6.
- **Uploads**: a small evidence uploader built on `UppyUpload` with `uploadUrl` pointed at the
  case's evidence endpoint and `preventDirectS3Uploads: true`.
- **Entry points**: user-menu profile tab item and `/my/appeals` redirect for members; an Appeals
  item in `components/reviewable/nav.gjs`; register link in the appeals layout.

### D18. Backfill

- **Decision**: A post-deploy migration assigns references (ordered by `created_at`, numbered per
  year) and deadlines (`created_at + greatest(180, current setting)` days) to existing statements in
  plain SQL, and seeds the counters. A one-off job then fills decision type, subject, decision-maker
  and snapshots using model code, from `user_histories` rows that carry the same `reviewable_id`
  (`acting_user_id`, `post_id`, `target_user_id`).
- **Unknown decision-maker**: when exactly one acting user cannot be established the column stays
  null and only admins and appeals group members may decide (edge case "decision-maker unknown").
- **Missing snapshot**: backfilled decisions whose restriction cannot be tied to current state apply
  as `nothing_to_apply`; the reviewer is told and can remedy by hand.
- The `discourse-migration` skill must be loaded before either migration is written.

### D19. Framework boundaries

- **JSON:API Kit**: not used and not changed. Existing DSA controllers are plain
  `ApplicationController` subclasses calling `Service::Base` services; the new ones follow that.
  Nothing under the Kit's paths in `CODEOWNERS` is touched.
- **Service framework** (`lib/service/`, same owner): used through its public API only.
- **UI kit**: owned paths (`**/ui-kit/`). The one possible change is the `DEditor` nil guard in D17;
  it needs the UI kit owner's agreement or the fallback is used.

## Open points for confirmation

None of these block the plan. Each has a decision above that the plan follows.

1. **Binary evidence storage in Postgres (D9)** has no precedent in this codebase. It is the only
   option found that keeps files private on local-store sites. Needs the eng lead's agreement, and a
   decision on the 10 MB cap.
2. **Category teams can overturn a hide.** FR-033 routes "post hidden" appeals to category teams,
   but category group moderators cannot unhide posts today (`lib/guardian/post_guardian.rb:505`).
   The plan follows the spec; the outcome is applied by the system. The spec's own reasoning for
   keeping account decisions away from category teams applies in a milder form here.
3. **Decisions with no outcome row (D6, type `other`)** are appealable with record-only overturns.
   The alternative is to make them not appealable in v1, which leaves queued-post rejections without
   an in-product appeal.
4. **Session exchange when a suspension ends (D1)** turns a scoped grant into a full session without
   a new sign-in. It satisfies US3 scenario 5 as written. Requiring a fresh sign-in would be simpler
   and stricter.
5. **Messages cannot be edited (D4)**, and **the 10-item evidence limit is counted per conversation**
   (a party together with their representatives), reading "per party per case" with representatives
   acting for the party.
6. **`DEditor` nil guard (D17, D19)** needs the UI kit owner.
7. **A "no action" statement** sits in the same table as statements destined for the DSA
   transparency database. Anything that later submits statements must skip `no_action`.
8. The spec's eight departures from the PRD (its Assumptions section) are carried into this plan
   unchanged and still await the PM, eng lead and Trust & Safety advisor.
