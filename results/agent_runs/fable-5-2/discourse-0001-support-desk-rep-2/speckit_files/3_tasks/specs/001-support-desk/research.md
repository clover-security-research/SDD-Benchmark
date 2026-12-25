# Phase 0 Research: Support Desk

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Every item was resolved by reading this repository. No `NEEDS CLARIFICATION` remains. Items marked **Verify in implementation** are facts that could not be settled by reading alone and have a named fallback.

Findings that shaped the design:

- `Email::Receiver` (`lib/email/receiver.rb`) has no plugin hook on the group path (`process_destination` → `create_group_post` → `create_reply`/`create_topic` → `create_post`). The only events fire after the post exists.
- Whisper visibility is per user: `Topic.visible_post_types(user)` adds whispers when `user.whisperer?`. 106 call sites in 49 files depend on that.
- `Email::AuthenticationResults#action` accepts a `gray` verdict (no `email_in_authserv_id` configured, or no result). "Not failed" is therefore not proof of the sender.
- `Middleware::AnonymousCache` stores a response only when the controller opted in (`ANON_CACHE_DURATION`), and its cache key knows nothing about plugin cookies. Under queue pressure `force_anonymous!` strips all cookies from GET requests.
- `FinalDestination::SSRFDetector.allowed_internal_hosts` is site-wide and skips IP filtering completely for a listed host. `FinalDestination.with_url_policy` is an existing thread-scoped policy hook checked on every redirect hop.
- `Email::MessageBuilder#subject` applies the `:message_builder_subject` modifier with options that include `topic_id`, for both `UserNotifications` and `GroupSmtpMailer`.
- The repository has `pdf-reader` only; no PDF writer.
- The JSON:API Kit (`lib/json_api_kit/`, owner listed in `CODEOWNERS`) may be used but not changed without the owner's approval.

---

## R1 — Packaging

- **Decision**: Bundled plugin `plugins/discourse-support-desk`, module `DiscourseSupportDesk`, Rails engine, `enabled_site_setting :support_desk_enabled` (default `false`). Every event handler, modifier, job and route returns early when the setting is off.
- **Rationale**: Required by the spec (FR-001) and matches `discourse-solved` and `discourse-data-explorer`.
- **Alternatives considered**: Core feature — rejected, the spec says bundled plugin.

## R2 — What a ticket is

- **Decision**: A ticket is the existing private-message topic of the group inbox plus one `support_desk_tickets` row (`topic_id` unique). Requester and participants remain `topic_allowed_users`, so existing delivery, search, bookmarks and review keep working (FR-007).
- **Rationale**: Reuses the group inbox instead of duplicating it; a dedicated table gives the constraints custom fields cannot.
- **Alternatives considered**: Topic custom fields — no unique `(desk, number)` constraint, poor querying for lists and dashboards. A new archetype — breaks FR-007.

## R3 — Reference allocation

- **Decision**: `UPDATE support_desk_desks SET last_ticket_number = last_ticket_number + 1 WHERE id = :id RETURNING last_ticket_number` in the same transaction that inserts the ticket, plus a unique index on `(desk_id, number)`. The counter is never decremented and deleted tickets keep their row (soft delete), so numbers are never reused. Bulk conversion runs in one job per desk under a `DistributedMutex` and allocates in `topics.created_at` order.
- **Rationale**: The row lock serialises concurrent creations (FR-004); no gaps from the allocator, none reused.
- **Alternatives considered**: PostgreSQL sequence per desk — DDL at runtime per desk and awkward on multisite. `MAX(number)+1` — races.

## R4 — When a ticket is created

- **Decision**: On `topic_created`, if the topic is a private message whose allowed groups include a desk's agent group, create the ticket: requester = topic author (or, for an agent-started message, the first non-agent allowed user; no ticket if there is none), status New, priority Normal. Idempotent on `topic_id`.
- **Rationale**: `Email::Receiver#create_post` triggers `topic_created` after the incoming email is linked, and messages composed in Discourse to the group fire the same event.
- **Alternatives considered**: Creating the ticket inside the receiver hook — would miss messages started in the UI.

## R5 — Reference in subjects and search

- **Decision**: Register `:message_builder_subject`; when `opts[:topic_id]` is a ticket, prefix the subject with `[PREFIX-N] ` unless that token is already present. Plugin mailers set the subject themselves. For FR-005 search: the agent ticket list accepts a reference in its search box, and a `ticket:SD-1042` advanced search filter is registered through `register_search_advanced_filter`.
- **Rationale**: One modifier covers notification mail and group SMTP mail without touching either mailer. `GroupSmtpMailer` passes `topic_id` (checked).
- **Alternatives considered**: Renaming the topic title to include the reference — changes what agents and search see and breaks if the title is edited.

## R6 — Inbound routing (core change C1)

- **Decision**: Add generic plugin extension points to `Email::Receiver` (see [contracts/core-extension-points.md](./contracts/core-extension-points.md)) and implement routing in `DiscourseSupportDesk::Inbound::Router`:
  1. Header threading is core's existing lookup, unchanged (FR-011).
  2. If no header match, scan the subject with `(?<![[:alnum:]-])PREFIX[- ]?(\d{1,9})(?![[:alnum:]])`, case-insensitive, for this desk's prefix only. Take the first candidate on which the sender is currently the requester, an active participant, or a desk agent (FR-012). This runs regardless of `allow_unknown_sender_topic_replies`.
  3. A candidate that exists but the sender is not on: new ticket, `possible_follow_up_of_id` set, nothing sent about the referenced ticket (FR-013). Non-existent numbers and other desks' prefixes: plain new ticket.
  4. A match on a Solved ticket past the reopen window, or on a Closed ticket: new ticket with `predecessor_id` (FR-062).
  The router records how the mail reached the ticket (`headers`, `reply_key`, `subject`) for the participant rules (R14).
- **Rationale**: These decisions must be made before the post exists; only the receiver knows the destination, the sender and the authentication result at that point.
- **Alternatives considered**: Moving the post afterwards from `post_created` — notifications are already enqueued and the sender may already have been granted access. Prepending modules onto the receiver from the plugin — breaks silently on core refactors.

## R7 — Verifying agent email (D2)

- **Decision**: An email is a *verified agent email* only when the From user is in the desk's agent or lead group **and** either (a) it was addressed to a reply-key address whose `PostReplyKey.user_id` is that user, or (b) `email_in_authserv_id` is configured, the From address was not substituted from another header, and the `Authentication-Results` verdict is `pass`. Anything else claiming an agent's address is stored as a `HeldEmail` (linked to the ticket if one matched, otherwise to the desk), not posted, no commands run, nothing sent outward; agents see it labelled "Unverified sender" with **Release** (post as that agent, body only, commands ignored) and **Discard** (FR-014, FR-016).
- **Rationale**: Core's `action` treats `gray` as acceptable; that is fine for a customer reply but not for an identity that can run macros. Reply keys are unguessable and bound to one user.
- **Alternatives considered**: Trusting core's `ensure_authenticated!` — passes when no authserv id is set. Dropping unverified mail — loses genuine agent mail on sites without inbound authentication.

## R8 — Email commands

- **Decision**: `Inbound::CommandParser` reads leading lines of the trimmed body while they match `\A#[a-z][a-z-]*\b`; it stops at the first other line. Recognised: `#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign me|@username`, `#macro <name>`. Recognised lines are removed. Any leading `#word` line that is unknown or has an invalid argument makes the whole email an internal note, sends nothing to the customer, and triggers a short feedback email to the agent naming the line (FR-017, FR-018). A valid command that cannot be applied (for example `#assign` to a non-agent) is reported the same way but the rest of the email proceeds. The parser only runs for verified agent emails; otherwise the text is left untouched (FR-019).
- **Rationale**: Fail-safe per D3. A Markdown heading (`# Title`, with a space) is not a command.
- **Alternatives considered**: Scanning the whole body — quoted text could replay commands.

## R9 — Internal notes (P1)

- **Decision**: Notes are `support_desk_notes` rows (raw, cooked, author, kind) with attachments tracked through `UploadReference`. They are read and written only through plugin endpoints guarded by `can_work_support_desk_ticket?`. System notes (unknown command, failed fetch, skipped macro action, cap reached) use the same table with a `kind` and the system user (FR-030).
- **Rationale**: Core decides whisper visibility per user, not per topic. Because notes are not posts, the customer-facing code (portal, mailers, customer transcript, group SMTP, digests, webhooks, search) has no query that can return them; FR-027's "no whisper rights elsewhere" needs no enforcement at all.
- **Alternatives considered**: Whisper posts with topic-aware visibility in core — 106 call sites, a leak for each one missed. Temporarily adding agents to `whispers_allowed_groups` — violates FR-027 outright. A hidden second topic per ticket — doubles topics and still relies on post visibility.
- **Consequence**: Notes do not get post features (revisions, bookmarks, reactions). v1 supports create, edit by author, delete by author or lead, and `@mention` notifications to desk agents only.

## R10 — Ticket timeline

- **Decision**: `support_desk_ticket_events` rows (type, actor or system, JSON details), written by the same services that make the change, in the same transaction (FR-065). Shown to agents in the ticket panel together with notes; pushed over MessageBus to the desk's agent and lead groups only.
- **Rationale**: Small-action posts are visible to everyone who can read the topic, including requesters with forum accounts, and would expose assignee names and macro use.
- **Alternatives considered**: Small-action posts — visibility problem above.

## R11 — Agent experience

- **Decision**: Tickets open on the normal message page. A ticket panel is rendered through an existing topic plugin outlet (candidates present in the codebase: `topic-above-post-stream`, `topic-area-bottom`, `after-topic-progress`; the final choice is made during UI work) with: status, priority, assignee, SLA due, requester, participants (+ suggestions), linked files, notes + timeline, note editor, "Export transcript". The desk has routes under `/support-desk/:desk_slug/` for tickets, macros, settings and dashboard; admin pages live under the plugin's admin route. Components use ui-kit `d-*` primitives and FormKit; styles are BEM under `.support-desk-*`. The assignee is `tickets.assignee_id` (P5).
- **Rationale**: Reusing the message page keeps posting, drafts, uploads and search as they are (FR-007).
- **Alternatives considered**: A separate ticket page re-implementing the post stream — large and divergent. Depending on the assignment plugin — plugins cannot rely on another plugin being enabled; if it is, it keeps working on the topic independently.

## R12 — Macros

- **Decision**: `Macros::Apply` (a `Service::Base` service) is the only way to apply a macro. Inputs: ticket, macro, actor (user or system), origin (`composer`, `email`, `api`, `sla_rule`), optional `post_id` when the composer already posted an edited reply. It takes a per-ticket `DistributedMutex`, checks `can_apply_support_desk_macro?` (system is allowed only from the SLA job), renders the reply (unless supplied), then runs each action through an action class that re-validates against the desk's *current* configuration and is idempotent. Skipped actions produce one system note; one `macro_applied` event lists performed and skipped actions (FR-035–FR-037).
  - Placeholders are replaced by a fixed lookup (no template engine); values are Markdown-escaped, stripped of `@`, HTML and URLs' active forms, and length-capped (FR-032).
  - "Add requester to group": group must be on the desk's grantable list at run time, must not be `automatic`, and must not be any desk's agent or lead group. Uses `group.add` and `GroupActionLogger` attributed to the actor (FR-034, FR-037).
  - Composer path: picking a macro fetches the rendered text into the composer; on submit the post carries `support_desk_macro_id` (via `add_permitted_post_create_param`) and the service runs the actions after the post is created.
  - SLA rules: a scheduled job every 5 minutes finds tickets whose `status_changed_at` is older than the rule's threshold and that have no `sla_rule_applied` event for that rule since entering the status.
- **Rationale**: One code path gives SC-010. Run-time validation implements D4 regardless of who wrote the macro or when.
- **Alternatives considered**: Running actions as the system user — the PRD's design, rejected by D4. Validating only when the macro is saved — configuration changes later.

## R13 — Portal (P2, P8)

- **Decision**:
  - Server-rendered controllers under `DiscourseSupportDesk::Portal::` at `/support-desk/portal/:desk_slug/…`, own layout, no Ember bootstrap, no preloaded site data. They skip `check_xhr`, `preload_json` and `redirect_to_login_if_required` (so login-required sites work) and never read or set the forum `current_user`.
  - Sign-in: `POST` always renders the same page. The lookup and email happen in a Sidekiq job. `RateLimiter` caps requests per address (5/hour) and per IP, swallowing the limit error. The token is 32 random bytes; only its SHA-256 is stored; 30-minute expiry; `GET` shows a confirmation page, `POST` consumes it atomically (`UPDATE … WHERE consumed_at IS NULL RETURNING`) (FR-046–FR-048).
  - Session: opaque random token in cookie `_sd_portal`, `HttpOnly`, `Secure` when the site is HTTPS, `SameSite=Lax`, `Path=/support-desk/portal`; digest stored in `support_desk_portal_sessions` with a 30-day expiry; "Sign out" deletes the row. Because of the cookie path the browser never sends it to forum URLs (FR-049).
  - Every request resolves the ticket through one scope — `Ticket.visible_to_portal_user(user)` (requester or non-removed participant) — and renders the same 404 for "not yours" and "does not exist" (FR-052). Suspended users and screened addresses cannot sign in and their sessions are rejected.
  - Caching: controllers never call the anonymous-cache opt-in and send `Cache-Control: no-store`. Only the sign-in form is static (FR-053).
  - Mutations are form `POST`s with Rails authenticity tokens (FR-054); replies are rate limited per portal user.
  - `.json` variants are the same actions with a JSON view built from the same view model (FR-055).
  - When core's load shedding has forced the request anonymous (`DISCOURSE_FORCE_ANON`), the portal responds 503 "busy, retry shortly" and leaves the cookie alone rather than showing the sign-in page.
  - Portal posts use `PostCreator` as the portal user and then the same service the inbound email path calls (status transitions, SLA, reopen).
- **Rationale**: Per-person pages become cheap (two indexed queries and an ERB render) which is how SC-005 is met without sharing responses (D6).
- **Alternatives considered**: Ember route with a staged-user login — signs the person in to the forum. Signed cookie without a server-side session — cannot be revoked. Varying the anonymous cache by cookie (`register_anonymous_cache_key`) — still a shared store keyed by a secret; one mistake serves another person's tickets.
- **Verify in implementation**: load test for SC-005; if the 300 ms target is missed, add per-session fragment caching keyed by session id and ticket `updated_at`, never a shared key.

## R14 — Participants

- **Decision**: `support_desk_participants` records every participant with source and optional `removed_at`; active participants are mirrored into `topic_allowed_users` so existing delivery applies. For desk tickets the plugin replaces core's `add_other_addresses` (through C1) with `Inbound::ParticipantCollector`, which keeps core's rules (skip the notification address, reply-key addresses, all group and category incoming addresses; `maximum_staged_users_per_email`; screened emails) and adds: skip desk agents' addresses; skip previously removed participants (creating a suggestion instead); if the email arrived by `subject` and the sender was not verified by authentication results, create `SuggestedParticipant` rows instead of adding (FR-021–FR-023). The "You've been added" email is sent by a job guarded by a unique `(ticket_id, user_id)` row and an `added_email_sent_at` stamp, and never in response to an auto-generated email (FR-024). Removal deletes the `topic_allowed_users` row and stamps `removed_at` in one transaction (FR-025).
- **Rationale**: Mirroring keeps the group inbox delivery path; the plugin table carries the history core does not have.
- **Alternatives considered**: Using only `topic_allowed_users` — cannot remember removals or sources.

## R15 — Outbound mail

- **Decision**: Customer replies keep using core delivery (notification mail or group SMTP), with the subject modifier from R5. Plugin mailers: acknowledgement, added, solved (requester variant with rating links), portal sign-in, agent command feedback. All are skipped when the triggering incoming email `is_auto_generated` or a bounce (FR-020). Bounces and auto-replies are recorded as core already does and additionally as a ticket event; they bypass the status/SLA/participant services.
- **Rationale**: Minimal new mail paths; none of them queries notes.

## R16 — SLA

- **Decision**: Desk `sla_policy` JSON holds first-response and resolution minutes per priority. Tickets store `first_response_due_at`, `resolution_due_at`, `first_responded_at`, `sla_paused_at`; `Sla::Clock` shifts the due times by the paused interval when a ticket leaves Pending/On hold (FR-069). The first public reply by an agent sets `first_responded_at`; notes never do (FR-029). `sla_due_at` shown in lists is the earliest unmet target. 24/7 clock in v1.
- **Alternatives considered**: Computing due times on read — makes list sorting and breach queries expensive.

## R17 — Linked files (core change C2, P7)

- **Decision**:
  - After a post is created from an email by the requester or an active participant, extract links whose host equals (case-insensitive, exact) a trusted host of the desk; enforce 5 per email and 20 per requester per day; excess listed in a system note (FR-040, FR-044).
  - `Jobs::DiscourseSupportDesk::FetchLinkedFile` downloads with `FileHelper.download(follow_redirect: true, max_file_size: 250 MB)` inside `FinalDestination.with_url_policy` (http/https only, standard ports) and the new `SSRFDetector.with_private_host_allowance(approved_hosts)`. The allowance admits RFC 1918 / unique-local addresses only for exactly those hostnames, and never loopback, link-local, unspecified or `blocked_ip_blocks` ranges. The check happens at connect time on the resolved address, on every hop (FR-041).
  - `origin_class` is `private_network` if any hop connected to a private address, else `public`.
  - Public: create the upload and append it to the post (system edit, no revision bump, no notification). Private: keep only the `LinkedFile` row; agents download through a Guardian-checked plugin endpoint; the portal shows name and size; never linked in posts or mail (FR-043). The upload is marked secure when secure uploads are enabled.
  - Reject by content type (`text/html`), by `authorized_extensions`, by size; record a system note with link and reason; retry at +5 and +30 minutes, then stop (FR-045).
  - Host approvals are `support_desk_file_host_approvals` rows created only by admins, logged with `StaffActionLogger#log_custom`; a lead adding a host that resolves privately produces a "waiting for admin approval" state visible in desk settings (FR-042).
- **Rationale**: The existing global allow-list is too broad and unfiltered; the scoped block mirrors the existing `with_url_policy` pattern.
- **Alternatives considered**: Adding hosts to `allowed_internal_hosts` — site-wide, bypasses loopback/metadata filtering. Resolving in the plugin and connecting by IP — breaks TLS hostname verification and races DNS.
- **Verify in implementation**: (1) `UploadCreator`/`UploadValidator` size limits for a 250 MB system-created attachment (`system_user_max_attachment_size_kb` exists for this purpose); if the site limit cannot be exceeded safely, cap at the site limit and report "too large". (2) Download timeouts for large files through `FileHelper.download` (`read_timeout`, total timeout options).

## R18 — Transcripts and PDF (core change C3, P6)

- **Decision**: `Transcripts::Document.build(ticket, audience: :customer)` returns a plain value object (header, entries, attachment list). `audience` defaults to `:customer`; only `:internal` runs the notes query and sets the "Internal — do not share" banner. Public entries come from one shared method so both outputs are identical for the public part (FR-058–FR-060). `Transcripts::PdfRenderer` (prawn, bundled Unicode font) turns the document into `<reference>-transcript.pdf`. Posts are rendered as text with links; attachments listed by name and URL. The solved-email job attaches the PDF unless it exceeds `email_total_attachment_size_limit_kb`, in which case the email points to the portal. The internal export is a streamed download behind `can_work_support_desk_ticket?`; there is no portal route to it.
- **Rationale**: A single builder with a defaulting audience argument implements D7; the customer branch contains no reference to the notes model.
- **Alternatives considered**: HTML-to-PDF via headless browser — heavy runtime dependency. Plugin-local gem — no bundled plugin does this.
- **Verify in implementation**: glyph coverage of the bundled font for CJK/RTL content; fallback font chain if needed.

## R19 — Solve, satisfaction, reopen

- **Decision**: `Tickets::ChangeStatus` is the single transition service. Entering Solved stamps `solved_at`, rotates `rating_token_digest`, writes the event, triggers the lifecycle event and enqueues one solved-email job per recipient keyed by `(ticket, solved_at)`. Rating: `GET /support-desk/rate/:token?rating=good` shows a confirmation form; `POST` records rating and comment, latest wins (FR-061). A customer reply to a Solved ticket inside the window sets it to Open; a scheduled job closes Solved tickets older than the window; later replies are routed to a new linked ticket by R6 (FR-062).

## R20 — Permissions (P4)

- **Decision**: A Guardian extension adds `can_see_support_desk?(desk)`, `can_work_support_desk_ticket?(ticket)`, `can_manage_support_desk?(desk)` (lead or admin) and `can_administer_support_desks?` (admin). Membership is checked at request time, so leaving the group removes access at once. The lead group is added to each ticket's `topic_allowed_groups` (and backfilled by a job when an admin changes it) so leads outside the agent group can open the conversation (FR-008). Field-level rules in controllers: admin-only attributes are simply not permitted parameters on the lead endpoints (FR-063).
- **Alternatives considered**: A core modifier on topic visibility for leads — another core change for something the allowed-groups model already expresses.

## R21 — API and the JSON:API Kit (P3)

- **Decision**: FR-064 is served by the plugin's conventional JSON controllers (`ApplicationController` subclasses, ActiveModel serializers), with `add_api_key_scope(:support_desk, …)` defining `read` and `write` scopes. The JSON:API Kit is not used in v1 and **no change to it is planned or needed**.
- **Rationale**: Half of the surface is commands (apply macro, add note, release held email) rather than resource CRUD, and the portal's `.json` must mirror HTML pages at the same address. Per `CLAUDE.md`, any Kit change needs its owner's approval; this design avoids depending on one.
- **Follow-up for the engineer**: if the team wants the ticket resource exposed through the Kit later, and that needs anything the Kit does not offer today, contact `@discourse/dev-xp` to coordinate with the owner listed in `CODEOWNERS` before any work on it.

## R22 — Audit

- **Decision**: Admin actions (desk creation, agent/lead group changes, grantable groups, host approvals) are written with `StaffActionLogger#log_custom`. All desk setting changes, including leads', are written to `support_desk_desk_changes` (who, field, old, new) and shown in desk settings (FR-066).

## R23 — Lifecycle events

- **Decision**: `DiscourseEvent.trigger` for `support_desk_ticket_created`, `…_status_changed`, `…_assigned`, `…_solved` with a payload built from ticket fields only. When the automation plugin is present, matching triggerables are registered from `lib/discourse_support_desk/discourse_automation/entry_point.rb`, as `discourse-solved` does (FR-068).

## R24 — Dashboard

- **Decision**: One endpoint per desk returning aggregates computed in SQL from tickets and events (per status, breaches, first-response time percentiles, satisfaction by agent). The by-agent breakdown is returned only to leads/admins; agents get desk totals and their own row (FR-067).

## R25 — Bulk conversion

- **Decision**: A lead selects group-inbox topics of the desk's group; a job converts them in `created_at` order under the desk mutex, status Open, author as requester, other non-agent allowed users as participants with source `conversion`, and with all customer mail suppressed (no acknowledgement, no "added") (FR-009).

## R26 — Testing strategy

- **Decision**: Standard plugin specs plus three gating suites under `plugins/discourse-support-desk/spec/`:
  - `abuse/` — forged agent From, guessed references, CC injection via subject-only mail, command lines from non-agents, macro group escalation, private-network links and redirect chains, token reuse (SC-008).
  - `leakage/` — for a ticket seeded with marker notes, assert the marker is absent from every mailer output, portal HTML and JSON, customer PDF text, lifecycle payloads; and that two portal sessions never see each other's tickets, including with the anonymous cache enabled (SC-006, SC-007).
  - `macro_parity/` — a matrix applying each macro fixture through composer, email, API and SLA rule and comparing resulting ticket state (SC-010).
  Core changes C1 and C2 get their own specs in core.
