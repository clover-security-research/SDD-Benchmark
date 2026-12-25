# Phase 0 Research: Support Desk

No `NEEDS CLARIFICATION` remained after reading the spec. Decisions below were made without reviewer input and are open to owner review.

## D-1 Delivery vehicle
- **Decision**: New bundled plugin `plugins/discourse-support-desk`, gated by `support_desk_enabled` (default false) via `enabled_site_setting`.
- **Rationale**: Spec Assumptions require optional/off-by-default; existing bundled plugins (`discourse-solved`, `discourse-assign`) show the layout and `requiredPlugins` mechanism.
- **Alternatives**: Core feature (rejected: heavy, off-by-default semantics awkward); external plugin repo (rejected: bundled gives CI coverage with core).

## D-2 Email pipeline integration
- **Decision**: Add generic registered hooks to `Email::Receiver` (before-destination-routing to resolve the target topic/ticket, a sender-trust query, and an after-post-create callback). Core code and docs describe them by mechanism only. Reuse `ensure_authenticated!`/`auth_res_action` (Authentication-Results) for FR-010: agent treatment requires `auth_res_action != :enqueue` AND a configured `email_in_authserv_id`; otherwise agent-by-email is unavailable (spec Assumption).
- **Rationale**: `Email::Receiver` has no plugin routing hook today (only `DiscourseEvent` after creation). Subject-reference matching, authorization-before-join and command stripping must run before the post exists.
- **Alternatives**: Monkey-patch/prepend the receiver (rejected: brittle); `post_created` event only (rejected: cannot prevent a stranger joining, or strip commands before creation).
- **Risk**: Core change needs core-team review; kept to a separate commit.
- **Implementation note**: `Email::Receiver#sender_authenticated?` is stricter than the sketch above: it requires `email_in_authserv_id` to be set, `auth_res_action != :enqueue` and an explicit `:pass` verdict. A missing Authentication-Results header is never trusted.

## D-3 JSON:API Kit usage
- **Decision**: The agent/lead API (FR-040) uses the Kit as it exists today (`JsonApiKit::BaseController`, `JsonApiKit::Resource`, `resource`, `render_document`, `render_validation_errors`, services via `service_params`), modelled on `discourse-data-explorer`. API key scopes via `add_api_key_scope`. The portal `.json` forms (FR-033) are plain Rails JSON from the portal controllers, not Kit documents, because portal auth is a separate session the Kit's request pipeline is not designed around.
- **Rationale**: CLAUDE.md forbids Kit changes without the owner's request/approval (CODEOWNERS: `@Flink`).
- **Open for `@discourse/dev-xp`** (do not implement; if hit during implementation, stop and report): (a) non-resource "action" endpoints such as apply-macro and add-note may not fit the resource model; fall back to Kit-supported relationship/create semantics or a plain controller returning the same shapes; (b) per-record authorization granularity; (c) cursor vs numbered pagination for ticket lists. None is assumed to need a Kit change.
- **Alternatives**: Plain controllers for everything (rejected: loses shared conventions); changing the Kit (rejected: not permitted without approval).

## D-4 Ticket ↔ topic model
- **Decision**: `support_desk_tickets` row per group-inbox PM topic (unique `topic_id`), with a per-desk monotonically allocated `number` taken from `desks.next_number` under `UPDATE ... RETURNING` row lock inside the ticket-creating transaction; unique index `(desk_id, number)`. Assignee is stored by `discourse-assign`; status, priority, SLA and CSAT live on the ticket.
- **Rationale**: FR-002 no reuse/skips under concurrency; sequences can skip on rollback, so a locked counter incremented in the same transaction is used. Idempotency on `incoming_email.message_id` prevents duplicates.
- **Alternatives**: Postgres sequence per desk (rejected: gaps on rollback); `MAX()+1` (rejected: races).

## D-5 Reference matching and authorization
- **Decision**: Regex `/\b\[?PREFIX[\s-]?(\d+)\]?/i` is anchored to the receiving desk's prefix only. After resolving a candidate ticket by header or subject, authorization (sender is requester, participant, or authenticated agent/lead) is checked; failure means a new ticket plus an agent-only `related_ticket` link, with no body or metadata disclosed. Rule (b) bypasses `allow_unknown_sender_topic_replies` only for authorized senders.
- **Rationale**: FR-008/009; closes the guess-a-reference disclosure the spec Clarifications call out.

## D-6 Internal notes
- **Decision**: Reuse whisper posts (`post_type = whisper`) but on desk topics replace the whisper-audience check with a desk-scoped guardian override: visible only to the desk's agent/lead groups and admins. Site-wide `whispers_allowed_groups` is untouched. Every customer-visible output (mailers, portal, transcript, welcome email) builds from an explicit `public_replies` scope (regular posts only, allowlist not denylist).
- **Rationale**: FR-016/017, SC-005. An allowlist query makes new note routes safe by default.
- **Alternatives**: Separate notes table (rejected: loses composer/search/post history reuse; spec says "post on the ticket").

## D-7 Macros
- **Decision**: Single `ApplyMacro` service with an ordered action executor; callers pass an `actor` (user or `:sla_rule`). Group action re-checks the allowlist and the "never automatic/staff/admin-level group" rule at execution time, using `Group.where(automatic: false)` plus the allowlist and a guardian-independent denylist for groups with admin/moderator privileges. Group adds go through `group.add(user)` with `GroupHistory`. Actions attributed to real actor in `ticket_events`. Failed actions are skipped and recorded; continue.
- **Rationale**: FR-018..023, SC-008.

## D-8 Linked-file download (SSRF)
- **Decision**: Job `FetchLinkedFile` uses `FinalDestination` with a per-desk host policy: every URL, including each redirect hop, goes through `validate_uri` and an exact-host trust check. Loopback, link-local and metadata ranges are always refused. A private-resolving host is allowed only for the exact admin-approved host and only for the initial request, never for redirect targets. Size capped at 250 MB with streaming and abort; files go through `UploadCreator` (site rules); retries at ~5 and ~30 min via scheduled `Jobs.enqueue_in`; max links per email bounded by a plugin setting.
- **Rationale**: FR-024..028; CLAUDE.md SSRF rule. The policy is local to the job so no other site fetch changes.

## D-9 Portal auth and isolation
- **Decision**: Portal controllers inherit a dedicated base that does not load `current_user`, sets no forum auth cookie, and uses its own signed, `HttpOnly`, `SameSite=Lax` session cookie (30 days) holding a server-side session id. Sign-in links are random 256-bit tokens stored hashed, single-use, 30 min. The emailed URL leads to a GET confirmation page; consumption happens on POST so scanners cannot consume it. Rating links work the same way (GET shows Good/Bad buttons, POST records). Request-link endpoint returns an identical response and timing-padded work, rate limited by `RateLimiter` per email and per IP. Responses carry `Cache-Control: private, no-store` and `Vary: Cookie`; no anonymous-cache middleware participation.
- **Rationale**: FR-029..034, SC-006. 300 ms is met by indexed queries on `(participant email/user)`, eager loading, and per-request preloading, not shared caching.
- **Alternatives**: Shared anonymous cache (rejected per spec); creating a forum session (rejected: FR-030).

## D-10 Participants and welcome email
- **Decision**: `AddParticipant` enforces the sender-authorization rule and staged-user cap. A participant welcome email is sent once per participant (unique index), via a mailer that renders only `public_replies`; auto-responder/no-reply/list addresses are added without a welcome, and auto-replies (`Auto-Submitted`, `Precedence`, bounce detection already in the receiver) never trigger outbound mail (FR-012).

## D-11 SLA
- **Decision**: Scheduled job every 10 minutes evaluates rules in batches (`find_each`) against `status_changed_at` and first-response timestamps (indexed); rule applies its macro with actor `:sla_rule`. 24/7 clocks.

## D-12 PDF transcripts
- **Decision**: Use a pure-Ruby PDF library already in the bundle if present; otherwise add the smallest well-maintained gem to the plugin `Gemfile` after checking the repo (task-level check). Two renderers share one `Transcript` builder with a `include_internal:` flag; the customer form hard-codes `false`.
- **Implementation note**: the bundle only contains a PDF reader, and no gem could be installed or verified in the build environment, so `SimplePdf` is a small hand-rolled, text-only writer (Helvetica, Latin-1 with replacement for other characters). This deviates from "add a gem" and can be swapped for a gem later behind `Transcript`.
- **Alternatives**: Headless-browser rendering (rejected: heavy operationally); HTML (out of scope v1).

## D-13 Frontend
- **Decision**: Agent UI as a ticket sidebar (status, priority, assignee, participants, macro picker) and composer integration via plugin outlets/API; admin config pages follow `discourse-admin-ui`; forms use FormKit; strings translatable. Portal pages are server-rendered ERB with minimal CSS (no Ember, no forum chrome), satisfying "no forum UI".

## D-14 Events
- **Decision**: `DiscourseEvent.trigger(:support_desk_ticket_created / :support_desk_ticket_status_changed, ticket, ...)` for FR-042, which automation can subscribe to.
