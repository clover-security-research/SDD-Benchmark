# Research: Support Desk

**Feature**: `001-support-desk` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question raised while filling the plan's Technical Context. Each entry records the decision, why, and what else was considered. Nobody was available to confirm choices, so every decision below was made by the planner from the codebase and the spec; items that should be re-confirmed by the PM / eng lead / email reviewer are marked **(confirm)**.

Codebase facts cited below were verified in this checkout (paths are repo-relative).

---

## R1. Packaging and enablement

- **Decision**: New bundled plugin `plugins/discourse-support-desk` (Ruby namespace `DiscourseSupportDesk`, `PLUGIN_NAME = "discourse-support-desk"`), structured like `plugins/boards` (Rails engine with `isolate_namespace`, Zeitwerk-autoloaded `app/**`, logic wired in `after_initialize`). Single site setting `support_desk_enabled` (default `false`, category `support_desk`) declared with `enabled_site_setting`. Every hook (receiver handler, subject modifier, serializers, jobs, routes via `requires_plugin`) returns early unless the setting is on **and** the group/topic belongs to a desk.
- **Rationale**: Spec FR-001 (off by default, no behaviour change while off). Plugin-shaped code keeps the desk out of core paths except where an extension point is unavoidable (R4, R14).
- **Alternatives**: Core feature behind a setting (rejected: large surface, not optional); upcoming-change flag (rejected: the feature is opt-in per site, not a staged rollout of a default).

## R2. Ticket = existing group PM topic + plugin row

- **Decision**: A ticket is a row in `support_desk_tickets` with a unique `topic_id` pointing at the group-inbox private message. Requester and participants stay in `topic_allowed_users` (core PM access, threading, group SMTP fan-out keep working); desk-specific metadata lives in plugin tables (see data-model.md).
- **Rationale**: FR-006 (search, assign, bookmarks, review keep working). Mirrors `discourse_solved_solved_topics` / `assignments` (topic-keyed plugin tables).
- **Alternatives**: Topic custom fields (rejected: no constraints/indexes for numbering, status queries and dashboards); a separate conversation model (rejected: loses every existing group-inbox feature).

## R3. Concurrency-safe, never-reused ticket numbers

- **Decision**: `support_desk_desks.last_ticket_number` is incremented with `UPDATE support_desk_desks SET last_ticket_number = last_ticket_number + 1 WHERE id = :id RETURNING last_ticket_number` inside the same transaction that inserts the ticket; unique index on `(desk_id, number)`. Ticket rows are never hard-deleted when the topic is deleted (they are hidden with the topic), and the counter only grows, so numbers are never reused.
- **Rationale**: Same pattern core uses for `Topic.next_post_number` (`app/models/topic.rb:1029`). The row lock serialises concurrent creators per desk only. Bulk conversion (FR-007) iterates topics ordered by `topics.created_at, topics.id` and allocates numbers in that order.
- **Alternatives**: Postgres `SEQUENCE` per desk (rejected: DDL per desk, awkward in multisite); `MAX(number)+1` (rejected: races, reuse after delete); `DraftSequence`-style upsert (equivalent but less clear for a row that already exists).

## R4. Taking over inbound email for desk groups

- **Finding**: `Email::Receiver` has no plugin hooks or modifiers in its routing path (`lib/email/receiver.rb`). Group mail reaches `process_destination` (1011) → `create_group_post` (1069), which threads only by Message-ID (`IncomingEmail`/`EmailLog`), auto-adds To/CC via `add_other_addresses` (1799) for any sender, and **rejects** (does not queue) PM mail failing DMARC (comment at 1713–1717). Agent replies through a personal reply key arrive via the `PostReplyKey` branch (1044–1066), not the group branch.
- **Decision**: Add **one narrow core extension point** at the top of `Email::Receiver#process_destination` (before forwarded-mail handling): a plugin modifier `:email_receiver_destination_handler` that receives the destination (`Group` or `PostReplyKey`), the resolved user (may be nil) and the receiver, and may return a handler that fully processes the email (returning truthy) instead of the core branch. The plugin's `DiscourseSupportDesk::Inbound::Router` claims the mail only when the setting is on and the destination group is a desk group, or the reply key's post belongs to a desk ticket. Core exposes the read-only data the handler needs via existing/public receiver methods (`mail`, `incoming_email`, `subject`, `is_auto_generated?`, `auth_res_action`/authentication verdict, `select_body`, `create_post`-equivalent helpers, `stage_from_user`). See [contracts/core-extension-points.md](./contracts/core-extension-points.md).
- **Rationale**: Desk threading (FR-010–FR-012), participant rules (FR-020), agent verification (FR-015/FR-018) and held-for-review (FR-014/FR-018) all contradict the current group branch, so patching individual lines would be brittle. A single modifier keeps core behaviour byte-identical when no handler claims the mail (FR-001). Wording in core describes the mechanism only (CLAUDE.md).
- **Alternatives**: `prepend` on private `create_group_post` (rejected: private API, breaks silently on core refactors, misses the reply-key and forwarded branches); post-hoc fix-ups in `:post_created` (rejected: the wrong ticket/participants would already have been created and emailed).

## R5. Threading order and subject references

- **Decision**: For a desk, the router resolves the target ticket in this order:
  1. Reply key (agent personal address) → that ticket.
  2. Threading headers: `Email::MessageIdService.find_post_from_message_ids` + `IncomingEmail`/`EmailLog` lookups restricted to topics of this desk's tickets → that ticket (regardless of subject; FR-010).
  3. Subject references: regex `/(?<![A-Za-z0-9])\[?(PREFIX)[-\s]?(\d{1,9})\]?(?![A-Za-z0-9])/i` built from this desk's prefix (escaped); candidates are tried in order of appearance; the first ticket of **this desk** on which the sender is requester, current participant, agent or lead is used (FR-011, edge case "several references").
  4. Otherwise a new ticket; if any candidate reference matched an existing ticket of this desk, the new ticket gets a `mentions` link to it and an agent-visible flag (FR-012). The sender is never added to the referenced ticket.
  - This ignores the group's `allow_unknown_sender_topic_replies` flag for desk groups (FR-011 explicitly).
- **Rationale**: Header threading is authoritative; subject matching is gated on existing membership so a guessable sequential reference grants nothing (spec deviation "Subject-reference threading").
- **Alternatives**: Subject match for any sender (PRD; rejected — data leak); random references (rejected — breaks "quotable", PRD G1).

## R6. Verified agent senders

- **Finding**: `Email::AuthenticationResults` evaluates only DMARC; with `email_in_authserv_id` blank the verdict is `:gray` and mail is accepted. Group SMTP sends use the group address as Reply-To and generate **no** reply keys (`app/mailers/group_smtp_mailer.rb:49`, `lib/email/message_builder.rb:304–311`); personal notifications to real users do carry `%{reply_key}` addresses when `reply_by_email_enabled`.
- **Decision**: An inbound email is from a *verified agent* when its sender is a member of the desk's agent or lead group **and** either (a) it arrived on a `PostReplyKey` owned by that user for a post in the same ticket (core already checks From matches the key's user), or (b) `Email::AuthenticationResults` returns verdict `:pass` (not `:gray`) and the From address was not substituted (`@from_email_substituted` false), i.e. DMARC alignment with From. Anything else from an agent's address on the shared desk address is **held** (R8), with an agent-only note "sender could not be verified — enable sender authentication results or reply from your notification email".
- **Rationale**: FR-015/FR-018; From is forgeable and agent mail can run commands including group grants.
- **Operational note (confirm)**: Shared-address agent commands need `email_in_authserv_id` configured; the quickstart and admin desk page surface a warning when it is blank. Per-agent reply addresses need `reply_by_email_enabled` + `reply_by_email_address` containing `%{reply_key}`; the desk creation screen warns when these are missing.
- **Alternatives**: Trust From (PRD; rejected); per-agent secret tokens in subject (rejected: leaks in forwarded mail, poor UX).

## R7. Agent email commands

- **Decision**: `DiscourseSupportDesk::Inbound::CommandParser` reads leading lines of the reply body (after `select_body` elision, before the first non-blank, non-`#command` line). Grammar in [contracts/inbound-email.md](./contracts/inbound-email.md). Recognised commands are dispatched to the same services the UI/API use (`UpdateTicket`, `ApplyMacro`, `CreateNote`) with the agent's guardian. Unknown/invalid commands are stripped and listed in one agent-only note. For non-agent or unverified senders the parser is not run (lines stay as text; FR-019).
- **Rationale**: Single code path for permissions (FR-016, SC-008).

## R8. Held messages (failed authentication, unverified agent)

- **Decision**: Desk mail that fails sender authentication (verdict `:fail` or core's forced `:enqueue`), or claims an agent sender but cannot be verified, is stored in `support_desk_held_messages` (raw stays in `incoming_emails`; row links ticket if resolvable by headers, else desk) and announced by an agent-only note. Held mail applies no commands, adds no participants, triggers no downloads and sends nothing. Agents can **Release** (posts it as the resolved sender with no commands, through the normal non-agent path) or **Discard**; both are timeline events.
- **Rationale**: FR-014 says "follow the site's existing handling (held for review)". For PMs core currently *rejects* rather than queues; a desk-local hold matches the spec's intent without changing core reviewable semantics, and keeps held content out of every customer-facing channel. **(confirm)** that holding rather than bouncing is acceptable for non-agent senders.
- **Alternatives**: Core `ReviewableQueuedPost` (rejected: visible to site moderators who are not desk agents, and would publish into the PM on approval with core side effects); reject as today (rejected: spec requires hold + note).

## R9. Internal notes, agent-only notes, timeline — **not posts**

- **Finding**: Whisper visibility is site-wide: `Topic.visible_post_types` checks `user.whisperer?` (`app/models/topic.rb:585`), `Guardian#can_see_whispers?(_topic)` ignores the topic, and `Post.types` is a closed enum. Non-staff agents are not whisperers unless the agent group is added to `whispers_allowed_groups` site-wide, which FR-023 forbids; conversely any whisperer able to see the PM (e.g. moderators via flags) would see notes.
- **Decision**: Internal notes, agent-only system notes and timeline events are stored in plugin tables (`support_desk_notes`, `support_desk_ticket_events`), never as posts. They are rendered only by desk-agent UI/API/agent export, each gated by `DeskGuardian#can_work_ticket?`. Customer-facing code paths (portal, outbound email, customer transcript, added-participant email) read **only** `posts` with `post_type = regular`, not deleted, not hidden — they have no code path to notes at all. Notes support Markdown cooked with `PrettyText.cook` and uploads; agents are notified via plugin notifications (`Notification.types[:custom]`) instead of core mentions.
- **Rationale**: "Secure by construction" for FR-023/FR-024 and SC-006: no core feature (email digests, group SMTP, mailing-list mode, search, user activity, RSS, topic print, data export) can leak a note because notes are not posts. Status/priority/assign changes likewise go to the plugin timeline, not small-action posts, so they never appear in portal or emails.
- **Trade-off**: Notes are not found by core full-text search and are not interleaved in the core post stream; the ticket workspace renders an "Activity" panel merging notes and events chronologically, and the agent ticket list search includes note text via a plugin query. Accepted for v1.
- **Alternatives**: Whisper posts + Guardian/TopicView prepends (rejected: needs overriding many call sites — `Topic.visible_post_types`, `Post.secured`, mailers, PostAlerter, search, exports — any missed path leaks); a new post type (rejected: closed enum, core change across the codebase).

## R10. Outbound email and `[REF]` subjects

- **Decision**: Register the existing `:message_builder_subject` modifier (`lib/email/message_builder.rb:162`). When `opts[:topic_id]` is a desk ticket (looked up via a cached per-request map), prefix `"[SD-1042] "` unless the subject already contains `[SD-1042]` (case-insensitive). This covers group SMTP (`GroupSmtpMailer` passes `topic_id`) and site mail notifications. Plugin-originated mail (sign-in link, added-participant, solved) uses a plugin mailer `DiscourseSupportDesk::DeskMailer` that builds the subject itself and sends through group SMTP delivery options when the group has SMTP enabled, otherwise site mail.
- **Rationale**: FR-004 without touching core mailers; notes are not posts so the existing fan-out never sees them.
- **Alternatives**: Prepending `GroupSmtpMailer` (rejected: misses site-mail path).

## R11. Participants

- **Decision**: Participants are `topic_allowed_users` rows plus a `support_desk_participants` row (source, added_by, removed_at). The router adds From/To/CC addresses only when: the email is authenticated (verdict not `:fail`), not auto-generated/bounce, and the sender is the ticket's requester or a current participant (FR-020). Exclusions reuse core rules (`should_invite?` semantics: notification email, reply-by-email addresses, group incoming addresses, category `email_in`) plus all addresses of every desk and of agents/leads. Count is capped by `SiteSetting.maximum_staged_users_per_email` (`config/site_settings.yml:2415`); overflow addresses listed in an agent-only note. Each new participant gets exactly one added-participant email (job keyed on participant row id, idempotent). Removal deletes the `topic_allowed_users` row (stops core fan-out immediately) and sets `removed_at` (portal checks fail on next request).
- **Rationale**: Reuses core delivery so participants get ticket mail; plugin row provides history and source.

## R12. Assignment

- **Decision**: discourse-assign (bundled) is the assignment mechanism (FR-006 "existing assign keeps working"): ticket assignment calls `Assigner.new(topic, acting_user).assign(agent)` / `unassign` (`plugins/discourse-assign/lib/assigner.rb:265, 415`). The plugin mirrors the current assignee into `support_desk_tickets.assignee_id` (for lists/dashboards/SLA rules) by listening to `:assigned`/`:unassigned` events. Desk rule: an assignee must be a current member of the desk's agent group; assignments made elsewhere to a non-agent are reverted with an agent-only note. If assign is disabled, desk assignment writes `assignee_id` only and the sidebar shows assignment without core assign integration.
- **Prerequisite**: The desk's agent group must be in `assign_allowed_on_groups`; desk creation shows a blocking hint if not (admins choose; the plugin does not silently change site settings).

## R13. Macros and SLA rules

- **Decision**: `support_desk_macros` with `actions` as a validated JSONB array (`[{type: "set_status", value: "solved"}, …]`, schema in data-model.md). One service, `DiscourseSupportDesk::ApplyMacro`, is called from composer endpoint, `#macro` email, API and SLA sweep. It takes an *actor* (`Actor::Agent(user)` or `Actor::SlaRule(rule)`) and authorises each action at apply time against desk state: applying agent still in agent group; assignee still an agent; group still in desk grantable list and not automatic. Failed actions are skipped with an agent-only note; others continue. Reply text: placeholders substituted with values escaped for Markdown and HTML (`DiscourseSupportDesk::Placeholder.render`) so markup in names is inert (FR-026); posted via `PostCreator` as the agent, or as `Discourse.system_user` for SLA rules (the "desk's automated author"; authorisation never uses system-user powers). Group grants call `group.add(user)` and `GroupActionLogger#log_add_user_to_group` (group membership history, FR-031). Idempotency: tags/group-add/assign are no-ops when already applied; concurrent applications on one ticket serialise with `ticket.with_lock`.
- **Grantable groups**: admin-managed `support_desk_grantable_groups`; validation rejects automatic groups (staff/admins/moderators/trust levels), any desk's agent or lead group, and groups that moderate categories. **(confirm)** the two extra exclusions beyond the spec.
- **SLA rules**: `support_desk_sla_rules(condition JSONB, macro_id)`. Sweep job `Jobs::DiscourseSupportDesk::SlaSweep` runs `every 5.minutes` (meets "within 10 minutes"). "At most once per qualifying state" enforced by unique `(sla_rule_id, ticket_id, state_started_at)` in `support_desk_sla_rule_runs`. Macro deletion sets dependent rules `broken_at` (FK `ON DELETE SET NULL` + callback), rules with null macro are skipped silently.

## R14. Linked-file capture and SSRF

- **Finding**: `FinalDestination` validates every hop and pins connections to filtered IPs (`lib/final_destination.rb:172–225, 278`; `lib/final_destination/http.rb:43–62`). The only private-network allowlist is the global `allowed_internal_hosts` setting (`lib/final_destination/ssrf_detector.rb:67–84`); there is no per-request allowance.
- **Decision**:
  - Public trusted hosts: exact, case-insensitive host match against `support_desk_desks.trusted_file_hosts` (seeded with FR-034 list). Downloads use `FinalDestination.new(url, follow_redirects: true, max_redirects: 5)#get` streaming into a tempfile with a 250 MB byte cap (abort on exceed → permanent failure). Every hop is re-validated by `FinalDestination` (public IPs only).
  - Private hosts: **narrow core addition** to `FinalDestination` / `FinalDestination::HTTP` / `SSRFDetector`: an optional per-instance `private_network_host:` argument. It permits private ranges (RFC 1918, CGNAT, IPv6 ULA) **only** for the initial request when the hop's host equals that exact host; it never permits loopback, link-local (incl. `169.254.169.254`), `blocked_ip_blocks`, and it is cleared before following any redirect, so a redirect to a private address (or back to the approved host) is refused. Global `allowed_internal_hosts` is untouched. See [contracts/core-extension-points.md](./contracts/core-extension-points.md).
  - Approval: `support_desk_private_file_hosts(desk_id, host, approved_by_id)` editable only by site admins (staff action log).
  - Jobs: `CaptureLinkedFile` per link. Transient failures (timeouts, 5xx, connection reset) → agent-only note + retry at +5 min and +30 min via `Jobs.enqueue_in` with attempt counter (max 2 retries). Permanent (too large, blocked IP, untrusted redirect, disallowed extension) → note, no retry.
  - Upload: `UploadCreator` with `for_private_message: true`, owned by the email sender, linked to the post and appended to the post raw as an attachment link below the original URL (rebake). The site's `authorized_extensions` still applies; the 250 MB desk cap replaces `max_attachment_size_kb` for captures only. **(confirm)** that overriding the size cap (but not extensions) is acceptable.
  - Never run for agent mail, auto-generated mail, held/failed-auth mail (FR-033, US8-7).
- **Rationale**: Spec FR-035–FR-037 and the repository's SSRF rules (CLAUDE.md: use `FinalDestination`, validate every hop). A per-request option in core is the minimum change that does not widen site-wide SSRF exposure.
- **Alternatives**: Adding hosts to `allowed_internal_hosts` (rejected: site-wide, affects onebox and all downloads, and its bypass also skips IP checks entirely); plugin-owned HTTP client with own IP filtering (rejected: duplicates security-critical code, violates CLAUDE.md guidance).

## R15. Requester portal: rendering, session, caching

- **Decision — rendering**: Server-rendered ERB pages under `/support/:desk_slug/...` with a plugin layout (precedent: `plugins/blog/app/controllers/blog/review_reader_controller.rb` with its own layout), plus `.json` variants of the same actions for structured data (FR-046). No Ember app shell is booted.
  - **Rationale**: Works on `login_required` sites (controllers `skip_before_action :redirect_to_login_if_required`), never preloads forum `currentUser`/site data, shows no forum UI (US4-8), smallest payload for the 300 ms p95 target (SC-003). Agent-facing UI stays in Ember with ui-kit/FormKit per CLAUDE.md; the ui-kit rule applies to Ember UI, and the portal is a deliberate non-Ember surface. **(confirm)** with design.
  - **Alternative**: Ember route hiding header/sidebar (workflows/blog-review/invites precedent) — rejected for v1 because it boots the full forum client and interacts with `login_required` client redirects.
- **Decision — sign-in**: `POST /support/:desk_slug/sign-in` always responds identically and enqueues `SendPortalSignInLink` with the normalised email; the job does the lookup (requester or current participant of ≥1 ticket of the desk) and sends only if found, so response timing does not depend on existence (FR-039). Rate limits (`RateLimiter`, applied before anything else, identical for all addresses): 3 per normalised address per 15 min (key on SHA-256 of the address), 20 per IP per hour; plus a hidden setting to tune both.
- **Decision — link**: `support_desk_portal_login_tokens(token_hash SHA-256, user_id, desk_id, expires_at = +30 min, used_at)` — same pattern as `EmailToken` (`app/models/email_token.rb`). GET on the link renders a "Continue" page; only the POST consumes the token (mail scanners prefetch GETs). Used/expired → "request a new link".
- **Decision — session**: `support_desk_portal_sessions(token_hash, user_id, expires_at = +30 days, last_used_at, revoked_at)`; cookie `_sd_portal` (encrypted, `httponly`, `secure` when `force_https`, `SameSite=Lax`, `path=/support`) holds the raw session token. `current_user` is never set and `log_on_user` never called, so no forum login, no `last_seen_at`/`user_visits` updates (`lib/auth/default_current_user_provider.rb:266–279`), and no forum UI. Every request reloads the user (must exist, not suspended/anonymised) and re-checks ticket access from `support_desk_participants`/requester (FR-044, edge case "cookie stolen or user removed").
- **Decision — caching**: Portal actions never call `discourse_expires_in`, set `Cache-Control: private, no-store`, and the plugin registers `register_anonymous_cache_key(:sd_portal)` keyed on presence of `_sd_portal` as defence in depth (`lib/middleware/anonymous_cache.rb` ignores unknown cookies). Only the sign-in page may be served with `discourse_expires_in 1.minute`. Performance comes from indexed queries and a per-session in-process-free design (see plan Performance Goals). Under `force_anonymous!` load-shedding, cookies are stripped and the portal shows the sign-in page — acceptable degradation.
- **Decision — CSRF**: Portal forms include Rails authenticity tokens (`protect_from_forgery` inherited from `ApplicationController`); JSON writes require the `X-CSRF-Token` header obtained from `GET /session/csrf`-equivalent portal endpoint; cookie is `SameSite=Lax` (FR-045).
- **Non-reveal**: Ticket not found and ticket not accessible both raise the same `Discourse::NotFound` rendered by the portal layout (FR-044, US4-4).

## R16. Transcripts (PDF)

- **Finding**: No PDF generator exists in the repo; `pdf-reader` only reads PDFs. Bundled plugins add gems to the core `Gemfile` with `require: false` under a `# for <plugin>` comment (e.g. stripe).
- **Decision**: Add `prawn` (pure Ruby, no system binaries; licence compatible with GPLv2) to the core `Gemfile` with `require: false` under `# for discourse-support-desk`. Ship Noto Sans Regular/Bold TTF in `plugins/discourse-support-desk/vendor/fonts/` for Unicode Latin/Greek/Cyrillic; glyphs outside the font are replaced by a fallback and logged (CJK coverage is a known v1 limitation **(confirm)**). One renderer `DiscourseSupportDesk::TranscriptRenderer.new(ticket, audience: :customer | :agent)`:
  - `:customer` reads only regular, visible posts (author display name, timestamp, plain text extracted from `cooked`, attachment file names). It never queries notes/events/held tables — enforced by code structure and a spec that seeds notes containing a sentinel string and asserts it is absent from customer PDFs, emails and portal pages (SC-006).
  - `:agent` adds internal and agent-only notes interleaved chronologically, each labelled "Internal note".
  - Generated in jobs (solved email) or synchronously for agent export with a per-user rate limit (reuse `max_prints_per_hour_per_user` semantics).
- **Alternatives**: Headless Chrome/wkhtmltopdf (rejected: system binaries not in the standard image); HTML transcript (out of scope for v1).

## R17. Solve lifecycle, CSAT, reopen, auto-close

- **Decision**: `UpdateTicketStatus` service is the only writer of `status`; on transition to `solved` it sets `solved_at`, increments `solve_cycle`, and enqueues `SendSolvedEmail(ticket_id, solve_cycle)` (idempotent per cycle → exactly one solved email, FR-048). Rating links are signed with `Rails.application.message_verifier("support_desk_rating")` over `(ticket_id, user_id)`; GET shows a confirmation page, POST upserts `support_desk_ratings` unique `(ticket_id, user_id)` (later clicks change, FR-050). The rating is attributed to the ticket's assignee at solve time (`solved_assignee_id`) for dashboards.
  - Reopen: requester/participant reply (email or portal, non-automated) while `solved` → `open`, SLA recomputed. Replies to `closed` tickets → new ticket linked `follow_up_of`. Auto-close: sweep moves `solved` older than `desk.auto_close_days` to `closed`; the reopen window therefore equals `auto_close_days` (spec assumption).
- **Rationale**: FR-048–FR-052.

## R18. SLA computation

- **Decision**: 24/7 clock. `desk.sla_policy` JSONB: `{ "first_response": {"low": 1440, "normal": 480, "high": 120, "urgent": 30}, "resolution": {...} }` in minutes. `sla_due_at` = `created_at + first_response[priority]` until `first_response_at` is set by the first **public agent reply** (in-app, email, macro reply text; notes don't count), then `last_customer_reply_at + resolution[priority]` while status is new/open; `null` while pending/on hold/solved/closed. Breach detection in the sweep sets `sla_breached_at`.
- **Rationale**: FR-058; simplest model consistent with the dashboard metrics.

## R19. API (FR-053) and the JSON:API Kit

- **Finding**: The Kit (`lib/json_api_kit`, `app/controllers/json_api_kit/*`) is used by `plugins/discourse-data-explorer` for `/api/...` resources with services, keyset pagination, filters, and `add_api_key_scope` scopes. It has no documented custom-action concept; it is owned by `@Flink` (CODEOWNERS "JSON:API Kit").
- **Decision**: Expose the public API as Kit resources using only its existing API: `support-desk-tickets` (index with filters/sort/pagination, show, update of status/priority/assignee), `support-desk-notes` (create), and `support-desk-macro-applications` (create — models "apply a macro" as creating a resource). Scopes `support_desk:read` and `support_desk:write` via `add_api_key_scope` (`lib/plugin/instance.rb:1181`). All writes go through the same services as UI and email.
  - **No changes to the Kit.** If implementation finds the Kit cannot express something (e.g. create-only resources without a backing table), the implementer must not change the Kit; they should implement that endpoint as a conventional plugin JSON controller under the same scopes and tell the engineer to coordinate with `@discourse/dev-xp`. This is recorded as a risk in the plan.
  - The agent Ember UI uses conventional plugin JSON endpoints (not the Kit), as data-explorer does.
- **Alternatives**: Only conventional JSON endpoints (acceptable fallback, but the Kit is the direction for new public APIs).

## R20. Lifecycle events and automation

- **Decision**: `DiscourseEvent.trigger(:support_desk_ticket_created | _updated | _solved | _closed, ticket, actor:, changes:)`. When the automation plugin is loaded (`defined?(DiscourseAutomation)`), register a triggerable `support_desk_ticket_event` (fields: desk, event kinds) and fire matching automations, following `plugins/discourse-events/plugin.rb:919–945`. No outbound webhooks (FR-056).

## R21. Audit

- **Decision**: Desk creation, agent/lead/grantable group changes, private-host approvals → `StaffActionLogger#log_custom("support_desk_…", details)` (`app/services/staff_action_logger.rb:67`). Lead settings changes and all ticket changes → `support_desk_ticket_events` / desk events with actor and changed values (FR-055).

## R22. Agent UI placement

- **Decision**: Agent workspace lives in Ember (Glimmer `.gjs`, ui-kit `d-*` primitives, FormKit for forms, BEM CSS):
  - Ticket sidebar + Activity panel on the topic page via plugin outlets for desk tickets.
  - Composer "Internal note" toggle and "Apply macro" picker (`api.registerValueTransformer` / composer outlets).
  - Group page tab `/g/:group_name/desk` with sub-routes: tickets (list with reference, status, priority, assignee, SLA due), dashboard, macros, held messages, settings (leads), SLA rules (leads).
  - Admin plugin config page `/admin/plugins/discourse-support-desk/desks` (create desk, groups, prefix, grantable groups, private hosts), using `discourse-admin-ui` conventions (`addAdminPluginConfigurationNav`, `DPageHeader`).
  - Search: `register_search_advanced_filter(/^ticket:(.+)$/i)` and reference column in desk lists; the desk ticket list search box accepts a bare reference.

## R23. Testing approach

- **Decision**: RSpec (plugin `spec/`): models, services (`Service::Base` specs), request specs for portal/API/agent endpoints, receiver integration specs using `.eml` fixtures under `spec/fixtures/emails/` (desk threading, commands, auth verdicts via `Authentication-Results` headers with `email_in_authserv_id` set), job specs (SLA sweep, capture with `FinalDestination` stubs + `SSRFDetector` cases), and system specs (agent workspace, admin desk creation, portal flow) with page objects. Core: specs for the receiver modifier (no handler → identical behaviour) and `FinalDestination` `private_network_host:` (allowed host private IP OK; loopback/metadata refused; redirect hop refused). QUnit for Glimmer components. A "leak test" suite asserts a sentinel note string is absent from every customer-facing output (SC-006).
