# Research: Support Desk

No `NEEDS CLARIFICATION` markers remained in the spec. The items below are design unknowns resolved against the codebase. The constitution file is an unfilled template, so repo rules in `CLAUDE.md` were used as the gates.

## R1. Packaging
- **Decision**: bundled plugin `plugins/discourse-support-desk`, `enabled_site_setting :support_desk_enabled`, default `false`.
- **Rationale**: matches "optional bundled extension, off by default"; plugin patches are inert when disabled (FR-008, SC-012). Layout follows `discourse-solved`/`discourse-assign`.
- **Alternatives**: core feature (cannot be cleanly off); theme component (no server logic).

## R2. Ticket storage
- **Decision**: `support_desk_tickets` row 1:1 with the group-inbox `Topic` (unique `topic_id`), plus desk-scoped `number`. Numbers come from `support_desk_desks.next_number`, incremented with a row lock (`UPDATE ... SET next_number = next_number + 1 ... RETURNING`) in the ticket-creation transaction, with a unique index on `(desk_id, number)`. Counter never decrements, so numbers are never reused (FR-002).
- **Rationale**: keeps the conversation ordinary (FR-007); counter is race-safe; bulk conversion allocates in `topics.created_at` order inside one locked pass (FR-005).
- **Alternatives**: `MAX(number)+1` (racy, reuses numbers after delete); PG sequence per desk (DDL per desk).

## R3. Inbound email integration
- **Decision**: prepend an extension on `Email::Receiver` (via `reloadable_patch`) that, only for destinations whose group has a desk, delegates to `SupportDesk::InboundRouter` at the group-post creation step (`create_group_post`). The router returns a target ticket or "new ticket". Existing sender lookup (`find_or_create_user`), staged-user cap, auth-result checks, auto-reply/bounce detection and attachment handling are reused untouched (FR-009, FR-014, FR-015).
- **Matching order**: (a) threading headers via existing `find_related_post`; (b) subject reference regex `\b(?:PREFIX)[- ]0*(\d+)\b` case-insensitive, first match only, own-desk prefix only. Route (b) is accepted **only if** the sender is that ticket's requester, participant, or an agent; otherwise a new ticket (FR-010/011). Route (b) bypasses `allow_unknown_sender_topic_replies` because the sender is already known-on-ticket.
- **Sender trust**: agent behaviour requires the same verification the receiver already applies to group-inbox mail (`ensure_authenticated!`/auth-results). Unverified mail is treated as customer text and the command parser is not run (FR-012, US2-6). To confirm in tasks: the exact flag the receiver exposes for "verified"; if it only raises on failure, the router must run after that check.
- **Participants**: added only from mail accepted from someone already on the ticket, never for unlisted senders (FR-016, US6-3). Desk and site reply addresses are excluded; the existing `maximum_staged_users_per_email` cap is reused, with an agent-only note when exceeded.
- **Auto-replies/bounces**: recorded as timeline entries only; the router returns early before status, participant, acknowledgement and reopen logic (FR-014).
- **Alternatives**: a second mail-receiving pipeline (duplicates security checks); matching by subject alone (the spoofing hole called out in the spec).

## R4. Email commands
- **Decision**: `SupportDesk::CommandParser` reads only leading lines starting with `#`, for verified agents only. Commands: `note`, `status` (pending|on-hold|solved), `priority`, `assign` (`@user`|`me`), `macro <name>`. Valid commands become service calls (`Ticket::Update`, `Macro::Apply`) with the agent as actor; invalid ones produce one agent-only note. Lines are stripped from the posted text. An email consisting only of commands posts no reply body (`#status solved` alone).
- **Rationale**: one execution path with the UI/API; `assign` validates membership in agent or lead group.

## R5. Internal notes
- **Decision**: separate table `support_desk_internal_notes` (raw, cooked, author, ticket, optional uploads). They are not posts and not whispers.
- **Rationale**: every existing customer-facing pipeline (email, topic view, search, portal, transcript) reads posts, so notes cannot leak by omission. The whisper audience stays site-wide-unchanged (US4-5); SLA never counts notes (FR-020).
- **Trade-off**: notes are not in core search or quotable. Acceptable for v1; agent ticket-view serializer merges notes into the timeline by timestamp.
- **Alternatives**: whisper posts with per-topic visibility override (many read paths to patch, whisperer group would see them).

## R6. Roles and permissions
- **Decision**: a `GuardianExtension` with `can_access_desk?`, `can_view_ticket?`, `can_manage_desk_settings?`, `can_administer_desks?` driven by group membership (agent group, lead group) plus `is_admin?`. Portal visitors are not users, so a separate `SupportDesk::PortalAccess` policy checks requester/participant rows.
- **Alternatives**: custom site-wide permission groups (cannot express per-desk).

## R7. Portal isolation and performance
- **Decision**: `SupportDesk::Portal::BaseController` does not use forum session/`current_user` (overridden to `nil`), does not set the forum auth cookie, and renders a minimal layout with no forum interface. Own cookie (`_sd_portal`): opaque 256-bit random token; DB stores only SHA-256 digest, `person_email`/user id, `expires_at` (30 d), `revoked_at`.
- **Sign-in link**: random token, digest stored, single use (atomic `UPDATE ... WHERE used_at IS NULL AND expires_at > now()`), TTL 30 min. Mail scanner prefetch: the emailed link opens a confirmation page and only a POST consumes it, so a scanner GET cannot burn the token (edge case in spec).
- **Enumeration resistance**: request endpoint always returns the same body; the work is done in an async job for both known and unknown addresses (identical synchronous path, enqueue-only), plus `RateLimiter` per address and per IP.
- **Caching**: every portal response sets `Cache-Control: private, no-store`, `X-Robots-Tag: noindex, nofollow`, and the paths are excluded from the anonymous cache. The tasks must verify against `Middleware::AnonymousCache` (`cacheable?`/`force_anonymous!`/`no_cache_bypass`) that the portal cookie or path bypasses it, with a request spec that two customers never receive each other's pages. No page-level shared cache keyed on URL.
- **Speed**: list query on `(participant email/user id)` index, 30 per page, selects only needed columns, preloads last-update; ticket page reads public posts only. Meets SC-004 via query design, not caching. Load test in quickstart.
- **Logged-in forum user with the same email** gets a portal-only session (US3-10).
- **CSRF**: portal POSTs use Rails' standard CSRF token in the portal layout (FR-042).
- **Alternatives**: reuse forum login via staged users (violates FR-036); CDN/page caching (violates FR-041).

## R8. Macros
- **Decision**: `SupportDesk::Macro::Apply` service: loads macro, runs actions in order, each in its own savepoint; failure writes an agent-only note and continues (FR-027). Idempotency: an application key (`ticket_id`, `macro_id`, request id) in a short-lived Redis lock/`DistributedMutex` prevents double-post on double-click/retry.
- **Group-add**: only groups in `support_desk_grantable_groups` (admin-managed). Validation at save and apply rejects automatic groups (`group.automatic`) and any group conferring staff (`admin`/`moderator`/`staff`, or groups referenced by staff-granting settings and `Group::AUTO_GROUPS`; also groups with `public_admission` irrelevant). Add via `group.add(user)` and `GroupHistory` entry whose `subject`/`details` mark "support desk, actor". Staged users handled identically; no login is created (US5-9).
- **Actor**: triggering agent, or the system user flagged in timeline as "system" for SLA rules; macro authorship is metadata only (`last_edited_by`), never an authority source.

## R9. SLA
- **Decision**: `Jobs::Scheduled` every 10 minutes (`every 10.minutes`) scans due tickets via indexed `sla_due_at`/rule predicates and enqueues one `Jobs::Regular` per ticket, so one failure never blocks others. 24/7 clock (assumption).
- **First response**: set on first public agent reply; notes never count.

## R10. Linked files
- **Decision**: after the reply is created, a regular job `FetchLinkedFile` per URL (from requester/participant posts only). Steps: host must be in desk trusted list (shipped defaults + lead additions); fetch with `FinalDestination::HTTP`, `max_redirects`, size cap 250 MB streamed (abort when exceeded), scheme https/http standard ports only; every redirect hop re-validated through `FinalDestination.new(url).validate_uri` plus the host-trust rule; upload via `UploadCreator` as the email sender; append to that post. Failure → agent-only note + retries at 5 and 30 minutes (FR-033).
- **Internal hosts**: a lead-added host that resolves internally is stored `pending_approval` until an admin approves; loopback and cloud-metadata ranges (127/8, ::1, 169.254/16, fd00:ec2::254) are never approvable. Approval stores the exact hostname.
- **Scoped exemption**: add to `FinalDestination::SSRFDetector` a thread-local allowance (`with_allowed_hosts(hosts) { ... }`) consulted next to `host_bypasses_checks?`, still refusing loopback/metadata. The existing global `allowed_internal_hosts` is not touched. Spec tests cover: exemption applies inside the block only, only for the exact host, never to other hosts reached by redirect.
- **Large files**: attached via job so mail processing is not delayed; memory-safe streaming to a tempfile.

## R11. Transcript (PDF)
- **Decision**: `SupportDesk::Transcript::Renderer.call(ticket, audience:)` builds an ordered entry list (author, timestamp, text, attachment names); `audience: :customer` selects public posts only, `:agent` merges notes with labels. `Transcript::Pdf` renders with Prawn. Very large attachments are listed by name/link, never embedded; the renderer is paginated and streamed to a tempfile to bound time/memory.
- **Dependency**: Prawn declared in the plugin (`gem "prawn", ...` in `plugin.rb`); pure Ruby, no system service. Version and license (Ruby/GPL/Prawn license) to be confirmed at implementation.
- **Alternatives**: headless browser (heavy), HTML file (conflicts with the PDF decision), `pdf-reader` (read-only).

## R12. Solve, reopen, rating
- **Decision**: `Ticket::Solve` service is the only path that sets Solved (UI, email, macro, portal, SLA all call it). It records `solved_at` and a `solve_cycle` counter; the solved email job is keyed on `(ticket_id, solve_cycle)` with a unique index, giving exactly one email per solve and a new one after reopen (US7-6).
- **Rating**: the email contains Good/Bad links to a confirmation page (GET shows a form; POST records) bearing a 256-bit token bound to `(ticket, recipient)`; digest stored, one rating per token. Mail-scanner GET records nothing.
- **Reopen**: router checks `solved_at >= 14.days.ago` and requester sender; else creates a new ticket with `linked_ticket_id`. Close job after `auto_close_days` (default 14).

## R13. Programmatic interface
- **Decision**: API keys scoped with `add_api_key_scope(:support_desk, { read: ..., write: ... })`. Reads (`list tickets`, `show ticket`) may be served through `JsonApiKit::BaseController` + a `TicketResource` (existing `index`/`show` only). Writes (`update`, `notes`, `macro apply`) use plain controllers calling the same services. Neither accepts non-agents (`can_access_desk?`).
- **Kit boundary**: no edits to any `CODEOWNERS` Kit path. If Kit resource authoring from a plugin turns out not to work with the existing API at implementation time, fall back to plain controllers for reads too and report it; don't change the Kit.

## R14. Audit and events
- **Decision**: `support_desk_timeline_events` (ticket or desk scope, actor user or system, kind, JSON details), written by every service. Desk creation and agent/lead group changes also call `StaffActionLogger` (custom type). `DiscourseEvent.trigger` for `support_desk_ticket_created|status_changed|assigned|solved|reopened` (FR-051).

## R15. Front end
- **Decision**: agent ticket view as a route in the plugin (`assets/javascripts/discourse`) using ui-kit (`d-*`) components and FormKit for macro/desk forms; admin/config pages follow the admin UI skill. All strings in `client.en.yml`/`server.en.yml`, sentence case (FR-053). Dashboards use the admin reports framework with plugin report types (counts per status, SLA breaches, first response, CSAT by agent; CSAT scoped to own tickets for non-leads).
- **Accessibility**: reuse ui-kit controls; portal uses semantic HTML, labelled forms, focus management (FR-054).

## R16. Disabled behaviour
- **Decision**: all patches check `SiteSetting.support_desk_enabled`; portal routes constrained to return 404 when disabled; data retained; tickets continue as plain group topics (spec edge case).
