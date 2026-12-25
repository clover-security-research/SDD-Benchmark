# Phase 0 Research: Support Desk

**Feature**: `001-support-desk` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every item below was decided from the specification and from what the repository contains today; items that need a named person's approval before implementation are collected in [Approvals required before implementation](#approvals-required-before-implementation).

Repository facts quoted here were read from this checkout (paths are project-relative).

---

## R1. Where the feature lives

- **Decision**: A new bundled plugin, `plugins/discourse-support-desk`, enabled by the site setting `support_desk_enabled` (default `false`), laid out like `plugins/discourse-assign` (`plugin.rb`, `app/`, `lib/discourse_support_desk/engine.rb`, `config/settings.yml`, `config/routes.rb`, `db/migrate`, `assets/javascripts/discourse`, `spec/`, `test/javascripts`).
- **Rationale**: The spec requires a bundled plugin, off by default, following the assignment plugin's layout (FR-001, Dependencies). `enabled_site_setting` plus `requires_plugin` on every controller gives the "feature disabled → not found, mail falls back to group inbox" edge case for free.
- **Alternatives considered**: Building in core (rejected: spec says plugin; feature is optional). Extending `discourse-assign` (rejected: unrelated ownership, and assign may be disabled independently).

## R2. Ticket = existing group-inbox topic plus plugin tables

- **Decision**: A ticket is a row in `support_desk_tickets` with a unique `topic_id` pointing at the existing private-message topic. Status, priority, assignee, SLA and requester live on the ticket row; replies stay ordinary posts. Tags use core tagging on the topic.
- **Rationale**: FR-007 requires search, bookmarks and review queues to keep working unchanged. Dedicated tables (rather than topic custom fields) are needed for the unique `(desk_id, number)` constraint, indexed portal and dashboard queries, and foreign keys.
- **Alternatives considered**: Topic custom fields (rejected: no uniqueness or efficient filtering/sorting). A separate conversation store (rejected by FR-007).

## R3. Sequential, never-reused ticket numbers (FR-004)

- **Decision**: `support_desk_desks.next_ticket_number` is incremented with a single `UPDATE … SET next_ticket_number = next_ticket_number + 1 WHERE id = ? RETURNING next_ticket_number - 1`, executed inside the same transaction that inserts the ticket, with a unique index on `(desk_id, number)`. Deleting a ticket's topic keeps the ticket row (the topic is soft-deleted; the row is never destroyed), so the number is never freed.
- **Rationale**: The row lock taken by `UPDATE` serialises concurrent creators and yields consecutive numbers (acceptance scenario 1.5). The unique index is the backstop.
- **Alternatives considered**: A Postgres sequence per desk (rejected: sequences skip numbers on rollback, so numbers would not be consecutive, and they are per-desk DDL). `MAX(number) + 1` (rejected: racy; reuses a number after deletion). `DistributedMutex` (rejected: unnecessary when the row lock does the job).

## R4. Hooking inbound group email — needs a core change

- **Finding**: `Email::Receiver#create_group_post` (`lib/email/receiver.rb`) routes group mail with no plugin extension point. Only `DiscourseEvent.trigger(:topic_created | :post_created, …)` fires afterwards, which is too late to (a) choose a different target topic, (b) rewrite the body, (c) change the post type, (d) stop `add_other_addresses` from inviting every To/CC address, or (e) hold the email. Threading today matches `IncomingEmail.message_id` / `EmailLog.message_id`; with `group.allow_unknown_sender_topic_replies` it adds *any* sender who knows a message id to the topic.
- **Decision**: Add one small, generic delegation point to core: when the destination is a `Group`, the receiver asks registered *group inbox handlers* whether one claims the group; if so, it hands over a narrow, read-mostly context object and the handler returns a routing decision that core then executes with its existing `create_topic` / `create_reply` code. The contract is in [contracts/core-extension-points.md](./contracts/core-extension-points.md). Core keeps doing everything it does today before that point (bounce handling, screened emails, `maximum_recipients_per_new_group_email`, body selection, auto-generated detection, attachment handling, staged-user creation).
- **Rationale**: Every desk rule about inbound mail (FR-011 to FR-025) is a routing or post-shaping decision. Making the decision in the plugin and leaving execution in core keeps the core diff small and avoids re-implementing the receiver. Described by mechanism in core, per the repository rule against naming plugin features in core comments.
- **Alternatives considered**:
  - *Monkey-patching `Email::Receiver` from the plugin* (rejected: brittle against a 1,900-line class that changes often; invisible to its reviewers).
  - *A custom poller via `register_email_poller`* (rejected: that replaces fetching, not routing).
  - *Reacting to `:post_created` and moving posts afterwards* (rejected: by then core has already invited To/CC addresses, sent notifications and possibly attached a stranger to a ticket — exactly what FR-012, FR-013, FR-017 and FR-018 forbid).
- **Approval**: Core change; see approvals A1.

## R5. Matching an email to a ticket (FR-011 to FR-014)

- **Decision**: Inside the handler, in this order:
  1. **Header match** — reuse core's message-id lookup (`IncomingEmail` / `EmailLog` for the first `In-Reply-To` and up to five `References`), restricted to topics that are tickets of the addressed desk.
  2. **Subject match** — only if (1) finds nothing: scan the subject with `/(?<![A-Za-z0-9])PREFIX[\s-]?(\d{1,9})(?![0-9])/i` for the addressed desk's prefix only; of several hits, take the first whose ticket already has the sender on it.
  3. **Sender gate** — whichever way a ticket was matched, attach only if the sender's user is the requester, a current (non-pending, non-removed) participant, or an agent/lead of the desk. The group's `allow_unknown_sender_topic_replies` flag is neither consulted nor changed.
  4. **Otherwise** — create a new ticket; if a ticket was matched but the gate failed, store `possibly_related_ticket_id` on the new ticket (agents see "possibly related to SD-1042" with one-step merge). The acknowledgement sent to the stranger is the ordinary new-ticket acknowledgement with the *new* reference, so nothing reveals whether the guessed one exists.
- **Rationale**: Implements spec decision 2. Header precedence is acceptance scenario 1.6. Being *on the ticket* is the only thing that grants attachment, so references and predictable message ids are not credentials (SC-007).
- **Alternatives considered**: Turning on `allow_unknown_sender_topic_replies` for desk groups (rejected: adds strangers to the topic). Random references (rejected: the PRD wants short sequential ones).

## R6. What counts as a *verified* sender (FR-016 to FR-018)

- **Finding**: `Email::AuthenticationResults` parses `Authentication-Results` and trusts only headers whose authserv-id equals `SiteSetting.email_in_authserv_id`; with no authserv-id configured its verdict is always `:gray`. Core's own gate (`ensure_authenticated!`) only blocks on `:fail`. `Email::Receiver` also tracks `@from_email_substituted` (sender taken from a header the verdict does not cover). Reply-key addresses (`PostReplyKey`) are per-user, per-post and unguessable, and core already refuses a reply-key email whose sender is not the key's user.
- **Decision**: An inbound email is **verified** for the user resolved from its From address when either:
  - **(V1) aligned DMARC pass** — `email_in_authserv_id` is configured, the sender address was not substituted, and the verdict is exactly `:pass` (not `:gray`); or
  - **(V2) personal reply key** — the email was addressed to a reply-key address whose `PostReplyKey.user_id` is that user and whose post belongs to the ticket, and the verdict is not `:fail`.

  Everything else is **unverified**. The verdict is computed by core and exposed read-only on the handler context; the plugin does not re-parse headers.
- **Consequences applied by the handler**:

  | Claimed sender | Verified | Result |
  |---|---|---|
  | Agent / lead of the desk | yes | Post as the agent, run commands, never add as participant (FR-019 to FR-023) |
  | Agent / lead of the desk | no | Hold: nothing is posted publicly, no command runs, nothing goes to the customer; a held-email record plus an agent-only note are created (FR-017) |
  | Requester / participant | yes | Post; add new To/CC addresses as participants (FR-018, FR-025) |
  | Requester / participant | no (and verdict is not `:fail`) | Post, flagged "unverified" for agents; new To/CC addresses stored as *pending* participants, sent nothing |
  | Anyone | verdict `:fail` | Core's existing behaviour (`AuthenticationFailedError` → held/rejected) applies unchanged |
  | Anyone else | — | New ticket (R5) |

- **Rationale**: Spec decision 3 asks planning to settle acceptable evidence and suggests exactly these two. Requiring `:pass` rather than "not fail" is the difference between proof and absence of disproof. V2 lets agents work by email on sites without an authenticating inbound path, as long as reply-by-email is on.
- **Operational note**: Sites that want V1 must set `email_in_authserv_id`; the desk admin page shows a warning when it is blank and reply-by-email is off, because then no agent email can be verified.
- **Alternatives considered**: From-address match alone (the PRD's design; rejected in the spec). Per-agent secret token in the body (rejected: new secret to manage, leaks in quoted history). S/MIME or PGP (out of proportion for v1).
- **Review**: The email and notifications reviewer named in the PRD should review this (spec Dependencies).

## R7. Email commands (FR-020 to FR-024)

- **Decision**: A pure parser, `DiscourseSupportDesk::EmailCommands.parse(body)`, run only for verified agents, on the body *after* core has trimmed quoted history and split off the elided part. It consumes leading lines (blank lines before the first command are skipped) while each matches `^#(\w+)(?:\s+(.*))?$`, and stops at the first line that does not. It returns `{ commands:, rejected:, body: }`. Commands are executed through the same services the UI uses, as the agent. Grammar in [contracts/email-commands.md](./contracts/email-commands.md).
- **Fail-closed note rule (FR-023)**: the post becomes an internal note when any of these holds: a leading `#note`; the email replies (by reply key or `In-Reply-To`) to a post that is an internal note; or a line matching `^\s*#note\b` appears anywhere in the first 10 lines of the trimmed body (a misplaced or mangled `#note`). In the last case an agent-only notice says why it was kept internal.
- **Rationale**: Parsing after trimming is what keeps command-like lines in quoted history from running (scenario 4.9). Running through shared services is what gives identical permission checks (FR-020, FR-036).
- **Alternatives considered**: Subject-line commands (rejected: mail clients rewrite subjects). Commands anywhere in the body (rejected by FR-020).

## R8. Internal notes = whisper posts with per-ticket visibility — needs a core change

- **Finding**: Whisper visibility is site-wide: `User#whisperer?` (`app/models/concerns/roleable.rb`) checks `whispers_allowed_groups`, and is consulted directly in about thirty places (`Topic.visible_post_types`, `Guardian#can_see_whispers?(_topic)`, `Guardian#can_create_whisper?`, `PostCreator`, `UserNotifications.get_context_posts`, tracking-state queries, search, …). `Guardian#can_see_whispers?` already accepts a topic but ignores it. `PostAlerter` already calls `can_see_whispers?(post.topic)`.
- **Decision**: Internal notes are whisper posts (`Post.types[:whisper]`) on the ticket topic. Core gains a topic-aware whisper check with a plugin modifier that can only *widen* access for a given `(user, topic)` pair; the plugin answers `true` only when the topic is a ticket and the user is in that desk's agent or lead group. The call sites that decide visibility or creation for a *specific topic* are switched to the topic-aware check; site-wide call sites are untouched, so agents gain nothing outside desk tickets (FR-029). Contract and call-site list in [contracts/core-extension-points.md](./contracts/core-extension-points.md).
- **Why whispers rather than a plugin table**: every customer-facing path in core (group SMTP mail, notification mail and its context posts, digest, topic JSON for non-whisperers, search, RSS, onebox) already excludes whispers, and has done for years. Reusing the type inherits those guarantees for FR-030, and keeps notes in the composer, topic stream, notifications, reply-by-email, bookmarks and search for agents (FR-007).
- **Known limitation (accepted)**: unread counters that use `highest_staff_post_number` remain site-wide; an agent who is not a site-wide whisperer is notified of notes (via `PostAlerter`) and sees them in the topic, but the topic-list unread badge does not count them. Recorded in quickstart as a known gap.
- **Defence in depth for FR-030**: the plugin never relies on "not a whisper" alone. Portal pages, portal JSON, the added-email and the customer transcript all read posts through one query object, `DiscourseSupportDesk::PublicReplies`, which is an **allow-list**: `post_type = regular AND deleted_at IS NULL AND hidden = false AND user_deleted = false`, cooked output only. Agent-only system notes are whispers (or whisper small-actions) by construction.
- **Alternatives considered**:
  - *Notes in a plugin table rendered beside the stream* (the fallback if A2 is refused): no core change and fail-closed by construction, but re-implements composer, notifications, reply-by-email for notes (FR-023), uploads, search and bookmarks, and breaks FR-007 for notes.
  - *Adding desk agent groups to `whispers_allowed_groups`* (rejected by FR-029: grants whisper access site-wide and changes the setting).
- **Approval**: Core change; see approvals A2.

## R9. Subject tagging (FR-005)

- **Finding**: `Email::MessageBuilder#subject` ends with `apply_modifier(:message_builder_subject, subject, @opts, @to)`; both `GroupSmtpMailer` and `UserNotifications` pass `topic_id` and `post_id` in the options.
- **Decision**: The plugin registers `:message_builder_subject` and, when `opts[:topic_id]` is a ticket topic, ensures the subject contains `[PREFIX-N]` exactly once (after any `Re:`). Plugin-owned mailers (acknowledgement, added, solved, sign-in link) put the reference in their own subject templates.
- **Rationale**: Existing extension point; no core change. One ticket lookup per outgoing ticket email.
- **Alternatives considered**: Writing the reference into the topic title (rejected: changes what agents and search see, and survives feature disable).

## R10. Participants (FR-025 to FR-028)

- **Decision**: `support_desk_ticket_participants` is the source of truth; an *active* participant is mirrored into `topic_allowed_users` (so core delivers ticket mail to them), a *pending* or *removed* one is not. The handler tells core to skip `add_other_addresses` for ticket mail and does its own, applying: skip desk addresses, all group incoming addresses, reply-key and notification addresses, agents' and leads' addresses; honour `SiteSetting.maximum_staged_users_per_email`; overflow goes into an agent-only note. Removal deletes the `topic_allowed_users` row and marks the participant removed in one transaction; portal authorisation reads the participant table on every request, so existing sessions lose the ticket immediately. A removed participant is not re-added by their own mail (their mail goes down the "stranger" path, R5).
- **Rate limits (FR-028)**, via core `RateLimiter`: per sender user, at most `support_desk_max_added_emails_per_sender_per_day` (default **20**) added-emails and `support_desk_max_acknowledgements_per_sender_per_hour` (default **5**) acknowledgements; beyond the cap the participant is stored as pending (no mail) / the acknowledgement is skipped, with an agent-only note.
- **Alternatives considered**: Using `topic_allowed_users` alone (rejected: cannot express pending, removed, or how someone was added).

## R11. Requester portal: rendering, session, CSRF, caching (FR-039 to FR-049)

- **Decision — rendering**: Server-rendered pages on the existing `no_ember` layout, served by plugin controllers under `/support`. Each action builds one serializer payload; `format.html` renders an ERB view from it and `format.json` returns it, so pages and data are the same object under the same checks (FR-045).
- **Rationale**: The portal user must never look signed in to the forum (FR-040, SC-014). The Ember app assumes a forum identity (preloaded current user, message bus, site JSON), cannot boot for anonymous visitors on `login_required` sites, and would require the portal credential to be readable outside `/support`. Server rendering keeps the cookie on `Path=/support`, needs no forum bootstrap, and comfortably meets 300 ms at the stated 4–5 requests/second. This is a deliberate exception to the repository's "build UI from ui-kit / FormKit" rule, which governs the Ember application; it is recorded under Complexity Tracking in the plan. All *agent* UI follows that rule.
- **Decision — sign-in links**: `support_desk_portal_tokens` stores only `token_hash` (same approach as `EmailToken.hash_token`); the raw token (≥ 32 random bytes, URL-safe) exists only in the email. `GET /support/sign-in/:token` renders a confirmation page with a button and changes nothing; `POST /support/sign-in` with the token consumes it atomically (`UPDATE … WHERE token_hash = ? AND used_at IS NULL AND expires_at > now() RETURNING user_id`). Mail scanners issue GETs, so they cannot consume a link (spec decision 8). Expiry 30 minutes.
- **Decision — uniform response (FR-039)**: `POST /support/sign-in-link` always renders the same page; lookup and mail are done in a Sidekiq job enqueued unconditionally, so response time does not depend on whether the address has tickets. Rate limits: **3 per address per hour**, **10 per IP per hour** (settings below); hitting the per-address limit is silent, hitting the per-IP limit returns 429 regardless of address.
- **Decision — session (FR-040)**: `support_desk_portal_sessions` stores `token_hash`, `user_id`, `expires_at` (30 days), `revoked_at`, `last_seen_at`. Cookie `_sd_portal`: `HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/support`. Portal controllers inherit from a plugin base controller that never consults or sets `current_user`, skips `check_xhr` and `redirect_to_login_if_required`, and resolves a `PortalUser` from the cookie on every request. Nothing in the portal writes `last_seen_at`/`UserVisit` on the user. Sessions are revoked on sign-out and when the user is anonymised, deleted, suspended or merged away (event hooks `:user_anonymized`, `:user_destroyed`, `:user_suspended`, `:merging_users`).
- **Decision — CSRF (FR-047)**: Portal forms use Rails' authenticity token bound to the Rails session (`protect_from_forgery with: :exception` in the portal base controller), plus `SameSite=Lax` on the portal cookie. The rating confirmation form and sign-in confirmation form carry the same token.
- **Decision — caching (FR-046)**: `Middleware::AnonymousCache` only stores a response when a controller opts in through `ANON_CACHE_DURATION`; portal controllers never opt in, and every personalised response sets `Cache-Control: no-store, private` and `Vary: Cookie`. A request spec asserts two sessions hitting `/support/my` and `/support/my.json` concurrently never see each other's data and that the anonymous cache has no entry for those paths. Only `GET /support` (the sign-in form, identical for everyone) may be cached.
- **Decision — "not found" parity (FR-042)**: one code path raises `Discourse::NotFound` for unknown reference, wrong desk, not-your-ticket and removed participant alike; the reference is parsed case-insensitively.
- **Decision — attachments (FR-048)**: `GET /support/my/:reference/attachments/:upload_id` checks that the upload is referenced by a public reply of a ticket the portal user is on, then streams it (or redirects to a short-lived signed URL when uploads are in an object store with secure uploads on). Upload URLs in rendered post HTML are rewritten to this route.
- **Performance (SC-003)**: list query is a single indexed query on `(requester_id)` ∪ participant join, 30 rows, no N+1 (`includes(:topic, :desk)`); ticket page preloads posts and uploads. A load test (5,200 views / 20 min while 1,400 tickets are solved in an hour) is a planned task; no shared caching is used to hit the target.
- **Alternatives considered**: Ember routes for anonymous users (rejected above). Reusing `EmailToken` + a real forum login (rejected by FR-040: creates a forum session). Signed stateless cookie (rejected: cannot be revoked per FR-040). `SameSite=Strict` (rejected: the link in the email is a cross-site navigation; the POST that follows is same-site either way).

## R12. Linked-file fetching and SSRF (FR-050 to FR-057)

- **Finding**: `FileHelper.download` wraps `FinalDestination` (`max_redirects`, size cap, validates each hop) and `FinalDestination::HTTP` filters resolved IPs at connect time through `FinalDestination::SSRFDetector`. The only bypass is `SiteSetting.allowed_internal_hosts`, an admin-only site setting. The repository's security rules require every hop to be validated and TLS verification never weakened.
- **Decision**: A desk's trusted hosts are an **application-level allow-list checked before any network activity** and are *never* passed to anything that relaxes address filtering. A link is eligible only if `URI.parse` succeeds, scheme is `https`, there is no userinfo, the port is absent or 443, and `uri.host.downcase` (IDNA-normalised, trailing dot stripped) **equals** a trusted entry — no suffix or subdomain matching. The fetch then goes through `FileHelper.download(…, follow_redirect: true, validate_uri: true)` / `FinalDestination`, which applies the connect-time IP filter to the first request and to each of at most 5 redirect hops; redirect hops must be `https` and pass the same public-or-admin-approved address rule, but need not themselves be on the trusted list (file-sharing hosts redirect to their own CDNs). An internal host is therefore reachable only if a site admin has put it in `allowed_internal_hosts` — exactly FR-053 — and there is no desk-level or lead-level way to grant that.
- **Host-entry validation (FR-052)**: a lowercase DNS host name with at least one dot, no IP literal (v4, v6, decimal/hex forms), no wildcard, path, port, userinfo or scheme; max 253 characters; max 50 entries per desk.
- **Limits (FR-050, FR-056)**: size = `min(250 MB, site attachment limit)`; default caps via settings — **5 links per email**, **20 fetched files per ticket**, **30 per sender per day**. Enforced before download where `Content-Length` is present and while streaming otherwise.
- **Untrusted content (FR-055)**: the file becomes an ordinary `Upload` created through `UploadCreator` as the email's sender, so site extension rules, SVG/HTML sanitising and attachment (not inline) disposition apply; a response whose type is `text/html` when the link did not end in an allowed extension is treated as "sign-in required".
- **Failure handling (FR-057)**: `support_desk_linked_files` tracks `status`, `attempts`, `failure_reason` (an enum: `unreachable`, `too_large`, `sign_in_required`, `type_not_allowed`, `blocked_address`, `over_limit`); a Sidekiq job retries at +5 min and +30 min, then stops. Agent-only notes show the link and the enum's translated text only — never response bodies, headers or resolved addresses. For `blocked_address` on an internal host the text says admin approval is needed (scenario 8.4).
- **Not fetched**: links in emails from agents/leads, in auto-generated mail, and in posts created outside inbound email.
- **Rationale**: Spec decision 6. Keeping "which hosts do we trust to hold customer files" and "which internal hosts may the server reach" as two separate lists with two separate owners is the whole fix.
- **Alternatives considered**: Passing lead hosts as allowed internal hosts (the PRD's §7.4; rejected in the spec). Requiring every redirect hop to be on the trusted list (rejected: breaks the shipped defaults such as `we.tl` → `wetransfer.com` → storage CDN; the address rule still holds on every hop).

## R13. PDF transcripts — needs a new dependency

- **Finding**: The repository has no PDF generator (`Gemfile` contains only `pdf-reader`, a parser). No bundled plugin declares its own gems.
- **Decision**: Add the `prawn` gem to the core `Gemfile` with `require: false` and build `DiscourseSupportDesk::Transcript::Renderer` on it. The renderer takes a list of *entries* and draws text only: author, timestamp, plain text derived from cooked HTML (Nokogiri text extraction with paragraph/list/quote/code handling), and attachment **names**. It never loads images or URLs, so producing a transcript cannot cause outbound requests (FR-060). A Unicode TrueType font is bundled in the plugin for non-Latin text.
- **Two audiences, one renderer (FR-059)**: the audience is chosen by which *entry builder* feeds the renderer, not by a flag inside it:
  - `Transcript::CustomerEntries` → `PublicReplies` only (R8 allow-list).
  - `Transcript::InternalEntries` → the same entries plus whispers, labelled, and an "Internal copy" banner on every page.

  The solved mailer accepts only a `CustomerTranscript` value object (type-checked); there is no parameter anywhere in the mail path that selects the internal audience. A spec renders both for a ticket with notes and asserts (a) the customer PDF text contains none of the note bodies and (b) public entries are identical in both.
- **Asynchrony**: transcript generation and the solved email run in a Sidekiq job enqueued after the status change commits, so large tickets do not delay the change (edge case "Very large tickets").
- **Alternatives considered**: Headless-browser HTML-to-PDF (rejected: heavy runtime dependency, and an HTML renderer fetches remote images by default, directly against FR-060). `wkhtmltopdf` wrappers (rejected: unmaintained binary, same fetch problem). Hand-written PDF (rejected: fonts/Unicode). Shipping the gem via plugin `gem` declaration (rejected: bundled plugins in this repository do not do this).
- **Approval**: New dependency; see approvals A3. If refused, FR-058/FR-059 cannot ship as specified (transcripts are PDF-only in v1) and the PM must choose between a different approved library and deferring transcripts.

## R14. Satisfaction rating links (FR-061)

- **Decision**: One row per (ticket, recipient) in `support_desk_rating_tokens` storing `token_hash`, created when the solved email is built. The email's Good/Bad links are `GET /support/rate/:token?rating=good|bad`, which render a confirmation page (pre-selected choice, optional comment) and record nothing. `POST /support/rate` records the rating (`rating`, `rating_comment`, `rated_by_id`, `rated_at`); a later POST replaces it. The token authorises only that; it sets no cookie and starts no session. Tokens expire 30 days after the solved email.
- **Rationale**: GET is safe, so scanners cannot record ratings (scenario 5.5).

## R15. Macros and the single apply path (FR-032 to FR-038)

- **Decision**: One service, `DiscourseSupportDesk::Macros::Apply`, is the only code that applies a macro. Inputs: ticket, macro, `actor` (an agent `User`, or `:system` with the SLA rule), and `route` (`composer | email | api | sla_rule`) used only for the timeline. For each action, in order, it calls an action class whose `check` runs **at apply time** against current desk configuration and, for agent routes, the agent's guardian; failures are skipped and collected into one agent-only note; the rest still run.
- **Group grants**: `add_requester_to_group` succeeds only if the group id is in `support_desk_desk_grantable_groups` for this desk **now**, the group is not automatic, and is not the desk's agent or lead group. The same predicate is enforced when a site admin edits the grantable list and when a macro is saved (so the picker and a direct API call behave the same), but only the apply-time check is authoritative. The membership is added with `group.add(user)` and logged through `GroupActionLogger#log_add_user_to_group` with the applying agent as acting user — or, for SLA rules, the system user with the rule and the lead who last configured it in the subject line — and a ticket event.
- **System authority without privilege escalation**: macros keep working after their author leaves because nothing is checked against the *author*. The system route is bounded by desk configuration, which only site admins (grantable groups, agent/lead groups) and leads (rules) control (FR-035).
- **Composer route**: the reply text is rendered server-side (`GET …/macros/:id/preview?ticket_id=`), inserted into the composer for editing, and the actions run when the agent submits, by calling the same `Apply` service — so the composer cannot diverge.
- **Placeholders**: only the four named ones, replaced by plain-text values with Markdown control characters escaped; unknown `{{…}}` are left as typed.
- **Tags**: `add_tags` goes through `DiscourseTagging` with the applying agent's guardian (system guardian for SLA rules, limited to existing tags), so tag restrictions apply.
- **SLA-rule visibility (FR-037)**: `support_desk_macros.updated_by_id/updated_at`; an SLA rule stores `macro_reviewed_at`; the rules list flags "macro changed since this rule was last reviewed" when the macro is newer, and a desk event is written on every macro edit.
- **Alternatives considered**: Building on `discourse-templates` (rejected: text only, no actions, different permission model). Storing actions as free-form JSON without per-type classes (rejected: validation and apply-time checks need a typed registry).

## R16. Status machine and SLA (FR-062 to FR-064, FR-037)

- **Decision**: `Tickets::ChangeStatus` is the only writer of `status`. Automatic moves are triggered from `:post_created`: first public reply by an agent/lead moves New → Open; a public reply by requester/participant moves Pending/On hold → Open, and Solved → Open inside the reopen window. Auto-generated mail and whispers never move status. A scheduled job (every 10 minutes) closes tickets solved longer ago than the window; the inbound handler opens a *new linked* ticket (`predecessor_ticket_id`) for replies to Closed tickets (same sender gate as R5).
- **SLA**: policy stored on the desk as JSON `{priority → {first_response_minutes, resolution_minutes}}`. Ticket columns `first_response_due_at`, `resolution_due_at`, `sla_paused_at`, `sla_paused_seconds`, `first_responded_at`, `solved_at`; due times are recomputed on priority change and shifted on leaving a paused status. 24/7 clock.
- **SLA rules**: `support_desk_sla_rules` (condition status, duration, macro). A scheduled job every **5 minutes** (inside the 10-minute requirement) selects tickets whose `status_changed_at` is older than the duration and that have no `support_desk_sla_rule_runs` row for `(rule_id, ticket_id, status_changed_at)`; the unique index on that triple gives "at most once per time the condition is met", including under concurrent job runs.
- **Solved email exactly once (FR-058, scenario 5.8)**: the job is enqueued only on a transition *into* Solved from a different status.

## R17. Agent-facing API (FR-067) — using the JSON:API Kit as it exists

- **Finding**: The Kit (`lib/json_api_kit`, `app/controllers/json_api_kit`) is owned per `CODEOWNERS` and, per repository rules, must not be changed without its owner's request or approval. It is already used from a plugin (`plugins/discourse-data-explorer`): a `JsonApiKit::Resource` with `namespace`, a `scope` block that receives the guardian, typed attributes with per-user/per-record `readable:`, `has_one`/`has_many`, filters, sorts, paging; and a `JsonApiKit::BaseController` providing `index`/`show`, with `create`/`update`/`destroy` written as service calls that end in `render_document` / `render_validation_errors`.
- **Decision**: Build the desk API under `/api/support-desk/…` with the Kit's **existing** public API only, and make **no change** to any Kit path. Resources: desks, tickets, macros, ticket events (read), notes (create), macro applications (create). Each resource's `scope` is limited by the guardian to desks the user is an agent/lead of (admins: all). "Apply a macro" and "add an internal note" are modelled as *creating* a resource (`macro-applications`, `notes`) because the Kit serves resources, not RPC actions. Writes call the same services as the UI and email routes. Contract in [contracts/agent-api.md](./contracts/agent-api.md).
- **API keys**: `add_api_key_scope(:support_desk, { read: { actions: [...] }, write: { actions: [...] } })` gives separate read and write scopes (existing plugin API, not part of the Kit).
- **If the Kit turns out not to support something this plan assumes** (for example a create endpoint whose response is a different resource type, or nested collection routes): do **not** modify the Kit. Stop, tell the engineer what the Kit cannot do and how it affects FR-067, and ask them to contact `@discourse/dev-xp` to coordinate with the listed owner. The fallback that needs no Kit change is to drop the affected endpoint from the Kit-based API and expose it only through the plugin's ordinary internal controller until the owner decides.
- **The Ember agent UI** uses plain plugin controllers under `/support-desk/…` (serializers + services), the way `discourse-assign` does; these are internal, not the documented API.
- **Alternatives considered**: A bespoke REST API (rejected: the site's direction is the Kit; spec says use existing capabilities). Extending the Kit with custom actions (rejected: not ours to change).

## R18. Agent UI

- **Decision**: Ember, in `assets/javascripts/discourse`, JavaScript (business logic) with Glimmer components: a ticket sidebar rendered through an existing topic plugin outlet on ticket topics (status, priority, assignee, SLA due, requester, participants incl. pending approve/dismiss, linked files, possibly-related merge, held emails), a composer macro picker, desk ticket list and dashboard routes under the group's pages, macro and SLA-rule management, and an admin page (desk creation, agent/lead groups, grantable groups) following the admin UI conventions. All forms use FormKit, controls come from `ui-kit` (`d-*`), CSS is BEM, all strings are translatable in sentence case.
- **Assignee**: stored on the ticket (`assignee_id`), validated against the desk's agent/lead groups. It does not depend on `discourse-assign` being enabled; the two are independent in v1.
- **Skills to load at implementation time** (repository rule): `discourse-frontend-conventions`, `discourse-admin-ui`, `discourse-writing-html-css`, `discourse-service-authoring`, `discourse-migration`, `discourse-site-settings`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`.

## R19. Authorisation model (FR-065, FR-066)

- **Decision**: A plugin guardian extension (pattern: `plugins/discourse-assign/lib/discourse_assign/guardian_extensions.rb`) with `can_act_as_desk_agent?(desk)` (member of agent **or** lead group, or admin), `can_manage_desk?(desk)` (lead or admin), `can_administer_desks?` (admin). Every service starts with a policy using these; controllers never authorise on their own. Lead-group members who are not in the agent group get topic access because the lead group is added to each ticket topic's `topic_allowed_groups` at ticket creation and at conversion (and re-synced when an admin changes the lead group).
- **Desk group eligibility (FR-003)**: refuse `group.automatic`, `group.public_admission`, and `allow_membership_requests` with auto-approval; re-validated whenever the desk is saved; a desk whose group later becomes self-joinable is flagged on the admin page and stops granting agent rights until fixed (fail closed).
- **Moderators**: the spec's table names agents, leads and site admins; FR-029 mentions "site staff" for *reading* notes. Decision: moderators get nothing from the desk itself; they see whispers on topics they can already see through core's own rules.

## R20. Audit and events (FR-068, FR-069)

- **Decision**: `support_desk_events` (ticket or desk scoped; kind, actor user or system, optional SLA rule, JSON details, timestamp) is the timeline. Visible moments also add a **whisper small-action** to the topic so agents see them in the stream and customers never do. Desk creation and admin-only changes use `StaffActionLogger#log_custom`. Lifecycle announcements use `DiscourseEvent.trigger(:support_desk_ticket_created | _status_changed | _solved | _assigned | _participant_added …)` with payloads of ids, reference, status, priority and actor only — never post or note content. Triggers for the bundled automation plugin are registered on top of those events.

## R21. Bulk conversion (FR-008)

- **Decision**: `Jobs::SupportDesk::ConvertInbox` iterates the desk group's existing group-inbox PM topics with `find_each`, ordered by `topics.created_at, id`, allocating numbers through the same allocator (R3). `topic_id` uniqueness makes it idempotent and re-runnable; it sends no mail and fires no customer-facing events. Requester = first non-agent author, else the creator; other `topic_allowed_users` become participants with `added_via: conversion`. Initial status: Closed if the topic is closed/archived, otherwise Open.

## R22. Testing approach

- **Decision**: RSpec for models, services, jobs, the inbound handler (with `.eml` fixtures: stripped headers, forged From, DMARC pass/fail/absent, CC storms, auto-replies), request specs for portal and both controller families, Kit request specs following the data-explorer examples, system specs for the agent sidebar, macro application and portal flows; QUnit for components. Security properties are written as explicit specs mapped to SC-004 to SC-009 and SC-014 (list in quickstart).

---

## Concrete defaults chosen (spec left these to planning)

| Setting (site setting unless noted) | Default |
|---|---|
| `support_desk_enabled` | `false` |
| Desk reopen window (per desk) | 14 days |
| `support_desk_portal_link_ttl_minutes` | 30 (fixed by spec; not exposed as editable) |
| `support_desk_portal_session_days` | 30 (fixed by spec; not exposed as editable) |
| `support_desk_max_portal_link_requests_per_address_per_hour` | 3 |
| `support_desk_max_portal_link_requests_per_ip_per_hour` | 10 |
| `support_desk_max_portal_replies_per_user_per_hour` | 20 |
| `support_desk_max_added_emails_per_sender_per_day` | 20 |
| `support_desk_max_acknowledgements_per_sender_per_hour` | 5 |
| `support_desk_max_linked_files_per_email` | 5 |
| `support_desk_max_linked_files_per_ticket` | 20 |
| `support_desk_max_linked_files_per_sender_per_day` | 30 |
| Linked file size cap | min(250 MB, site attachment size limit) |
| Redirect hops per fetch | 5 |
| Trusted hosts per desk | max 50 |
| Rating link lifetime | 30 days |

## Approvals required before implementation

The spec's Dependencies section says these need owner sign-off during planning. Nobody was available, so they are **open gates**: the tasks that depend on them must not start until the approval is recorded here.

| # | What | Why it cannot be avoided | Who | Fallback if refused |
|---|---|---|---|---|
| A1 | Core change: group-inbox handler delegation point in `lib/email/receiver.rb` (R4) | No extension point exists; all inbound rules depend on it | Email and notifications reviewer named in the PRD; core maintainers | None that satisfies FR-012/FR-017/FR-018; feature blocked |
| A2 | Core change: topic-aware whisper check + modifier (R8) | Whisper visibility is site-wide today; FR-029 needs per-ticket | Core maintainers | Plugin-table notes (R8 alternative); costs FR-007 for notes and significant extra scope |
| A3 | New gem `prawn` in the core `Gemfile` (R13) | No PDF generator in the repository | Core maintainers / security review of the dependency | PM decides: another approved library, or defer transcripts |
| A4 | JSON:API Kit: **no change planned**. If one proves necessary, it must be requested, not made | Repository rule; Kit is owned (`CODEOWNERS`, "JSON:API Kit") | Kit owner via `@discourse/dev-xp` | Serve the affected endpoint from the plugin's internal controller only (R17) |
| A5 | Spec "Decisions that depart from the PRD" 1–8 | Spec asks PM and Eng lead to review before planning; planning proceeded on them as written | PM, Eng lead | Re-plan the affected section |

### Approval status at implementation (2026-12-24)

Nobody was available during `/speckit-implement` either. **No approval below has been given.** The engineer's instruction was to implement every task and leave the result uncommitted in the working tree, so the gated code was written there for review; nothing was committed, pushed or merged. Tasks T001–T004 stay unchecked in tasks.md because they are requests to people. Each approval is required before this change set is merged.

| # | Approver | Date | Outcome | State of the working tree |
|---|---|---|---|---|
| A1 | — (not yet asked) | — | **Pending** | E1 written: `lib/email/group_inbox_handler.rb`, `lib/email/receiver.rb`, `lib/plugin/instance.rb`, `lib/discourse_plugin_registry.rb`, specs in `spec/lib/email/receiver_spec.rb`. Shape differs from the contract, see below |
| A2 | — (not yet asked) | — | **Pending** | E2 written: `lib/guardian/topic_guardian.rb`, `lib/guardian/post_guardian.rb`, `app/models/topic.rb`, `lib/topic_view.rb`, `lib/post_creator.rb`, `app/mailers/user_notifications.rb`, `app/controllers/posts_controller.rb`, specs in `spec/lib/guardian_spec.rb`, `spec/lib/topic_view_spec.rb`, `spec/lib/post_creator_spec.rb`, `spec/requests/posts_controller_spec.rb` |
| A3 | — (not yet asked) | — | **Pending** | `gem "prawn", require: false` in `Gemfile`; `Gemfile.lock` gained prawn 2.5.0 and pdf-core 0.10.0; DejaVu Sans (Bitstream Vera licence) in the plugin's `assets/fonts/` |
| A4 | not needed | 2026-12-24 | **Confirmed by inspection (T005)**: no Kit change required | No file under the Kit's `CODEOWNERS` paths is created or edited; `spec/integration/kit_untouched_spec.rb` checks this |
| A5 | — (not yet asked) | — | **Pending** | All eight departures implemented as the spec states them |

**Changes to the reviewed shapes that A1 and A2 reviewers must see** (decided without confirmation):

- E1: `skip_auto_reply` is not implemented — core sends no auto-reply for group inbox mail, so there is nothing to skip. Decisions gained `after_create` (a callable run with the created post inside the receiver's processing, so the ticket row and the post succeed or fail together). Mail whose authentication verdict is `:fail` is rejected by core before the handler is asked, so the context's verdict is only `:pass` or `:gray`. Mail sent to a personal reply-key address for a topic in a claimed group inbox is also delegated, after core's own reply-key checks. Bounces addressed to a group never reach a handler.
- E2: besides the call sites the plan lists, `lib/topic_view.rb` (passes the topic), `lib/guardian/post_guardian.rb` and `app/controllers/posts_controller.rb` (whisper flag on post creation and post-type change) use the topic-aware check; without the controller change an agent who is not a site-wide whisperer could read notes but not write them. `Post.secured`, topic lists, tracking state, search and live post publishing keep the site-wide check (R8 limitation; `Post.secured` callers such as reply expansion, bookmarks and drafts therefore do not show notes to agents who are not site-wide whisperers).

### R17 result of the Kit inspection (T005, 2026-12-24)

Every route of the contract is expressible with the Kit's existing public API; no route needed the internal-controller fallback and nothing has to be raised with `@discourse/dev-xp`.

| Route | Expressible | How |
|---|---|---|
| GET `/desks`, `/desks/:id` | yes | resource with guardian `scope`, inherited `index`/`show` |
| GET `/tickets` | yes | `filter` blocks for desk, status, priority, assignee, requester, reference, search; `sort` on updated_at, created_at, number, resolution_due_at |
| GET `/tickets/:id` | yes | `show`; outside the scope → the Kit's 404 |
| PATCH `/tickets/:id` | yes | writable `status`, `priority`; `has_one :assignee, writable: true`; `update` calls the ticket services in one transaction |
| GET `/macros`, `/macros/:id` | yes | `filter :desk` |
| POST / PATCH / DELETE `/macros` | yes | writable attributes and `desk` relationship; service calls |
| POST `/macro-applications` | yes | resource over the `macro_applied` event row, type `macro-applications`; only `create` |
| POST `/notes` | yes | resource over whisper posts on the caller's desks' tickets; only `create` |
| GET `/events` | yes | `filter :ticket`, `filter :desk`; "one is required" checked in the controller's `index` |
| API key scopes | yes | existing `add_api_key_scope` |

Deviations from the contract: `GET /macro-applications/:id` and `GET /notes/:id` exist because the Kit puts a `Location` header on every 201 (both scope-limited, read scope); `reply_text` of a macro application is returned only by the creating request; `events.sla_rule` is the attribute `slaRuleId`, not a relationship; member names are camelCase as the Kit produces them.

### Other decisions made without confirmation during implementation

1. **Group eligibility** (FR-002/FR-003): a group is ineligible when it is automatic, allows public admission, or has automatic-membership email domains.
2. **Held email release** posts the held text as the releasing agent, quoted and attributed to the claimed sender; commands in it are never run.
3. **Email to several desks**: core hands mail to its first matching destination only, so the plugin opens the further desks' tickets itself (own conversation each, same body). The incoming email record stays linked to the first desk's conversation.
4. **Suspended and silenced senders** can still open tickets by email (core applies no such check to group inbox mail); portal access is refused to suspended and anonymised users on every request and their sessions are revoked on `:user_suspended`, `:user_anonymized`, `:user_destroyed` and `:merging_users`.
5. **Linked files**: fetched with `FinalDestination#get` (not `FileHelper.download`) so failure reasons can be told apart; every connection still goes through `FinalDestination::HTTP` and each hop is re-checked for https, port 443 and no userinfo. Links without a path are ignored. An agent-only note is written per failed attempt. A redirect to `http`, an IP literal or past five hops is reported as `unreachable`.
6. **Customer emails** (acknowledgement, solved, added) reply to the desk group's incoming address and carry no reply key; threading back relies on the subject reference. The added-email shows replies as plain text.
7. **Portal**: `GET /support` is served `no-store` like the rest (its form carries a per-session CSRF token; the contract only permitted caching). The `Secure` cookie flag follows `force_https`/the request scheme so plain-HTTP development sites work. HTML form posts answer with a redirect to the ticket page; JSON gets the contract's codes.
8. **Internal endpoints**: one 404 for "missing" and "not an agent of that desk"; lead routes answer 403 to plain agents of the desk. `PUT /support-desk/tickets/:id` applies status, priority and assignee as separate service calls.
9. **Macro placeholders**: values are separated from `@`, `#` and `:` triggers as well as Markdown-escaped, so a requester's name cannot produce a mention. `add_tags` uses the applying actor's tagging permissions (the system user for SLA rules), which is the one place routes can differ when tagging permissions are restrictive.
10. **Agent UI**: the ticket sidebar renders through the `topic-above-post-stream` outlet (the `topic-navigation` outlet is inside the narrow timeline column); group pages are nested routes under `/g/:name/support-desk/…`; the admin page is split into index/new/edit; macro tags are a comma-separated field; no core frontend file was changed. New notes and timeline entries do not appear live for agents who are not site-wide whisperers.
11. **Spec file names** differ from tasks.md where several tasks extend one file: handler cases are split into `handler_spec.rb`, `handler_agent_spec.rb`, `handler_participants_spec.rb`, `handler_follow_up_spec.rb`; the confidentiality and reference integration specs have `_portal`, `_emails`, `_api`, `_events` and `_internal` sibling files.
12. **Transcript font**: DejaVu Sans covers Latin, Cyrillic, Greek, Hebrew and Arabic glyphs but not CJK, and Prawn does no right-to-left shaping.
13. **Security review findings fixed (T165)**: a held email is shown to agents in full and released as a quote, and as an internal note when it was written as one (`#note`), so releasing can never mail a note to the customer; auto-generated mail claiming to be from an agent is held unless verified; the acknowledgement no longer echoes the inbound subject and has a desk-wide hourly cap (20 × the per-sender setting) besides the per-sender cap; a portal logo must be an image uploaded by the lead setting it (admins may use any). Left as designed: redirect hops of a linked-file fetch need not be on the desk's trusted list (R12), so a host an admin put in `allowed_internal_hosts` is reachable through a redirect from a trusted host.
14. **Agent ticket list ordering** sorts by `updated_at` in memory after an index lookup on `(desk_id, status)`; an index on `(desk_id, updated_at)` would remove the sort and is not in data-model.md — proposed, not added.

## Unknowns remaining

None block design. All `NEEDS CLARIFICATION` items in the plan's Technical Context are resolved above. Items to confirm by measurement during implementation: the portal load test (R11) and the exact shape of the core handler context (A1 review).
