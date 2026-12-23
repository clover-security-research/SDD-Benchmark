# Support Desk Research

## Repository Findings

- Inbound email is processed by `Email::Processor` and `Email::Receiver` (`lib/email/processor.rb`, `lib/email/receiver.rb`) and queued through `Jobs::ProcessEmail` (`app/jobs/regular/process_email.rb`). `Email::Receiver` deduplicates by message ID, stages unknown senders, resolves reply headers, and routes group inbox messages. Group inbox conversations are private-message Topics with Posts. `IncomingEmail` records preserve inbound message linkage (`app/models/incoming_email.rb`).
- Outbound threading uses `Email::MessageIdService` and `Email::Sender` (`lib/email/message_id_service.rb`, `lib/email/sender.rb`). Existing group inbox replies use up to five `In-Reply-To`/`References` message IDs and apply unknown-sender restrictions in the receiver.
- Existing conversation conversion is handled by `TopicConverter` (`app/models/topic_converter.rb`). Existing records should be converted explicitly in creation order, with reference allocation in a transaction; other group topics should remain unchanged.
- Existing email-login credentials are not suitable for the customer portal. `EmailToken` confirmation can activate/update a forum user (`app/models/email_token.rb`), and forum email login establishes a regular session (`app/controllers/session_controller.rb`). User email-login request handling demonstrates generic responses and rate limiting (`app/controllers/users_controller.rb`).
- Discourse's API key authentication resolves a user identity and active key in `lib/auth/default_current_user_provider.rb`; key scopes are represented by `app/models/api_key_scope.rb`. Guardian and controller authorization conventions are in `lib/guardian.rb` and `app/controllers/application_controller.rb`.
- Sidekiq jobs are used for email, retries, and regular scheduled work (`app/jobs/regular/process_email.rb`, `app/jobs/scheduled/topic_timer_enqueuer.rb`). `TopicTimer` and `Jobs::CloseTopic` illustrate persisted timing and rechecking state before acting (`app/models/topic_timer.rb`, `app/jobs/regular/close_topic.rb`).
- `FileHelper` uses FinalDestination-aware URL retrieval (`lib/file_helper.rb`); `HotlinkedMediaDownloader` and `Jobs::PullHotlinkedImages` show async conversion into Upload records (`lib/hotlinked_media_downloader.rb`, `app/jobs/regular/pull_hotlinked_images.rb`). Trusted-host checks must also be applied to redirects because the initial URL may redirect to a different host.
- Staff history is available through `UserHistory` and `StaffActionLogger` (`app/models/user_history.rb`, `app/services/staff_action_logger.rb`). Desk events need desk-specific structured data and lead-level visibility, so a Support Desk event table is a clearer fit than overloading general user history.
- Core reports are implemented as `Reports::*` modules and admin endpoints (`app/models/concerns/reports/`, `app/controllers/admin/reports_controller.rb`), but the desk also authorizes leads. Use desk-scoped report services and controllers unless the existing report abstraction can correctly enforce lead access.
- No PDF generation gem was found in `Gemfile` or `Gemfile.lock`. A core-approved PDF dependency is needed for transcript attachments; this plan selects Prawn for server-side transcript rendering, subject to normal dependency review during implementation.
- `.specify/memory/constitution.md` remains an unfilled template. This plan uses explicit repository instructions in `AGENTS.md` as its implementation gates.

## Decisions

### 1. Keep public conversations in Topics and Posts; keep ticket metadata separate

**Decision**: Add `SupportDesk::Desk` and `SupportDesk::Ticket` records. Each ticket maps to exactly one existing or newly created Topic; public replies remain Posts. Store internal notes in a dedicated `SupportDesk::InternalNote` table.

**Rationale**: This reuses email parsing, staged-user support, message-ID tracking, post attachments, notifications, and group inbox conversion. Ticket status, SLA, references, participant revocation, and audit state do not fit in the existing group-inbox flag alone. A separate note table keeps staff-only content out of ordinary post notification and portal serialization paths.

**Alternatives considered**: Store the full ticket conversation in new message tables, which duplicates established Topic/Post and attachment behavior; model internal notes as special Posts, which risks exposing them through existing post serializers, notifications, search, and customer email.

### 2. Extend inbound processing at the desk routing boundary

**Decision**: In `Email::Receiver`'s destination flow, preserve existing thread-header matching as the first match. For a configured desk, then try a case-insensitive ticket reference for that desk before creating a new ticket. The subject fallback is desk-scoped, ignores malformed/unknown references, and bypasses only the group's unknown-sender reply restriction for that valid reference. Preserve `IncomingEmail` message-ID deduplication and existing behavior for non-desk group inboxes.

**Rationale**: This follows the spec's precedence while minimizing changes to regular Discourse email behavior. A valid subject reference must recover replies that have lost normal threading headers.

**Alternatives considered**: Change global group inbox reply matching, which could alter non-desk behavior; rely on message headers alone, which fails the stated lost-header scenario.

### 3. Allocate stable references with a per-desk counter

**Decision**: Store `next_reference_sequence` on the desk and allocate under a row lock/transaction. Enforce a unique `(desk_id, reference_sequence)` index and never decrement or reuse the counter. Convert existing group conversations ordered by `created_at, id`. Freeze the prefix once a desk has its first ticket.

**Rationale**: A DB-backed counter provides consistent references under concurrent inbound mail and conversions, including after ticket deletion or archival.

**Alternatives considered**: Derive references from Topic IDs, which are not sequential per desk; use an in-process counter, which is unsafe across workers.

### 4. Give portal customers a separate identity and session

**Decision**: Create purpose-built one-time portal credentials storing a token hash, normalized email, desk binding, expiry, and consumed time. Use a 30-minute expiry, constant response for all sign-in emails, and rate limits by source IP and normalized email. Validate a link on GET without consuming it; require an explicit POST to redeem it and establish a separate secure, HTTP-only portal session cookie. Do not call forum login methods or set `current_user`. Resolve access from the portal email and current requester/participant membership on every ticket request.

**Rationale**: Existing email-token redemption can activate forum accounts and establish forum sessions, contrary to the portal requirement. The GET/POST split reduces accidental consumption by email link scanners. Rechecking membership means a removed participant loses ticket access even while a portal session remains active.

**Alternatives considered**: Reuse `EmailToken` and `SessionController`, which creates forum identity/session side effects; treat a signed URL as a persistent credential, which increases exposure if forwarded or logged.

### 5. Use existing user-scoped API-key identity for integrations

**Decision**: Integrations authenticate as an individual agent or lead using Discourse's existing user API-key mechanism and new Support Desk read/write scopes. Resolve the actor from the credential and route all operations through the same ticket services used by the interface, email commands, and SLA rules.

**Rationale**: The spec requires the same agent/lead permissions and actor attribution across channels. User identity allows group membership and actor audit checks to remain consistent.

**Alternatives considered**: An unrestricted site API key or a shared desk service identity, which would weaken per-agent authorization and attribution.

### 6. Store domain events and run timed work idempotently

**Decision**: Record immutable `TicketEvent` rows with actor, event type, target, timestamp, and structured change details. Run SLA evaluation and closure as scheduled/batched Sidekiq work, rechecking conditions under a lock before applying a macro or transition. Record a unique evaluation/action key to prevent duplicate effects.

**Rationale**: Existing user history does not naturally model desk configuration and ticket-specific events. Persisted events support audit and reporting; rechecking protects against retries and concurrent updates.

**Alternatives considered**: Use only logs, which are not queryable audit records; reuse UserHistory, which is staff-centric and has different visibility and event semantics.

### 7. Retrieve linked files asynchronously with redirect-aware host validation

**Decision**: Queue each eligible linked-file retrieval after recording the inbound email. Check the source host against the desk's trusted-host list and validate every redirect host against that list while using FinalDestination for URL/IP/TLS protections. Stream to a bounded temporary file, stop over 250 MB, create a regular Upload on success, and retry at 5 and 30 minutes. After exhausted failures, add a staff-only note with the URL and reason.

**Rationale**: Network work must not block mail processing, and a trusted initial hostname alone does not protect a redirected request.

**Alternatives considered**: Fetch links synchronously during email processing, which delays or loses inbound messages; validate only the initial hostname, which permits redirects outside the desk allowlist.

### 8. Separate customer and staff transcript output

**Decision**: Render two transcript audiences. Customer email and portal transcripts contain public replies only. Staff downloads contain public replies and internal notes with author, timestamp, and attachments. Use Prawn for PDF rendering after dependency review.

**Rationale**: FR-012 explicitly states internal notes must never appear in requester or participant emails or portal views. This takes precedence over the conflicting wording in FR-023/FR-025 that asks customer solve notifications to include internal notes and the staff export to match that customer transcript. Maintaining a single full transcript for both audiences would violate the privacy requirement.

**Alternatives considered**: Include notes in customer PDF as requested by FR-023, which exposes expressly staff-only content; omit notes from all PDFs, which would violate the authorized staff transcript requirement.

## Resolved Planning Unknowns

- **Persistence shape**: Separate desk/ticket metadata, participants, internal notes, macros/actions, SLA state, portal credentials, events, and satisfaction records; reference existing Topic/Post/Upload records for public content.
- **Authentication**: A desk-specific customer credential/session and existing individual user API keys for integrations.
- **Email association order**: Message headers, then desk reference in subject, then new ticket.
- **PDF generation**: Prawn, pending dependency review; no existing PDF gem was found.
- **Constitution gates**: Use repository `AGENTS.md`; the Spec Kit constitution file has no active text.
- **Transcript conflict**: Customer-facing transcript is public-only to preserve FR-012; staff export includes internal notes.
