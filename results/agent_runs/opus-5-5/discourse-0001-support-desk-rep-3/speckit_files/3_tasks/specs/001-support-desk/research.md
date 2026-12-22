# Research: Support Desk

**Feature**: `001-support-desk` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions during planning. Each item below is a decision made from reading the spec and the repository. The code references are to the files that were inspected.

---

## R1. Packaging: a bundled plugin

- **Decision**: Build the feature as a new bundled plugin at `plugins/discourse-support-desk` (Ruby module `DiscourseSupportDesk`, `PLUGIN_NAME = "discourse-support-desk"`). It is controlled by the site setting `support_desk_enabled` (default `false`), declared through `enabled_site_setting`. Use the same layout as `plugins/discourse-solved` and `plugins/discourse-assign`: `plugin.rb`, `config/settings.yml`, `config/routes.rb`, `config/locales`, `db/migrate`, `app/{models,services,controllers,resources,jobs,mailers,views}`, `lib/discourse_support_desk`, `assets/javascripts/discourse`, `spec`, `test/javascripts`.
- **Rationale**: The spec requires a bundled plugin, off by default (FR-048). `requires_plugin PLUGIN_NAME` on every controller, together with `enabled_site_setting`, keeps the group inbox unchanged when the setting is off.
- **Alternatives considered**: A core feature behind a setting. Rejected because it would spread help-desk concepts across core and conflict with the instruction in `CLAUDE.md` not to name plugin features in core.

## R2. Picking the ticket and author for inbound email (core extension point)

- **Findings**: `lib/email/receiver.rb#process_destination` sends `Group` destinations to `create_group_post`. That method matches threads only through `IncomingEmail`/`EmailLog` message ids, and then creates a topic or a reply. Forwarded emails (`process_forwarded_email`) and bounces (`return if is_bounce? && !PostReplyKey`) are handled *before* the group branch. `create_post` then calls `add_other_addresses`, which invites **every** To/CC address. There is no modifier or event that runs before a post is created.
- **Decision**: Add one generic core extension point, `DiscoursePluginRegistry.apply_modifier(:email_receiver_route, nil, routing_context)`, as the **first** statement of `process_destination` for `Group` and `PostReplyKey` destinations.
  - `routing_context` (`Email::Receiver::RoutingContext`, a new read-only value object) exposes: destination, resolved sender user, `from_email`, mail headers, subject, `to`/`cc` addresses, extracted message ids, `body`/`elided`, `auto_generated?`, `bounce?`, `forwarded?`, `via_reply_key?` (whether the destination is a `PostReplyKey` whose user matches the sender), and `auth_verdict` (`:pass`/`:gray`/`:fail` from `Email::AuthenticationResults#verdict`, or `:fail` when `@from_email_substituted`).
  - The handler returns `nil` (use core behaviour) or an `Email::Receiver::Route` value object. A route is one of: `reply(topic:, reply_to_post:, user:, raw:, post_type:, skip_other_addresses: true)`, `create_topic(group:, user:, raw:, title:, skip_other_addresses: true)` or `handled` (the plugin dealt with the email itself, for example by holding it). The receiver then runs its **own** `create_reply`/`create_topic` with the route's arguments. Post creation, `IncomingEmail` linking, attachments, elided text and `PostJobsEnqueuer` therefore stay in core.
  - A second, small modifier, `:email_receiver_allow_auto_generated` (default `false`), is checked next to `block_auto_generated_emails`. The plugin returns `true` for desk addresses, so auto-replies reach the router and are recorded on the ticket (FR-014) instead of being rejected.
- **Rationale**: Without this hook the plugin cannot meet FR-009/FR-010 (sender-restricted subject matching), FR-011/FR-012 (agent authentication), FR-013 (command stripping) or FR-015 (restricted participant addition). The spec already lists this core change as a dependency. A route object, instead of handing internals to the plugin, keeps the core surface small and testable.
- **Alternatives considered**: (a) `DiscourseEvent :post_created` after the fact. Rejected: by then the wrong topic may have been chosen and every CC'd address already invited. (b) `reloadable_patch` prepending `Email::Receiver`. Rejected: fragile against a 1,900-line class that changes often. (c) A separate mail pipeline for desk addresses. Rejected: it would duplicate body selection, attachments, staged users and bounce scoring.

## R3. Sender authentication for agent email

- **Findings**: `Email::AuthenticationResults#verdict` returns `:gray` when `email_in_authserv_id` is blank, and `#action` maps only `:fail` to `:enqueue`. So "accept" does not mean "authenticated". `Email::Receiver#auth_res_action` already treats a substituted sender (`@from_email_substituted`) as unauthenticated. Reply-key addresses (`PostReplyKey`) are bound to one user, and core raises `ReplyUserNotMatchingError` on a mismatch.
- **Decision**: An email from a member of the desk's agent or lead group is "authenticated" (FR-011) only if (a) it arrived through a `PostReplyKey` destination whose `user_id` is that agent and whose post belongs to the ticket, **or** (b) `auth_verdict == :pass`, which requires a configured `email_in_authserv_id`. `:gray` is **not** enough. Anything else with an agent `From` is held (R4).
- **Rationale**: SC-009 requires that 100% of forged-sender commands are rejected. Accepting `:gray` would let any sender on a site without `email_in_authserv_id` act as an agent.
- **Alternatives considered**: Treat `:accept` as authenticated. Rejected for the reason above.

## R4. "Held for agent review" (FR-012)

- **Findings**: Core raises `AuthenticationFailedError` for unauthenticated private-message mail and only records it as a rejected `IncomingEmail`, which only admins see. There is no queue for held PMs.
- **Decision**: Add a plugin table, `support_desk_held_emails` (desk, incoming email, claimed agent, matched ticket, reason, state). The router returns `handled` after it creates the row. Agents and leads review held emails in a per-desk "Held emails" list. **Release** attaches the content to the chosen ticket as an agent-only note, quoted and attributed to the claimed address, and runs no commands. **Discard** marks the email reviewed. When a ticket was matched, an agent-only system note on it points to the held email.
- **Alternatives considered**: Reviewable queued posts. Rejected: the core review queue is staff-wide, not desk-scoped, and would expose desk mail to moderators who are not agents. Posting as a whisper only on the matched ticket was also rejected, because there is nowhere to put held emails that match no ticket.

## R5. Internal notes and per-desk whisper visibility

- **Findings**: Whisper visibility is user-wide (`User#whisperer?`). It is used through `Topic.visible_post_types(user)` (`app/models/topic.rb:585`), `PostGuardian#visible_post_types` (`lib/guardian/post_guardian.rb:519`, used by `can_see_post?`), `TopicView#filter_post_types`, `TopicGuardian#can_see_whispers?(_topic)` and `#can_create_whisper?`, `PostsController` (`can_create_whisper?`) and `PostCreator` (whisper inheritance). `PostAlerter#should_notify_user?` already calls `can_see_whispers?(post.topic)`. Group SMTP sends only `regular` posts (`PostAlerter#group_notifying_via_smtp`). `Post#publish_message!` sends hidden post types only to staff and the author.
- **Decision**: Internal notes **are whisper posts** on the ticket's topic. Add a narrow, topic-aware core extension:
  - `TopicGuardian#can_see_whispers?(topic = nil)` and `#can_create_whisper?(topic = nil)` return `true` if the user is a whisperer, **or** if `apply_modifier(:guardian_can_see_topic_whispers, false, guardian, topic)` returns `true`.
  - `Topic.visible_post_types(viewed_by, include_moderator_actions:, topic: nil)` includes `whisper` when `viewed_by.guardian.can_see_whispers?(topic)`.
  - Pass the topic at the read and write call sites that agents use on a single ticket: `TopicView#filter_post_types` and its `visible_post_types` uses, `PostGuardian#can_see_post?` (via `post.topic`), `PostsController#create` (the `can_create_whisper?` checks) and `PostCreator` (whisper inheritance). `Post#publish_message!` is left unchanged (see R6).
  - The plugin registers the modifier: `true` only when the topic is a non-deleted desk ticket and the user is in that desk's agent group or lead group (admins are already whisperers or staff).
  - List and aggregate surfaces (search, topic lists, user activity, `TopicsFilter`) keep the user-wide rule. A desk agent who is not a whisperer will not find notes through global search. This is acceptable: FR-018 only promises visibility on the desk's tickets.
- **Rationale**: Customer-facing channels already exclude whispers (PM notification emails, group SMTP, staged users' views, `PostAlerter`). If the modifier misfires, the safe result is that a note is hidden, never that it leaks. This gives FR-019 and SC-005 the strongest default.
- **Alternatives considered**: (a) A plugin-owned `support_desk_notes` table rendered in a plugin outlet. Rejected: it re-implements composer, mentions, uploads, edit history and reply threading, and it splits the agent export across two sources. (b) Adding agent groups to `whispers_allowed_groups`. Rejected: FR-018 explicitly forbids widening the site-wide audience.

## R6. Live updates for notes to agents who are not whisperers

- **Decision**: Leave core `Post#publish_message!` unchanged. It sends whispers only to staff and the author, which is safe: it never reaches customers. On each ticket event (field changes, notes, participants) the plugin sends a `MessageBus` message on `/support-desk/ticket/:topic_id`, restricted to `group_ids: [agent_group_id, lead_group_id]`. The payload carries ids only, never note text. The Ember ticket view subscribes to it, reloads the post stream and refreshes the sidebar. Loading the post goes through the topic-aware guardian.

## R7. Reference parsing and ticket matching

- **Decision**: `DiscourseSupportDesk::ReferenceParser` scans the subject with `/(?<![A-Za-z0-9])(PREFIX)[\s\-]?(\d{1,9})(?![0-9])/i`, built per desk from its escaped prefix. This matches `[SD-1042]`, `SD-1042` and `sd 1042` anywhere in the subject, including subjects rewritten by bridges. The router order is:
  1. Header match: `In-Reply-To`/`References` → `IncomingEmail.message_id` or a Discourse `EmailLog.message_id` → `post_id` on a topic of this desk's group. This keeps the core rule that `allow_unknown_sender_topic_replies` decides whether an unknown sender may join (FR-008).
  2. Subject match: for each reference in order, take the first ticket **of this desk** where the sender is the requester, a current participant or an authenticated agent (FR-009, edge case "multiple references").
  3. Otherwise open a new ticket. Set `mentioned_ticket_id` to the first reference found for this desk, if any (FR-010).
  4. If the matched ticket is `closed`, open a new ticket with `previous_ticket_id` set (FR-041). If it is `solved` and the sender is the requester or a participant, reopen it (status `open`) unless the email is auto-generated or a bounce.

## R8. Atomic, never-reused ticket numbers

- **Decision**: `support_desk_desks.last_ticket_number` (bigint). Allocate with one statement, `UPDATE support_desk_desks SET last_ticket_number = last_ticket_number + 1 WHERE id = $1 RETURNING last_ticket_number`. Back it with a unique index on `(desk_id, number)`. Ticket rows are soft-deleted (`deleted_at`) and never renumbered. Bulk conversion allocates inside the same statement, one conversation at a time, ordered by `topics.created_at, topics.id`, in a single job holding a desk-level advisory lock (`DistributedMutex`) so the order stays sequential.
- **Alternatives considered**: A PostgreSQL sequence per desk. Rejected: it needs DDL per desk and complicates backups. `MAX(number)+1` was rejected because it races and reuses numbers after deletes.

## R9. Email commands

- **Decision**: `DiscourseSupportDesk::CommandParser` reads leading lines of the body until the first line that is blank or not a command. Grammar (case-insensitive): `#note`, `#status (pending|on-hold|solved)`, `#priority (low|normal|high|urgent)`, `#assign (me|@username)`, `#macro <name>`. It returns the commands, the invalid lines and the remaining body. It runs **only** for authenticated agents (R3). For everyone else the body is posted unchanged. Commands are applied after the post exists, in order, through the same services as the UI (R12). Ignored or invalid commands produce one agent-only note.

## R10. Linked-file downloads and SSRF safety (core change)

- **Findings**: `FileHelper.download` → `FinalDestination` validates each hop (`validate_uri` runs per redirect, `max_redirects` is 5 when `follow_redirect: true`). IP filtering happens at connect time in `FinalDestination::SSRFDetector.lookup_and_filter_ips`, which **returns every resolved IP unfiltered** when `host_bypasses_checks?` matches the site-wide `allowed_internal_hosts`. Loopback and link-local addresses would then be allowed. `FinalDestination.with_url_policy` already provides a thread-scoped, per-call policy.
- **Decision**: Add `FinalDestination::SSRFDetector.with_additional_internal_hosts(hosts) { … }`, a thread-scoped block modelled on `with_url_policy`. Inside the block, a hostname that exactly matches (case-insensitive) one of `hosts` may resolve to private ranges, **but** any IP in `ALWAYS_BLOCKED_RANGES` is still filtered out. Those ranges are loopback `127.0.0.0/8` and `::1`, link-local `169.254.0.0/16` and `fe80::/10`, unspecified `0.0.0.0/8` and `::`, metadata `fd00:ec2::254/128`, and `100.100.100.200/32`, plus `blocked_ip_blocks`. Hosts outside the list keep the normal rules. The site-wide `allowed_internal_hosts` behaviour does not change.
  - The plugin's `FileFetcher` calls `FileHelper.download(url, max_file_size: 250.megabytes, follow_redirect: true, …)` inside `FinalDestination.with_url_policy(trusted_first_hop_policy)` and `with_additional_internal_hosts(desk.internal_file_hosts)`. Redirects stay capped at 5. Every hop passes `validate_uri` and the connect-time IP filter. The URL policy allows only `http(s)` on the standard ports, as `validate_uri_format` already enforces. The first URL must be on the desk's trusted hosts. Later hops may be any public host, so redirects to download CDNs work (story 8, scenario 2).
  - Upload rules: `UploadCreator` with `SiteSetting.authorized_extensions` and the sender as owner. A 250 MB cap that is larger than `max_attachment_size_kb` is a permanent failure ("too large for site").
  - Failure taxonomy. **Permanent** (no retry): size exceeded, disallowed extension, `SSRFDetector::DisallowedIpError`, URL policy refusal, HTTP 4xx other than 408/429. **Temporary**: timeouts, connection errors, 5xx, 408, 429. Temporary failures are retried by re-enqueuing the job with `delay: 5.minutes` and then `30.minutes`, tracked in `support_desk_file_fetches.attempts`.
- **Rationale**: FR-029 and SC-006 require per-hop checks, admin-only approval of private hosts, and refusal of loopback, link-local and metadata addresses in every case. The spec lists this core change as a dependency. CLAUDE.md requires `FinalDestination` for user-supplied URLs.

## R11. Requester portal: sessions, CSRF, caching and rendering

- **Findings**: `Middleware::AnonymousCache` treats any GET without the forum auth cookie as cacheable (`cacheable?`). It **stores** a response only when a controller called `discourse_expires_in` (`ANON_CACHE_DURATION`), but it **serves** any stored entry for the same key, and the key ignores unrelated cookies. Setting a `_bypass_cache` cookie makes `no_cache_bypass` false, which skips the anonymous cache entirely for that request. `app/views/layouts/no_ember.html.erb` is used for pages outside the Ember app (for example email unsubscribe).
- **Decisions**:
  - **Rendering**: The portal is server-rendered ERB in a plugin layout modelled on `no_ember`. It does **not** boot the Ember forum app, so portal users never receive preloaded forum data, a forum `current_user`, MessageBus subscriptions or forum session cookies. JSON forms (`/support/my.json`, `/support/my/:reference.json`) are rendered by plain serializers.
  - **Controllers**: `DiscourseSupportDesk::Portal::BaseController < ::ApplicationController`. It uses `requires_plugin`, skips `check_xhr`, `redirect_to_login_if_required` and `verify_authenticity_token` (replaced by portal CSRF, below), never reads `current_user`, and calls neither `log_on_user` nor `discourse_expires_in`. Every response gets `Cache-Control: no-store, private` and `Vary: Cookie`.
  - **Cache defence in depth**: When a session starts, the portal also sets `_bypass_cache=true; Path=/support; HttpOnly; Secure; SameSite=Lax`. Requests carrying the portal cookie therefore skip the anonymous cache in core without any core change. A request spec asserts that `X-Discourse-Cached` is absent and that A/B requests return their own data (FR-036, story 3, scenario 4).
  - **Sign-in token**: 32 random bytes, URL-safe. Only `SHA256(token)` is stored (`support_desk_portal_sign_in_tokens`). Valid for 30 minutes and single-use. `GET /support/sign-in/:token` shows a confirmation page, and only `POST` consumes the token. Mail scanners that prefetch links therefore cannot burn or use it.
  - **Session**: a `support_desk_portal_sessions` row (random id, `SHA256` of a session secret, user, expires in 30 days, `revoked_at`). Cookie `_sd_portal` is `cookies.encrypted` with HttpOnly, Secure (when `force_https`), `SameSite=Lax`, `Path=/support`, and a 30-day expiry. Each request re-checks the session row (not expired, not revoked) and the user: the user exists, is not `suspended?`, and the primary email does not end with `UserAnonymizer::EMAIL_SUFFIX`. Two event handlers also revoke sessions and outstanding sign-in tokens eagerly: `DiscourseEvent :user_anonymized` and `:user_destroyed` (both in core). Suspension is caught by the per-request check (FR-037).
  - **Portal CSRF**: a per-session token, stored hashed on the session row, rendered in forms and the `X-Support-Portal-CSRF` header for JSON, and compared in constant time on every non-GET request (FR-035).
  - **No forum activation**: The portal never calls `user.activate`, `update_last_seen!`, `UserAuthToken` or `log_on_user`. Staged users stay staged.
  - **Rate limits**: `RateLimiter.new(nil, "sd-portal-email-#{sha(email)}", 3, 15.minutes)` and `RateLimiter.new(nil, "sd-portal-ip-#{ip}", 20, 1.hour)`, configurable through hidden settings. When a limit is hit the response is still the generic "check your inbox" (FR-031).
  - **Identical responses**: The sign-in request always renders the same page. Mail is sent from a job (`Jobs::DiscourseSupportDesk::SendPortalSignInLink`), so response timing does not depend on whether the address exists.
- **Alternatives considered**: An Ember route inside the forum app. Rejected: it loads forum preload data and its session machinery for people who must stay anonymous, which makes FR-032 and FR-036 harder to guarantee. Changing `AnonymousCache` was rejected as unnecessary given `_bypass_cache` plus never calling `discourse_expires_in`.

## R12. Business logic as service objects

- **Decision**: Write every state change as a `Service::Base` service under `app/services/discourse_support_desk/`, following `.skills/discourse-service-authoring`. Controllers (UI, JSON:API, portal), the email router, macros and SLA rules all call the **same** services. Examples: `Ticket::UpdateFields` (status, priority, assignee), `Ticket::AddNote`, `Ticket::PostReply`, `Ticket::RemoveParticipant`, `Macro::Apply`. This gives "identical outcomes on all four paths" (FR-023) and identical permission checks for the API (FR-045). Each service locks the ticket row (`ticket.lock!` inside `transaction`). Status transitions into `solved` record `solved_at` and enqueue the solved email **after commit** only when the previous status was not `solved`. That guarantees at most one solved email per transition (edge case "concurrent status changes").

## R13. Macros and group grants

- **Decision**: Store `actions` as an ordered `jsonb` array, validated by an `ActiveModel` contract with a per-kind schema: `set_status`, `set_priority`, `add_tags`, `assign` (`me` | user id), `add_requester_to_group` (group id), `add_note` (text). `Macro::Apply` runs the actions in order. Each action runs in its own `begin/rescue`, collects failures and posts one agent-only note. Reply text is rendered with a whitelist of placeholders (`{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}`, `{{ticket.subject}}`) by plain string substitution, with no template engine.
  - Group grants use `group.add(requester)` and `GroupActionLogger.new(actor, group).log_add_user_to_group(requester)`. The actor is the applying agent, or `Discourse.system_user` for SLA rules (FR-024). Grantability is re-checked when the macro is applied: the group must be in `support_desk_grantable_groups` for the desk, `!group.automatic`, and its id must not be in `Group::AUTO_GROUPS`. The admin-only API that edits the grantable list rejects automatic groups (FR-022).
  - Tags use `DiscourseTagging.tag_topic_by_names(topic, actor.guardian, names, append: true)`, so site tag rules apply (FR-025).

## R14. PDF transcripts

- **Findings**: The spec assumes an existing PDF-generation capability, but **there is none in the repository**. Only `pdf-reader` (parsing) is in the `Gemfile`.
- **Decision**: Add `prawn` (and `prawn-table`, if used for the header block) to the core `Gemfile` under a `# for discourse-support-desk` comment, with `require: false`. This follows the pattern used for other bundled plugins (`# for discourse-ai`, `# for discourse-subscriptions`). `DiscourseSupportDesk::TranscriptRenderer.new(ticket, audience: :customer | :agent).render` is the single renderer (FR-039):
  - `:customer` selects `post_type = regular`, not deleted and not hidden.
  - `:agent` adds whisper posts (notes and agent-only system notes).
  - Both render oldest first, with author display name, UTC timestamp and attachment file names, but no embedded files.
  - Fonts: the bundled Prawn fonts plus one Unicode TTF (Noto Sans), so non-Latin content renders.
  - The solved email renders the customer transcript **once per solve** and attaches the same bytes to every recipient. That keeps the release-day wave (1,400 solved emails an hour) cheap.
- **Alternatives considered**: Headless Chrome (`print-to-pdf`). Rejected: no browser exists on Sidekiq hosts, and it adds operational weight. HTML transcripts are out of scope.

## R15. Outbound subjects carry the reference

- **Decision**: Register the existing `:message_builder_subject` modifier (`lib/email/message_builder.rb:162`). When `opts[:topic_id]` belongs to a desk ticket and the subject does not already contain `[REF]`, prefix `[REF] `. This covers group SMTP mail, reply-by-email notifications to staged requesters and participants, and the plugin's own mail (acknowledgement, welcome, solved, sign-in). Topic titles are **not** changed.
- **Alternatives considered**: Writing `[SD-1042]` into the topic title. Rejected: agents' edits could remove it, it conflicts with title validations, and it mixes data into content.

## R16. Agent ticket lists and search

- **Decision**: Add a ticket list per desk at `/support-desk/:desk_id/tickets` in the Ember app, filterable by status, priority and assignee, and including the reference. Add `support_desk_reference` to the topic list item and topic view serializers (with `include_condition` for agents of that desk only), so group inbox lists show the reference. Search gets an advanced filter, `register_search_advanced_filter(/\Aticket:([a-z]{2,6})-(\d+)\z/i)`, which resolves only tickets the searcher can see. Bare `SD-1042` search is supported in the desk ticket list's search box.

## R17. Assignee: no dependency on discourse-assign

- **Decision**: The ticket stores `assignee_id` itself, and the assignee must be an agent of the desk (FR-025). The plugin does not depend on `discourse-assign`, which can be disabled independently and uses a different permission model (`assign_allowed_on_groups`).
- **Alternatives considered**: Reusing `Assignment`. Rejected because of that coupling. If later wanted, a follow-up can mirror the assignment into it.

## R18. SLA computation and rules

- **Decision**: Use a 24/7 clock (spec assumption). `support_desk_sla_targets` holds `(desk_id, priority, first_response_minutes, next_response_minutes)`. `sla_due_at` is:
  - `created_at + first_response` until the first public agent reply;
  - then `nil` until the next customer reply;
  - then `last_customer_reply_at + next_response`;
  - `nil` while the ticket is `pending`, `on_hold`, `solved` or `closed`;
  - recomputed when the priority changes.

  Public agent replies (from the UI, from authenticated email, or from macro reply text) satisfy the target. Notes do not (FR-042). A breach is `sla_due_at < now`; `sla_breached_at` is recorded for the dashboard. The scheduled job `Jobs::DiscourseSupportDesk::EvaluateSlaRules` runs `every 5.minutes`, which meets the FR-043 bound of at least every 10 minutes. It selects tickets with `status = rule.status AND status_changed_at <= now - elapsed`. It inserts into `support_desk_sla_rule_applications (rule_id, ticket_id, period_started_at = status_changed_at)` with a unique index, and applies the macro only when the insert succeeds (at most once per qualifying period). `Jobs::DiscourseSupportDesk::AutoCloseSolvedTickets` runs hourly and closes tickets whose `solved_at <= now - desk.auto_close_days`.

## R19. Lifecycle events for site automation

- **Decision**: The plugin triggers `DiscourseEvent`s: `:support_desk_ticket_created`, `:support_desk_ticket_updated` (with changed field names and old and new values for status, priority and assignee), `:support_desk_ticket_solved`, `:support_desk_ticket_reopened`, `:support_desk_ticket_closed`, `:support_desk_participant_added`, `:support_desk_participant_removed`, `:support_desk_note_added` (ids only, **never** the raw text) and `:support_desk_csat_recorded`. When `discourse-workflows` is present, register trigger nodes through `register_discourse_workflows_node` (the pattern in `plugins/discourse-assign/plugin.rb`), with output schemas that never contain note content (FR-047). Follow `.skills/discourse-workflow-nodes`.

## R20. Agent API on the JSON:API Kit

- **Findings**: `JsonApiKit::BaseController` and `JsonApiKit::Resource` are already used by `plugins/discourse-data-explorer` (`QueriesController`, `QueryResource`) together with `Service::Base` services and `add_api_key_scope`.
- **Decision**: Build the agent API on the **existing** Kit API only: resources `support-desk/tickets`, `support-desk/notes`, `support-desk/macros` and `support-desk/macro-applications`, plus a read-only `support-desk/ticket-events`. "Apply macro" and "add note" are modelled as **creating** a `macro-applications` or `notes` resource, so no custom-action support is needed from the Kit. API key scopes are `add_api_key_scope(:support_desk, { read: …, write: … })`. **No change to the Kit is planned.** If implementation hits something the Kit cannot express, stop, tell the engineer, and coordinate with `@discourse/dev-xp` and the Kit owner, as `CLAUDE.md` requires.

## R21. Staff action log and desk timeline

- **Decision**: Admin actions (desk create and delete, agent group, lead group, grantable groups, internal file hosts) use `StaffActionLogger#log_custom("support_desk_<action>", details)` (FR-046). Lead setting changes and all ticket changes go to `support_desk_events` (ticket_id is null for desk-level events), with `actor_id` set to `Discourse.system_user.id` for "system". Ticket timeline events are **not** written as small-action posts, because those would show up in forum views that requesters with forum accounts can see.

## R22. Constitution status

- **Finding**: `.specify/memory/constitution.md` is still the unfilled template. No ratified principles exist.
- **Decision**: For the Constitution Check gates, use the binding project rules from `CLAUDE.md` (conventions, security, services, testing skills, Kit ownership, migrations skill, lint). This is recorded in plan.md. Running `/speckit-constitution` is recommended before `/speckit-tasks`, but it is not part of this step.
