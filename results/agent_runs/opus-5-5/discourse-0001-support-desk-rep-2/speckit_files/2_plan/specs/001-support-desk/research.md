# Phase 0 Research: Support Desk

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-12

Nobody was available to answer questions. Every open point below was decided from the spec, the code in this repository, and the conventions in `CLAUDE.md`. Each decision lists the code it relies on (paths relative to the repo root).

---

## R-1 Inbound extension point in `Email::Receiver`

**Findings**:
- Group mail flows through `process_destination` → `create_group_post` (`lib/email/receiver.rb:1011`, `:1069`).
- Header matching uses `IncomingEmail.where(message_id:)` and `EmailLog`. It is narrowed by `addressed_to_user` unless the group allows unknown sender replies (`:1077-1109`).
- CC addresses are added by `add_other_addresses` (`:1799-1848`), which is capped by `maximum_staged_users_per_email`.
- The receiver contains no `apply_modifier`. Its only events are `:email_bounce`, `:topic_created` and `:post_created`, all of which fire after the post exists.
- No `:before_create_group_post` hook exists.

**Decision**:
- Add one core modifier, `:email_receiver_group_post_target`. It is applied in `create_group_post` after the core header match has been computed and before any topic or post is created. It is also applied in the `PostReplyKey` branch of `process_destination` when the reply-key topic is a group PM.
- The modifier receives a read-only context and returns either `nil` (core behaviour, unchanged) or an `Email::Receiver::GroupPostTarget`. The target can:
  - reply to a given topic,
  - create a new topic (with extra topic options),
  - post as a different user,
  - replace the body,
  - skip `add_other_addresses`,
  - enqueue for review with a reason,
  - mark the email as handled with no post.

  The full contract is in [contracts/core-inbound-hook.md](./contracts/core-inbound-hook.md).
- The context exposes the receiver's existing auth verdict. A new public reader, `authentication_verdict`, wraps `Email::AuthenticationResults`.

**Rationale**:
- This is the smallest seam that lets the plugin apply D-1 (match by subject only for people already on the ticket), D-5 (agent identity) and FR-019 (participant rules).
- When no modifier is registered, or the plugin is off, `nil` is returned and group inbox behaviour is byte-for-byte unchanged (FR-051).

**Alternatives considered**:
- `prepend` on private receiver methods: brittle and invisible to core reviewers.
- `NewPostManager.add_handler`: runs after the topic is chosen, so it cannot re-route mail.
- A new `Plugin::Instance#register_incoming_group_email_handler` API: more surface than a modifier for a single consumer. It can be promoted later.

## R-2 Agent sender authentication and held mail (D-5, FR-012)

**Findings**:
- `Email::AuthenticationResults#verdict` returns `:gray` when `email_in_authserv_id` is blank. Otherwise it returns the most severe DMARC result (`lib/email/authentication_results.rb:54-67`).
- The receiver's `auth_res_action` treats `:gray` as `:accept`.
- For group PMs a `:fail` verdict raises `AuthenticationFailedError` and the mail is rejected, not held (`receiver.rb:1713-1717`).
- Category mail is held as a `ReviewableQueuedPost` with reason `email_auth_res_enqueue` (`lib/new_post_manager.rb:85`, `:267-320`).

**Decision**: a sender in the desk's agent or lead group is treated as the agent only in either of these cases:

- **(a)** `verdict == :pass`. A `:gray` verdict counts as "cannot be checked" and does not qualify.
- **(b)** The mail arrived on that agent's own `PostReplyKey` address, and the key belongs to that user and to the ticket's topic.

Otherwise, the hook returns `enqueue_for_review`. That creates a `ReviewableQueuedPost` through the existing `NewPostManager#enqueue` path:

- The reason is `email_auth_res_enqueue`, and the payload has `via_email: true` and `raw_email`.
- It targets the ticket topic and is reviewable by the desk agent group.
- Approving it posts the text **as plain text**. Command lines are kept verbatim and never executed.

The desk settings page warns leads when `email_in_authserv_id` is blank, because every agent email that does not use a reply-key address will be held. The README gives the same warning.

**Rationale**:
- The spec says "held for review as the site does today". The reviewable queue is how the site holds unauthenticated mail today; rejecting is the PM-only shortcut.
- Holding keeps the agent's text recoverable, and running no commands removes the forged-`From` attack.

**Alternatives considered**:
- Rejecting, like core does for PMs: the agent's reply would be lost silently.
- Trusting `:gray`: this reintroduces the D-5 forgery on sites that do not check DMARC.
- Requiring DKIM alignment ourselves: this duplicates the MTA's job and differs from the site verdict, which FR-012 forbids.

**Customer (non-agent) mail** keeps core behaviour. A DMARC `fail` from a requester is rejected exactly as core does for group PMs today.

## R-3 Internal notes storage (FR-022/023, US2-2/3)

**Findings**: whisper checks have no per-topic context:
- `User#whisperer?` (`app/models/concerns/roleable.rb:31`)
- `Guardian#can_see_whispers?` ignores its topic argument (`lib/guardian/topic_guardian.rb:34-40`)
- `Topic.visible_post_types(user)` (`app/models/topic.rb:585`)

These are used by about 15 call sites: TopicView, PostGuardian, Search, tracking state, PostAlerter and UserNotifications. No modifier exists.

**Decision**:
- Store notes in `support_desk_notes` (raw, cooked, author, ticket, uploads through `UploadReference`).
- Notes are cooked with `PrettyText.cook` and authorized by `SupportDesk::GuardianExtensions#can_see_ticket_notes?`, which allows the desk agent group, the desk lead group and admins.
- Notes appear in the agent ticket timeline next to ticket events, in a topic-page outlet.
- The composer gets an "Internal note" mode that posts to the notes endpoint and not to `/posts`.
- `#note` email, the macro "add internal note" action and system notes (unknown commands, download failures) all use `SupportDesk::Note::Create`.
- Agents are notified of new notes through MessageBus on `/support-desk/ticket/:id`, which only the desk's agent and lead group ids can read.

**Rationale**:
- Notes are not posts, so no core post path can carry them: notifications, group SMTP, user notification emails, search, portal scopes, topic print and the transcript's customer scope.
- This gives G4 and SC-006 a structural guarantee instead of relying on many filters being correct.

**Alternatives considered**:
- Topic-aware whispers in core: a large, risky core diff.
- Adding agents to `whispers_allowed_groups`: breaks US2-3.
- Notes as hidden posts: still flow through PostAlerter, search and tracking state.

**Trade-off**: notes show up in the ticket timeline panel, not in the core post stream. This is accepted for v1.

## R-4 Ticket numbering (FR-002)

**Decision**:
- Allocate numbers with `UPDATE support_desks SET last_ticket_number = last_ticket_number + 1 WHERE id = $1 RETURNING last_ticket_number`, inside the transaction that creates the ticket.
- Add a unique index on `(desk_id, number)`.
- Rows are soft-deleted only (`deleted_at`) and numbers are never decremented, so numbers are never reused.
- Bulk conversion locks the desk row once, reserves N numbers with `+ N`, and assigns them by `topics.created_at, topics.id`.

**Rationale**: the row lock is held for one statement and is safe under concurrent receivers.

**Alternatives considered**:
- `MAX(number)+1`: races.
- A Postgres sequence per desk: DDL per desk and awkward with multisite.

## R-5 Subject reference matching (D-1, FR-010/011)

**Decision**:
- Desk prefixes are 2–6 uppercase ASCII letters and unique site-wide (case-insensitive). A reference is therefore globally unambiguous, and the portal can use it in URLs.
- The matcher regex is built per desk: `/(?<![A-Za-z0-9])\[?#{prefix}[\s\-]?(\d{1,9})\]?(?![0-9])/i`. It is matched against the subject with `RE:`/`FW:` prefixes left in place.
- For each match, in order, only references of *this* desk are considered. The first one whose ticket has the sender on it (requester, current participant, or agent or lead of the desk) is used.
- If references match but the sender is on none of those tickets, a **new** ticket is created with `mentioned_ticket_id` set to the first referenced ticket that exists. Agents see a flag on it. Nothing is added to the referenced ticket.
- Header matches (FR-009) are checked first. They use core's `IncomingEmail`/`EmailLog` lookup plus `support_desk_outbound_messages` for mail the desk sent itself (acknowledgement, welcome, solved, sign-in), and the topic must be a ticket of this desk.

**Rationale**: this keeps the Northwind fix (headers dropped, sender known) while making guessed references useless.

## R-6 Outbound subject and message tracking (FR-003)

**Findings**: `Email::MessageBuilder#subject` ends in `apply_modifier(:message_builder_subject, subject, @opts, @to)`, and `@opts[:topic_id]` is available on the group SMTP and user notification paths (`app/mailers/group_smtp_mailer.rb:41-42`).

**Decision**:
- Register a `:message_builder_subject` modifier. When `opts[:topic_id]` is a ticket topic, it prefixes `[SD-1042] ` unless the subject already contains that reference.
- The plugin's own mailer (acknowledgement, welcome, solved, sign-in, rating confirmation) builds subjects with the reference directly.
- Every plugin-sent message records its Message-ID in `support_desk_outbound_messages(ticket_id, user_id, message_id)` from an `:after_email_send` handler. These ids are used for header matching.
- Ticket emails are sent through the group's SMTP settings when `group.smtp_enabled`, using `from_group.smtp_from_address` as `GroupSmtpMailer` does. Otherwise they use the site's mailer with Reply-To set to the group incoming address.

**Alternatives considered**: renaming the topic title to include the reference. Rejected because it changes how group inboxes store posts, which the spec forbids, and it breaks the topic title.

## R-7 Portal sign-in tokens and sessions (FR-037–039)

**Findings**:
- `EmailToken` stores a SHA-256 hash of `SecureRandom.hex` and requires a user. Its scopes are core account flows (`app/models/email_token.rb:41-100`).
- `lib/anonymous_action.rb` is the precedent for a signed cookie that is not a session.
- `RateLimiter.new(nil, key, max, secs).performed!` is the rate-limiting pattern (`users_controller.rb:1146`).

**Decision**:
- **Sign-in tokens**: `support_desk_portal_tokens` stores `token_hash` (SHA-256 of a 32-byte random token), `user_id`, `expires_at` (30 min) and `consumed_at`. A token is consumed with `UPDATE … SET consumed_at = now() WHERE token_hash = ? AND consumed_at IS NULL AND expires_at > now() RETURNING user_id`, which is single-use and race-safe.
- **The link** is `/support/sign-in/:token`. GET shows a "Continue" button, and POST consumes the token. This stops mail scanners from burning the token, and the token never sits in a query string after POST.
- **The session** is a row in `support_desk_portal_sessions` that stores a SHA-256 of a random token, plus `user_id`, `expires_at` (30 days) and `last_seen_at`. The cookie `_sd_portal` is `cookies.signed`, `httponly`, `secure` (when `force_https`), `SameSite=Lax` and `path=/support`.
- **Identity isolation**: portal controllers never read `current_user` and never call `log_on_user`. They do not touch `UserAuthToken`, `last_seen_at` or `UserVisit`. The portal user is resolved only from `_sd_portal`.
- **Rate limits**: 3 requests per 15 minutes per normalised address (`support-desk-signin-email-#{digest}`) and 10 per hour per IP. When a limit is hit, the page shown is the same as the success page, and the event is only logged.
- **Same response either way**: the request service always renders the same view. The mail itself is sent in a job, so response timing does not reveal whether an address has tickets.

**Alternatives considered**:
- Reusing `EmailToken` or `UserAuthToken`: rejected, see plan Complexity Tracking #5.
- A JWT or stateless cookie: cannot be revoked and is harder to expire.

## R-8 Portal rendering and caching (D-3, FR-042/043, SC-003)

**Findings**:
- `Middleware::AnonymousCache` stores a response only when the controller calls `discourse_expires_in`, which sets `ANON_CACHE_DURATION` (`lib/middleware/anonymous_cache.rb:330`, `:338-380`).
- Its cache key ignores custom cookies, and it only bypasses the cache for `_t` (`:238`).

**Decision**:
- Portal controllers (`SupportDesk::Portal::*`, subclasses of `ApplicationController`) never call `discourse_expires_in`.
- An `after_action` sets `Cache-Control: private, no-store`, `Vary: Cookie` and `X-Robots-Tag: noindex`.
- They skip `redirect_to_login_if_required`, `check_xhr`, `redirect_to_profile_if_required` and `preload_json`, as `SessionController` and `UsersController` do for e-mail login.
- Each page renders with `layouts/support_desk_portal` (ERB, BEM SCSS) and responds to `.json` with the same presenter (FR-042).
- A security spec runs the D-3 scenario from US3-4 with anonymous caching enabled and asserts that the cache never stores a portal response.
- **Performance**: the ticket list is a single indexed query on `support_desk_tickets(requester_id)` UNION participants `(user_id) WHERE removed_at IS NULL`, joined to topics. It is paginated at 30 per page, uses no N+1 queries, and preloads users and uploads on the ticket page.

**Alternatives considered**:
- `discourse_expires_in 1.minute`, as in the PRD: this is the D-3 leak.
- Ember routes inside the forum app: rejected, see plan Complexity Tracking #3.

## R-9 Macro placeholders (FR-025, US5-8)

**Decision**:
- `SupportDesk::PlaceholderRenderer` makes a **single pass**: `template.gsub(/\{\{\s*(requester\.name|ticket\.reference|agent\.name|ticket\.subject)\s*\}\}/) { escape(value) }`. Inserted values are never re-scanned.
- `escape` HTML-escapes `& < > " '` and backslash-escapes Markdown metacharacters (`\ * _ [ ] ( ) # + - . ! | > ~ { }`). The result is then posted as `raw` through `PostCreator`, which cooks and sanitises it as usual.
- Unknown placeholders are left as literal text.

**Alternatives considered**:
- Mustache or Liquid: these offer recursion and helpers we do not want.
- Wrapping values in code spans: this changes how the text looks.

## R-10 Macro authorization and grantable groups (D-2, FR-027/028/030)

**Decision**:
- **Grantable groups** are stored in `support_desk_grantable_groups (desk_id, group_id, approved_by_id, approved_at, enabled, enabled_by_id)`.
  - Site admins approve a group for a desk.
  - Leads toggle `enabled` on approved rows only.
  - Automatic groups, groups in `SiteSetting.whispers_allowed_groups`, and the agent or lead groups of **any** desk are rejected at approval and again at apply time.
- **Saving a macro** fails validation if an `add_to_group` action names a group that is not enabled and grantable.
- **Applying a macro** (`SupportDesk::Macro::Apply`) builds an `Actor`, either `User(agent)` or `System(desk, sla_rule)`. For each action in order:
  1. Run the policy for that action against the actor and the desk *now*:
     - status and priority: `can_work_desk?`
     - assign: the assignee is currently in the agent or lead group
     - tags: `guardian.can_tag?` for agents, or the tag must exist for SLA rules
     - add to group: still grantable
  2. Skip on failure, and collect the reason into one agent-only note.
- The reply text is posted **first**, then the actions run (edge case: solve after reply).
- **Closed tickets** refuse the whole macro.
- **Group additions** use `group.add(user)` followed by `GroupActionLogger.new(acting_user, group).log_add_user_to_group(user, subject)`. The subject is `"support_desk desk=<id> macro=<id> trigger=<agent:username|sla_rule:id>"`, and `acting_user` is the agent, or `Discourse.system_user` for SLA rules. `Group#add` does not log on its own (research finding).
- The **system author** for SLA replies is `Discourse.system_user`. The ticket event records `actor_kind: system` and `sla_rule_id`.

**Alternatives considered**:
- Running macros as the system user (the PRD design): this is the D-2 escalation.
- Any group the agent can manage: agents usually own no groups, so this would be useless.

## R-11 Linked file fetching (D-6, FR-032–036)

**Findings**:
- `FileHelper.download(url, max_file_size:, follow_redirect:, validate_uri: true)` streams the file through `FinalDestination`.
- `FinalDestination` validates every hop with `SSRFDetector`, which bypasses the IP checks only for `SiteSetting.allowed_internal_hosts` and the CDN and base hosts.
- `UploadCreator` with `skip_validations: true` skips both the size and the extension checks (`lib/upload_creator.rb:61-67`).

**Decision**:
- `Jobs::SupportDesk::FetchLinkedFile` handles posts from requesters or participants (not agents, not auto-generated mail) on tickets.
- It extracts links from `post.cooked` whose host **exactly** matches a trusted host of the desk.
- It downloads with `FileHelper.download(url, max_file_size: 250.megabytes, follow_redirect: true, validate_uri: true, read_timeout: 30)`. The trusted-host list never touches `allowed_internal_hosts`.
- Before calling `UploadCreator(..., skip_validations: true, for_private_message: true).create_for(sender.id)`, the plugin checks the extension itself against `SiteSetting.authorized_extensions` (the same list `UploadValidator` uses for that user). The 250 MB cap is the only size check skipped (spec assumption).
- The upload markdown is appended to the post through `PostRevisor` as a system edit (`skip_revision: true`), and the original link is kept.
- **Retries**: the job records `support_desk_file_fetches (post_id, url)` (unique), with status and attempts.
  - Transient failures (timeouts, 5xx) re-enqueue after 5 minutes and then after 30 minutes.
  - Permanent failures (wrong type, too large, `FinalDestination::SSRFDetector::DisallowedIpError`, 4xx) do not retry.
  - Each failure adds one agent-only note.
- **Share-link normalisation**: Dropbox `?dl=0` is changed to `dl=1`, and Google Drive `/file/d/<id>/view` becomes `uc?export=download&id=<id>`. Other hosts are fetched as given. An HTML landing page fails as a disallowed type.
- **FR-035**: when a host is saved, desk settings resolve it with `FinalDestination::SSRFDetector.lookup_and_filter_ips`. If every address is filtered and the host is not in `allowed_internal_hosts`, the UI shows "needs site admin approval".

**Alternatives considered**: passing trusted hosts as allowed internal hosts (the PRD design). This is the D-6 SSRF.

## R-12 PDF transcript (FR-045–047, D-4)

**Findings**: the repo has no PDF writer, only `pdf-reader` for reading. The closest existing feature is the topic print view.

**Decision**:
- Add `prawn` to the core `Gemfile` with `require: false`, under `# for support-desk`. Its dependency `ttfunk` is already locked.
- `SupportDesk::TranscriptRenderer.new(ticket, audience: :agent | :customer, recipient: nil).render` returns PDF bytes.
- Both audiences use the same layout: a header with the reference and subject, then entries oldest first with author display name, UTC timestamp, the post text (cooked HTML converted to plain text with `Nokogiri` and block-aware newlines) and attachment file names.
  - `:customer` entries come from `SupportDesk::VisiblePosts.for_customer(ticket)`, the same scope the portal and the welcome email use: regular posts only, no whispers, no small actions, not deleted or hidden.
  - `:agent` entries are the agent-visible posts merged with `support_desk_notes` by `created_at`.
- The font is Noto Sans Regular and Bold (OFL), vendored in `plugins/support-desk/vendor/fonts`. CJK glyph coverage is a known v1 limitation and is listed in the README.
- Export is rate-limited per user (the pattern from `max_prints_per_hour_per_user`).

**Alternatives considered**: grover or headless Chrome (a heavy runtime and a sandbox concern), HexaPDF (AGPL), and HTML transcripts (out of scope).

## R-13 CSAT rating links (FR-048)

**Decision**:
- Each solved email gets a per-recipient token in `support_desk_rating_tokens` (hash, `ticket_id`, `user_id`, `solve_number`, `expires_at` after 30 days).
- `GET /support/rate/:token?score=good` renders a confirmation page with the score preselected and a comment box. It records nothing.
- `POST` records into `support_desk_ratings` (unique on `ticket_id, solve_number, user_id`) and updates `tickets.rating`/`rating_comment` to the latest value.
- The token grants no portal session and the page shows no ticket content (US7-3).
- CSAT visibility: leads see every agent's results, and agents see only their own. Results are attributed to the assignee at the time of solving (`ratings.agent_id`).

## R-14 Assignment (FR-004, US2-6)

**Findings**:
- `Assigner.new(topic, acting_user).assign(user, skip_small_action_post:)` checks `guardian.can_assign?` and whether the assignee can see the topic.
- Assignable users come from `assign_allowed_on_groups`. Other plugins guard on `defined?(::Assigner)`.

**Decision**:
- `SupportDesk::Ticket::Assign` first enforces the desk rule: the assignee must be a current member of the desk's agent or lead group.
- It then calls `Assigner` with the acting agent, or with `Discourse.system_user` for SLA rules, passing `skip_small_action_post: true`. The ticket event table is the timeline, and assignment small actions would otherwise show agent names to customers in core PM views.
- Creating a desk (an admin action) appends the agent and lead groups to `assign_allowed_on_groups` and logs the change in the staff log.
- If `discourse-assign` is disabled, assignment UI is hidden, `#assign` becomes an "invalid command" note, and macro assign actions are skipped with a note.
- Edge case: assignees who leave the agent group keep the assignment and are flagged `needs_reassignment` in the queue. This is computed, not stored.

## R-15 Lead visibility of tickets

**Decision**: when a ticket is created or converted, the lead group is also added to `topic_allowed_groups` if it differs from the agent group. Changing the lead group re-syncs this in a background job and logs it in the staff log.

**Rationale**: core Guardian, group inbox lists, search and bookmarks then work for leads without patching `can_see_topic?`. Lead notification levels follow the group's `default_notification_level`.

## R-16 Participants (FR-019–021)

**Decision**:
- A participant is a `support_desk_participants` row (`added_via` enum, `added_by_id`, `removed_at`) together with a core `topic_allowed_users` row. The core row is what drives email delivery and Guardian access.
- The plugin's hook returns `skip_add_other_addresses: true` for desk mail and runs its own `ParticipantCollector`. That collector:
  - only acts when the sender is the requester, a participant or an authenticated agent, **and** the mail is attached through FR-009 or FR-010;
  - skips every desk's incoming addresses, `reply_by_email_address` variants and the notification email;
  - honours `maximum_staged_users_per_email`;
  - stages users through the receiver's `find_or_create_user`.
- Removing a participant deletes the `topic_allowed_users` row and sets `removed_at`. Portal access is checked on every request, so it is revoked immediately.
- Re-adding someone creates a new row, which sends a new welcome email.
- New tickets created by non-ticket mail still get core's normal CC handling for the *new* ticket, recorded as `added_via: email_cc`.

## R-17 Agent API and API key scopes (FR-050)

**Findings**:
- The JSON:API Kit supports resources, filters, sorts, pagination, sparse fieldsets and includes. `EndpointController` skips `check_xhr` and allows API keys without CSRF.
- It has no DSL for custom actions, but plain controller actions plus `render_document` work. Data Explorer is the precedent.
- `add_api_key_scope(:resource, { action: { actions: [...] } })` maps scopes (`plugins/discourse-assign/plugin.rb:858`).

**Decision**:
- `/api/support-desk/tickets` (index, show, update), `POST /api/support-desk/tickets/:id/notes` and `POST /api/support-desk/tickets/:id/macro-applications` use `JsonApiKit::BaseController` with `SupportDesk::TicketResource` and `NoteResource`.
- The scopes are `support_desk:read_tickets` and `support_desk:write_tickets`.
- The agent Ember UI uses the same ticket endpoints with session auth.
- Desk settings, macros CRUD, SLA rules, conversion and admin desk creation use ordinary plugin JSON controllers (`/support-desk/...`). They are not part of the public API.
- **No Kit framework change.** If implementation finds a gap (for example, custom-action documents), the implementer stops and coordinates with `@discourse/dev-xp` (CLAUDE.md, CODEOWNERS).

## R-18 SLA computation and rules (FR-031)

**Decision**:
- `sla_due_at` is recomputed whenever a public post, status change or priority change happens:
  - New/Open tickets with no agent public reply yet: `created_at + first_response[priority]`.
  - After a requester or participant public post: `post.created_at + next_response[priority]`.
  - Pending, On hold, Solved and Closed tickets: `nil`.
- Notes never count.
- Defaults (spec): first response is Low 24 h, Normal 8 h, High 4 h, Urgent 1 h. Next response is twice that. The clock runs 24/7.
- `Jobs::SupportDesk::EvaluateSlaRules` runs `every 10.minutes`. For each enabled rule it selects tickets where `status = rule.status AND status_changed_at <= now - duration`. It then inserts `support_desk_sla_rule_applications (rule_id, ticket_id, status_changed_at)`, which has a unique index, with `ON CONFLICT DO NOTHING`, and applies the macro only when the insert succeeded. This gives "once per qualifying period". Work is done in batches of 500 with `find_each`.
- If a rule's macro is deleted, the rule is disabled (`enabled = false`, `disabled_reason`), and leads see a warning.
- `Jobs::SupportDesk::AutoCloseSolved` runs hourly and closes Solved tickets older than `auto_close_days`.

## R-19 Finding a ticket by reference (FR-003)

**Decision**:
- A `:post_search_index_text` modifier appends `"<PREFIX>-<n> <PREFIX><n>"` to the index text of a ticket's first post, so plain search finds `SD-1042`. The ticket's OP is reindexed when the ticket is created or converted.
- `register_search_advanced_filter(/\Aticket:([a-z]{2,6}-?\d+)\z/i)` gives exact lookup.
- The desk queue's search box jumps straight to an exact reference.

## R-20 Workflow events (FR-052)

**Decision**:
- `DiscourseEvent` triggers fire after commit: `:support_desk_ticket_created`, `_status_changed`, `_assigned`, `_solved`, `_participant_added` and `_participant_removed`.
- If `respond_to?(:register_discourse_workflows_node)`, the plugin registers trigger nodes `trigger:support_desk_ticket_*` (following `plugins/discourse-assign/lib/discourse_workflows/nodes/assigned/v1.rb`, see the `discourse-workflow-nodes` skill).
- Output payloads never include note content.

**Alternatives considered**: automation triggerables. These can be added later with the same events. Shipping both doubles the surface and the tests.

## R-21 Behaviour decisions the spec leaves open

| Question | Decision |
|---|---|
| Status after an agent's first public reply | A New ticket becomes Open unless a command or macro sets another status in the same action. `first_response_at` is recorded. |
| Requester reply to a Pending or On hold ticket | The ticket becomes Open. A reply to a New ticket leaves it New. |
| Reply to a Closed ticket | A new ticket is created and linked through `previous_ticket_id`, the same as a reply after the reopen window. |
| Agent emails the desk with a new conversation (not a ticket reply) | Core group inbox behaviour: a plain group PM with no ticket data, which a lead can convert later. Commands are not parsed. This follows the edge case "treated as the agent; agents use the composer to file on someone's behalf". |
| An agent with `#note` attaches files | The files become uploads on the note, referenced by `UploadReference`. They are reachable only through note guardian checks and never through the portal. |
| "Desk's system author" | `Discourse.system_user`. History records `actor_kind: system`. |
| Requester whose email address belongs to a staff account | The portal identity is still that `User`. Portal controllers check only ticket membership and never call Guardian with that user for forum permissions. |
| Several desks and one portal | `/support` lists tickets from every desk the person is on. Branding (title and logo) comes from the desk of the sign-in link, and each ticket page uses its own desk's branding. |
| Plugin name | `plugins/support-desk`, Ruby module `SupportDesk`, setting `support_desk_enabled`. This matches recent bundled plugins such as `boards` and `live`. |

## R-22 Disabled plugin and rollout (FR-051)

**Decision**:
- When `support_desk_enabled` is false:
  - the receiver modifier returns `nil`;
  - the subject modifier passes the subject through unchanged;
  - scheduled jobs return early;
  - portal and API routes use a `constraints: lambda { SiteSetting.support_desk_enabled }` and return 404.
- Desk data is kept.
- Re-enabling the plugin does not backfill mail that arrived while it was off. That mail stays plain group PMs and can be converted.
