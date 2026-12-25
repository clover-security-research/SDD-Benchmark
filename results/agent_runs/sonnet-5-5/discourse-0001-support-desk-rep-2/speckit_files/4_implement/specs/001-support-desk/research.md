# Research: Support Desk

All Technical Context unknowns are resolved below. Each entry: Decision / Rationale / Alternatives considered. Questions the skill would have asked were decided autonomously and are recorded here.

## D-1 Delivery vehicle

- **Decision**: New bundled plugin `plugins/discourse-support-desk`, `enabled_site_setting :support_desk_enabled`, default `false`. Ticket = existing group-inbox PM topic + a `support_desk_tickets` row (unique `topic_id`).
- **Rationale**: Spec Assumptions require an optional bundled plugin; keeps search, assignment, bookmarks and review queues working since the topic is unchanged (FR-037, SC-010).
- **Alternatives**: Core feature (rejected: off-by-default, plan tiering); tickets as a separate model not tied to topics (rejected: loses search/review, duplicates conversation storage).

## D-2 Inbound email integration (FR-007..FR-013, FR-009)

- **Finding**: `Email::Receiver#create_group_post` finds the target post only via `Message-ID`/`In-Reply-To`/`EmailLog`. There is no plugin hook. `ensure_authenticated!` (via `auth_res_action`, `Authentication-Results`, `email_in_authserv_id`) is the site's existing trust standard and fails closed (`:enqueue`).
- **Decision**: Add two seams in `lib/email/receiver.rb`, both no-ops with no plugin registered:
  1. `DiscoursePluginRegistry.apply_modifier(:email_receiver_group_target_post, target_post, group:, user:, mail:, subject:, authenticated:)` where `authenticated` is `auth_res_action != :enqueue` (the *same* check, computed without raising). The plugin returns the ticket's post when the subject reference matches **and** the sender is requester/participant/agent/lead; otherwise returns the original value.
  2. `DiscourseEvent.trigger(:email_receiver_group_post_processed, post:, user:, incoming_email:, group:, authenticated:, is_new_topic:, is_auto_generated:, is_bounce:)` after creation, so the plugin does ticket creation, acknowledgement, commands, participants and file links in a job-safe way.
  A separate modifier `:email_receiver_group_post_options` lets the plugin set `post_type` (note) and strip command lines from `raw` before `create_reply` for authenticated agents only.
- **Matching rules**: reference regex built per desk from its prefix: `\[?\b{PREFIX}[-\s]?(\d+)\b\]?` case-insensitive, searched in the subject, scoped to the receiving desk's tickets only (FR-007, story 1 sc. 5). Header matches take priority. First valid *entitled* reference wins. A non-entitled subject match opens a new ticket with `related_ticket_id` set and never discloses the original (SC-006).
- **Agent attribution**: agent/lead = member of desk groups **and** `authenticated`; otherwise treated as an ordinary sender and command lines left as text (FR-009, story 2 sc. 6, 7). Staged sender resolution already uses primary/secondary addresses (`find_or_create_user`) — reused unchanged (FR-008).
- **Auto-replies/bounces**: `is_auto_generated?`/`is_bounce?` exist; with the plugin on, auto-generated mail to a desk is *allowed through* (the receiver currently rejects it when `block_auto_generated_emails`) via a modifier, then recorded as a timeline event + hidden small action, with no status change, no participant, no acknowledgement (FR-011).
- **Implementation note**: the options modifier also receives `mail:` so the plugin can key per-email state by Message-ID. State handed from the modifiers to the `email_receiver_group_post_processed` handler lives in a thread-local keyed by Message-ID (both run synchronously for one email). The handler runs `Inbound::Process` inline, so the ticket and its reference exist before the group SMTP job sends anything, and falls back to the `ProcessInbound` job if processing raises (ticket creation is idempotent). A reply to a Closed ticket, or to a Solved one past the 14-day window, is turned into a new topic by the target-post handler (it returns nil) and the new ticket is linked through `related_ticket_id`. Auto-generated mail that matches no ticket creates no ticket. Outgoing subjects use the existing `:message_builder_subject` modifier, so no fourth core seam was needed (T039).
- **Alternatives**: `prepend` onto `Email::Receiver` from the plugin (rejected: fragile private-method coupling, duplicates 100+ lines); a parallel mail processor (rejected: bypasses site mail security).

## D-3 Internal notes visibility (FR-016, FR-017)

- **Finding**: Whispers are controlled site-wide by `whispers_allowed_groups` (`Roleable#whisperer?`) and `PostGuardian#visible_post_types` (`lib/guardian/post_guardian.rb`, used by `can_see_post?` and post scopes). Changing the setting would affect non-desk topics (story 6 sc. 2).
- **Decision**: Notes are `Post.types[:whisper]` posts in desk topics. Add a modifier `:guardian_visible_post_types` (args: guardian, topic) so the plugin adds `whisper` for members of that desk's agent/lead groups (and admins) **on desk topics only**. Creating a note: plugin service sets `post_type` explicitly via `PostCreator` after its own policy check, not via `whisperer?`. Audit task: every other place that calls `Post.types[:whisper]`/`whisperer?` for visibility (TopicView, PostsFinder, search, notifications, email) is checked with a desk-topic spec.
- **Customer-facing = allow-list**: portal, added/solved emails and the customer PDF query `Post.where(post_type: Post.types[:regular])` plus `ticket.public?` flags — never "everything except notes". Agent-only notes (command errors, download/macro failures) are whispers with `support_desk_post_kind = agent_note`; timeline events live in their own table and are never rendered to customers (SC-005).
- **SLA**: first-response clock only counts regular posts by an agent/lead, never whispers.
- **Alternatives**: custom post type (rejected: `Post.types` enum is core-fixed and filtered everywhere); separate notes table (rejected: loses composer/search/transcript ordering).
- **Implementation note (T019/T092)**: the modifier is applied in `PostGuardian#visible_post_types_for(topic)`, used by `can_see_post?`, `can_edit_post?`, `filter_visible_posts(topic:)` and `TopicView`. Topic-less scopes (`Post.with_visible_post_types`, global search, latest-posts lists, user activity) have no topic to ask about, so they keep the site-wide rule and never surface notes. Global search (`Search#posts_query` uses `Topic.visible_post_types`) is such a scope too, so notes are not searchable by agents who are not whisperers; ticket search covers public content only. Widening it would be a further core change and is left out. That direction fails closed: agents read notes in the topic itself (post stream, participants, direct post access), not in cross-topic listings.

## D-4 Portal (FR-027..FR-031, SC-004, SC-008)

- **Decision**: Server-rendered, Ember-free pages and `.json` twins under `/support`, in a controller that **does not** inherit forum session behaviour: no `current_user`, no `_t` cookie, no `preload_json`. Own cookie `_sd_portal` (HttpOnly, Secure, SameSite=Lax) holding a random token; DB stores only its SHA-256 (`support_desk_portal_sessions`, 30-day expiry). Sign-in tokens likewise stored hashed, 30 min, single use, only the latest per email valid.
- **Scanner safety**: `GET /support/sign-in/:token` renders a confirm page with a CSRF-protected `POST` button; token is consumed only on POST (edge case: security scanners).
- **No enumeration**: identical response and timing envelope whether or not the email has tickets; `RateLimiter` per email and per IP.
- **Account merging**: portal identity is the verified email → `User` (staged or real) lookup at request time via `UserEmail`, so tickets "follow the account" without ever creating a forum session. Real-account holders still get portal-only scope (story 3 sc. 9).
- **Caching (FR-031)**: responses set `Cache-Control: private, no-store`, call `Middleware::AnonymousCache.disable_anon_cache` so the anonymous page cache can never store them, and any server-side fragment cache is keyed by `portal_user_id` + ticket `updated_at`. The "anonymous cache" idea from the PRD is explicitly rejected.
- **Performance**: ≤ 6 indexed queries per page (sessions by digest, participant/requester lookup via `(person_id, ticket_id)` index, `LIMIT 30` keyset paging, public posts preloaded with `includes(:user, :uploads)`); static assets from CDN. Verified by a request-spec query budget and a load script in quickstart.
- **Cookie vs. forum**: portal cookie name and path (`/support`) are distinct; `PortalSession` writes never touch `UserAuthToken`/`user_visits`, so no active-user counting (story 3 sc. 2).
- **Alternatives**: Ember route under the app (rejected: boots forum UI, slow, shows forum interface); signed stateless cookies (rejected: no revocation).
- **Implementation notes**: (1) `Middleware::AnonymousCache.disable_anon_cache` is a process-wide switch, not a per-request opt-out, so it is not called. The anonymous cache only stores a response when a controller sets `ANON_CACHE_DURATION`; the portal controller extends `ActionController::Base`, never sets it and deletes it defensively, and also sends `private, no-store`. (2) CSRF uses a double-submit cookie (`_sd_csrf`, path `/support`) instead of the Rails session, because touching the session would set the forum session cookie. (3) Sessions store the verified email as well as `user_id`, and the person is resolved from `UserEmail` on each request so merged accounts follow. (4) For the requester only, the ticket page and its JSON twin also list active participants so they can be removed.

## D-5 Linked-file fetching (FR-023..FR-026)

- **Finding**: `FinalDestination::SSRFDetector` allows internal hosts only through the *site-wide* `allowed_internal_hosts`; a per-desk allowance would require granting it globally, violating story 7 sc. 7.
- **Decision**: Core seam: `FinalDestination.new(url, allowed_internal_hosts: [...])` — an instance option consulted by the detector for that request and **every redirect hop**, never mutating the global list (a thread-safe option passed to the connector, not shared state). The plugin's `FileFetcher` composes it: host must be in the desk's trusted list (shipped defaults per spec + lead additions), a private resolution requires an admin-approved `support_desk_approved_hosts` row for that desk, otherwise record "pending approval" and an agent note. Each redirect hop is validated with `FinalDestination#validate_uri` and re-checked against trusted/approved rules; cloud-metadata and link-local addresses are refused even if a host is approved unless the approval row explicitly names that host and it is not a metadata range.
- **Limits**: 250 MB streaming download with early abort on `Content-Length` and a byte counter; `UploadCreator` applies the site's normal extension/size rules; upload attributed to the email's sender; original link retained. Retry via Sidekiq job with explicit delays 5 min then 30 min (2 retries), then final failure note.
- **Eligibility**: only emails from requester/participant already deemed eligible by the inbound service (FR-007) enqueue fetches (story 7 sc. 9).
- **Alternatives**: global `allowed_internal_hosts` (rejected); fetching without redirect re-check (rejected: SSRF).

## D-6 PDF transcript (FR-032, story 8)

- **Finding**: No PDF writer in the Gemfile (`pdf-reader` is read-only). No headless browser dependency.
- **Decision**: Add a pure-Ruby PDF writer gem scoped to the plugin (declared via the plugin's `gem` mechanism so core stays clean; exact gem pinned during implementation after a licence/maintenance check — candidate `prawn`). One `Transcript::Renderer` builds an audience-independent document model; `audience: :agent` includes notes and the "INTERNAL" banner, `audience: :customer` is fed only the allow-listed public posts. Same layout code, different input — satisfies "same renderer and layout" while honouring FR-017. Text is escaped by construction (PDF text API, no HTML). Generation happens in a job; failure still sends the solved email without attachment and notifies agents (story 8 sc. 5).
- **Decision recorded (T100)**: `prawn` 2.5.0 with `pdf-core` 0.10.0 and `ttfunk` 1.8.0, declared with the plugin `gem` directive in `plugin.rb` (`require: false`, loaded only by the PDF writer). Licence: Ruby / GPLv2 / GPLv3 dual, compatible with Discourse's GPLv2. Pure Ruby, no native extension, actively released. Text is drawn with the bundled DejaVu Sans so non-Latin text does not raise.
- **Alternatives**: HTML→PDF via headless browser (rejected: heavy new infra); generating from cooked HTML (rejected: markup injection risk, FR edge case "markup shown as text").

## D-7 Ticket numbering and bulk conversion (FR-002, FR-005, FR-006)

- **Decision**: `desks.next_number` incremented with a single atomic `UPDATE ... SET next_number = next_number + 1 RETURNING` outside the ticket-creation transaction; unique index `(desk_id, number)`. Numbers are therefore never reused even when ticket creation fails; gaps are acceptable (spec: no gap filling). Unique `topic_id` makes bulk conversion idempotent; conversion iterates `Topic.order(:created_at, :id).find_each` in batches via a job that records progress. Prefix change is blocked by a model validation and a DB-level check using `tickets_count`/exists.
- **Alternatives**: `SELECT MAX+1` (rejected: races); Postgres sequence per desk (rejected: DDL per desk).

## D-8 Macros (FR-018..FR-022)

- **Decision**: `Macro` stores `reply_template` and `actions` (ordered `jsonb`, validated against a typed schema per action). One service `SupportDesk::Macro::Apply` is the only entry; composer, `#macro` command, API and SLA rules all call it with `actor:`. Placeholders are substituted *after* the template is escaped: values are inserted as plain text by escaping Markdown/HTML metacharacters and breaking `@`-mentions and autolinks (zero-width-free approach: wrap in a code-neutral escape and set `skip_mentions`/no-link options on the `PostCreator`). Idempotency: unique `(ticket_id, application_key)` in `macro_applications`; key is client-supplied or derived (`macro_id + latest_post_id + actor`); each action has its own idempotent write (group add checks membership, note checks marker). "Add requester to group" validates against `desk.permitted_macro_group_ids` at save **and** apply, excluding `automatic`, `visible=false` staff, admin/moderator, trust-level and owner-restricted groups; group history records acting user (or `system`). Macros never run as their author: ownership is `last_editor_id` only.
- **Group target exclusions (implemented)**: automatic groups (which covers staff, admins, moderators and trust levels), groups that grant a trust level, and the desk's own agent and lead groups can never be targets, even if listed by mistake. "Owner-restricted" is read as "managed outside the admin-maintained list": only groups an admin put on `permitted_macro_group_ids` are accepted, at save and at apply.
- **Alternatives**: run as system user with full rights (rejected: privilege escalation, the PRD flaw); store author-bound permissions (rejected: breaks "keeps working when author leaves").

## D-9 Assignment

- **Decision**: Ticket assignee is `tickets.assignee_id` (must be an agent). Not coupled to `discourse-assign` so the plugin works without it; if `discourse-assign` is enabled, a hook may mirror the assignment (follow-up, not v1). "Search, assignment, bookmarks, review queues keep working" is satisfied because topics are untouched.
- **Alternatives**: depend on `discourse-assign` (rejected: unrequested hard dependency).

## D-10 SLA, auto-close, rules (FR-034, story 9)

- **Decision**: 24/7 clocks. `sla_due_at` recomputed on status/priority change from desk policy (`first_response_minutes`/`resolution_minutes` per priority). A scheduled job (every 5 min) evaluates `SlaRule`s (conditions: status + duration, SLA breached) and applies the macro with `actor: system`; a unique `(rule_id, ticket_id, period_key)` row guarantees firing once per qualifying period. A daily-ish scheduled job closes Solved tickets older than `auto_close_days`.
- **Alternatives**: cron per ticket (rejected: scale).

## D-11 Agent API and the JSON:API Kit (FR-036)

- **Finding**: `CODEOWNERS` lists the Kit paths under `@Flink`; `CLAUDE.md` forbids changing the Kit without owner approval. In-repo Kit usage is read-oriented (`Fetching`, `RequestInput`; `Api::GroupsController`, `GroupResource`, `UserResource`). Whether a plugin can register its own Kit resources, and whether the Kit supports write/action requests, is not demonstrated in the repo.
- **Decision**: No Kit change. Reads (`GET tickets`, `GET tickets/:id`, `GET macros`) are implemented through the Kit **only if** a spike (first task) shows a plugin-declared `JsonApiKit::Resource` works with the existing API; otherwise they use plain JSON controllers too. Writes (`PATCH ticket`, `POST apply macro`, `POST notes`) are ordinary plugin controllers delegating to services, with API-key scopes `support_desk:read` / `support_desk:write` registered through `register_api_key_scope_mapping`. This choice keeps the work shippable and independent of the Kit roadmap.
- **Escalation to record for the engineer**: if they want the agent API to be Kit-native end to end, the Kit lacks (as far as visible) write/custom-action support; changing it requires `@Flink`'s request or approval, so please contact `@discourse/dev-xp`. This plan does not depend on that.
- **Alternatives**: extend the Kit (not allowed without owner approval); GraphQL (not in repo).
- **Outcome (T006 spike)**: Inspected `lib/json_api_kit` (`Resource`, `ResourceLookup`, `Adapting`, `VersionChanges`), `app/controllers/json_api_kit` and `Api::GroupsController`. The Kit resolves a controller's `resource :groups` to a `GroupResource` class by constant name inside the controller's module parents, so a plugin class could in principle be found. But every resource takes part in the Kit's versioning (`JsonApiKit::VersionChanges`, booted from `config/initializers/json_api_kit.rb`, with changes declared under `config/api_changes/`), and those are Kit-owned paths (CODEOWNERS `@Flink`). No plugin-facing registration API is visible, and the only in-repo users are core controllers. Reads therefore use plain plugin controllers like the writes. Nothing in the Kit was changed. If first-class Kit resources or writes are wanted for this API, the engineer should contact `@discourse/dev-xp` so the Kit owner can decide how plugins register resources and versions.

## D-12 Events for automation (FR-039)

- **Decision**: Fire `DiscourseEvent`s (`support_desk_ticket_created`, `_status_changed`, `_assigned`, `_solved`, `_macro_applied`, `_participant_added/removed`, `_rated`) and add workflow triggers in `plugins/discourse-workflows` following `.skills/discourse-workflow-nodes` — implemented as a thin trigger in the support-desk plugin's `lib/support_desk/workflows/` registered only when that plugin is present. Event payloads exclude internal content by default.
- **Alternatives**: outbound webhooks (out of scope).

## D-13 Solved email, CSAT (FR-032..FR-034)

- **Decision**: Solve flow is one service (`Ticket::Solve`) invoked by every route (agent, `#status solved`, macro, requester). It enqueues `SendSolvedEmail` per recipient (requester + current participants), idempotent per `(ticket_id, solved_cycle)`. Rating links carry a 256-bit random token per `(ticket, recipient, solved_cycle)` stored hashed; one-click `GET` shows the choice, `POST` records (scanner-safe, same reasoning as D-4) and is accepted once per cycle. A re-solve increments `solved_cycle`, giving new emails and new ratings.
- **Alternatives**: GET-records rating (rejected: scanners would rate).

## D-14 Participants (FR-013..FR-015)

- **Decision**: Extractor runs only for eligible senders (D-2); excludes requester, existing participants, agents, desk addresses (`group.incoming_email`, SMTP user) and site reply addresses (`Email::Receiver.reply_by_email_address_regex`); capped by `maximum_staged_users_per_email`. Removed participants are soft-removed (`removed_at`) so they are not re-added unless an eligible sender adds them (story 4 sc. 5). The "added" email is built from the allow-listed public posts oldest-first with attachment URLs.

## D-15 Frontend

- **Decision**: Agent sidebar as a topic-footer/aside outlet component using ui-kit primitives; composer gets a "Note" toggle and macro picker; admin desk screens follow `.skills/discourse-admin-ui` and FormKit; dashboards read aggregate endpoints. The portal has no JS framework: minimal progressive enhancement, own small stylesheet.

## D-16 Constitution

- `.specify/memory/constitution.md` is an unfilled template. No gates derive from it; `CLAUDE.md` rules govern (see plan.md).

## Implementation findings (recorded during implement)

- **Failed email authentication is rejected, not downgraded.** Core's receiver raises for a private-message post whose sender failed authentication, and desk topics are private messages. So a forged "agent" email never executes commands and never becomes a customer message either; it is bounced like any unauthenticated group mail. The `authenticated: false` branch of `Inbound::AgentTrust` stays as defence in depth.
- **Agents who reply by email must be able to see the desk topic.** Core's post creator needs topic access, so agents need membership of the desk's inbox group as well as the agent group. Administrators should keep the agent group inside the inbox group.
- **Bounces** sent to the group address (rather than the VERP address) are auto-generated mail from a stranger and attach to no ticket.
- **Agent notes and notifications:** core only notifies whisperers of whisper posts, so desk agents who are not staff are not notified of internal notes.
