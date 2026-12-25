# Research: Support Desk

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

This document resolves every technical unknown in the plan. Each entry gives the decision, the reason, and the alternatives considered. Repository references are project-relative.

## R1: Where the capability lives

**Decision**: Ship as a bundled plugin, `plugins/discourse-support-desk/`, gated by a plugin site setting `support_desk_enabled` (default `false`, client-exposed).

**Rationale**: The spec requires an opt-in capability that changes nothing for groups that are not desks (FR-067, FR-068). Bundled plugins under `plugins/` already provide this pattern (`discourse-assign`, `discourse-workflows`, `discourse-policy`). The plugin's `enabled_site_setting` makes every hook, route and job inert when off.

**Alternatives considered**:
- Core feature under `app/`: rejected. It would add default-on code paths to every site and conflicts with the off-by-default requirement.
- Separate external plugin repository: rejected. The PRD calls for a bundled capability.

## R2: Ticket model on top of group-inbox conversations

**Decision**: A ticket is a plugin row (`support_desk_tickets`) with a unique `topic_id` that points to the existing private-message `Topic` created by the group inbox. Posts stay in the core `Post` table. Ticket-only state (reference, status, priority, assignee, response due time, solved time, rating) lives on the ticket row.

**Rationale**: The spec says a ticket "is the discussion thread that the group's conversation already is, plus these support fields" (Key Entities). Reusing the topic keeps posts, whispers, notifications, staged users and search unchanged. FR-069 and the conversion requirement (FR-007) also depend on existing group-inbox topics being the unit to convert.

**Alternatives considered**:
- A new post store: rejected. It would duplicate threading, search and attachments.
- Columns added to `topics`: rejected. It couples core schema to a plugin and widens a hot table.

## R3: Reference allocation without reuse or duplicates

**Decision**: Each desk row holds `next_reference_number`. Allocation runs inside the ticket-creation transaction with `UPDATE ... SET next_reference_number = next_reference_number + 1 RETURNING` so concurrent inbound emails receive distinct numbers. A unique index on `(desk_id, reference_number)` backs this up. Numbers are never decremented, so deletion never frees a number (edge case: reference never reused).

**Rationale**: The row lock serialises allocation without a sequence per desk. Gaps are allowed (FR-003). A database sequence per desk would need dynamic DDL, which is poor practice in Discourse.

**Alternatives considered**:
- `MAX(reference_number) + 1`: rejected. It races under concurrent email processing.
- A global Postgres sequence: rejected. Numbers would not be per-desk, and the spec requires per-desk numbering.

## R4: Inbound routing seam in the email receiver

**Decision**: Add one generic, plugin-neutral hook to `lib/email/receiver.rb`, called early in `process_internal` after sender resolution and before group-inbox processing. The hook passes the receiver, the mail and the resolved user, and may claim the email. It is implemented as a `DiscourseEvent` or `register_modifier` seam so core names no plugin. Routing (header match, subject reference, agent commands) lives in the plugin.

**Rationale**: The routing rules must run before the receiver's checks that depend on group settings. Subject-reference matching has to work whether or not the group allows unknown sender replies (FR-012). Patching from a plugin with `reloadable_patch` would wrap a 1,900-line method and break on refactors. A generic seam is smaller and testable.

**Alternatives considered**:
- `reloadable_patch` on `Email::Receiver#process_internal`: rejected as the primary path. It is fragile. Kept as a fallback if core maintainers decline the seam.
- Routing in the group-inbox processing path via a new group setting: rejected. The spec forbids changing group settings to route replies (FR-012).

**Verification**: Core change is generic and does not touch the JSON:API Kit (CODEOWNERS "JSON:API Kit" section). Confirm with the receiver owners before merge.

## R5: Header matching and subject-reference matching

**Decision**:
- Header match: use `Email::Receiver.extract_reply_message_ids` (`In-Reply-To` plus `References`, first 5 IDs) and look up `email_logs.message_id` and `incoming_emails.message_id` restricted to tickets of the receiving desk. This reuses `Email::MessageIdService.find_post_from_message_ids` semantics.
- Subject match: a case-insensitive regex built from the desk prefix, accepting `SD-1042`, `SD 1042`, `[SD-1042]`, `sd 1042`. Matches are restricted to the receiving desk's tickets. Unknown references fall through to a new ticket.
- Precedence: a header match wins over a subject match (FR-011, Assumptions).

**Rationale**: Existing message-ID infrastructure already maps replies to posts. Restricting to the desk handles the cross-desk edge case.

**Alternatives considered**:
- Subject-only matching: rejected. It fails for threading-correct replies whose subject was rewritten, and it conflicts with the precedence decision.

## R6: Agent command parsing and identity

**Decision**: A pure parser reads command lines only at the start of the email body, one per line, before the reply text. Recognised: `#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username`, `#assign me`, `#macro <name>`. Unknown `#word` lines are ignored and listed in an agent-only note. Sender authority is checked against the desk's agent and lead groups. Commands run as the sender; `#assign` accepts only desk agents or leads.

**Rationale**: Keeping the grammar line-anchored avoids parsing quoted customer text (edge case: forwarded customer email). Parsing is isolated for unit tests.

**Alternatives considered**:
- Parsing anywhere in the body: rejected. It would act on quoted text.
- Reusing the core quote-stripping output: used as the input where available (`select_body`), but commands are parsed from the first non-quoted lines only.

## R7: Internal notes (whispers) scoped to desks

**Decision**: Internal notes are core whisper posts (`Post.types[:whisper]`). Do not change the site-wide `whispers_allowed_groups` setting (FR-025). Extend the topic guardian for desk topics only, so `can_create_whisper?` and `can_see_whispers?` return true for desk agents, leads and admins on that topic. Implement via `add_to_class` on the topic guardian, guarded by the desk check.

**Rationale**: Core already filters whispers for readers and excludes non-whisperers from alerts (`PostAlerter`, `NotificationEmailer`). Reusing that path meets FR-024 and FR-026 without a new visibility model.

**Alternatives considered**:
- A new post type: rejected. It would duplicate filtering in topic views, search and transcripts.
- Adding desk groups to the global whisperer list: rejected by FR-025.

**Verification**: Confirm in specs that participant and requester email never includes whisper posts (SC-006). Covered in quickstart.

## R8: Participants and staged users

**Decision**: Participant addresses come from `From`, `To` and `CC` of inbound emails, excluding requester, existing participants, agents, desk addresses and the site's reply-by addresses. Unknown addresses are created as staged users via the receiver's existing `find_or_create_user`. Additions are capped at `SiteSetting.maximum_staged_users_per_email` (default 10, FR-021). Removed participants are recorded in a removal list so a later email does not re-add them automatically (Assumptions, participant removal).

**Rationale**: Reuses the existing staged-user path and its limit setting. No new cap is introduced (Assumptions, participant cap).

**Alternatives considered**: A per-ticket cap: rejected in the Assumptions.

## R9: Macros and their execution

**Decision**: Macros are stored in `support_desk_macros` with an ordered JSON action list. One Service::Base service, `SupportDesk::Macros::Apply`, runs the actions in order with system authority, records each action's outcome as a ticket event, and does not roll back earlier actions. All four entry points (composer, `#macro`, API, SLA rule) call this one service, which guarantees identical results (FR-031, SC-009).

**Rationale**: CLAUDE.md requires services for business logic. A single service is the only way to satisfy the "identical from every path" requirement.

**Alternatives considered**:
- Separate implementations per entry point: rejected. They would drift.
- A database transaction over all actions: rejected by FR-033.

## R10: SLA rules and scheduled evaluation

**Decision**: A plugin scheduled job (`Jobs::Scheduled` with `every 10.minutes`) evaluates enabled rules. A rule matches tickets in a given status for at least a configured duration and applies its macro as `system`. Deleting a macro disables referencing rules and warns the deleting agent (FR-035).

**Rationale**: The rule set is small and desk-scoped, so a direct job is simpler than the `automation` plugin's general script model. FR-034 needs a 10-minute cadence, which the scheduled job provides.

**Alternatives considered**:
- The `automation` plugin (`plugins/automation`): rejected for v1. It would couple the desk to a general-purpose rule builder that the spec does not describe. Revisit if product wants one rules engine.

## R11: Requester portal authentication separate from the forum

**Decision**:
- Portal controllers inherit from `ActionController::Base`, not `ApplicationController`. This avoids forum session loading, visit tracking and `current_user` (FR-044, SC-007).
- Sign-in links are stored in `support_desk_portal_links` (SHA-256 of the token, email, `expires_at = now + 30 min`, `used_at`). A link is accepted once. Requesting a link never invalidates an existing session (FR-043).
- A successful sign-in creates `support_desk_portal_sessions` (hashed token, identity email, `expires_at = now + 30 days`) and sets a separate `httponly`, `secure`, `samesite=lax` cookie named `support_desk_portal`. The forum `_t` cookie is never set.
- Email delivery of links uses the plugin mailer on the desk's group outbound SMTP, falling back to the site's default sender.

**Rationale**: Reusing `EmailLoginCode` or `EmailToken` would create a forum session, violating FR-044 and FR-045. Separate tables keep the two sessions apart even for real forum accounts (FR-045).

**Alternatives considered**:
- Reusing `EmailToken`: rejected. It signs the forum user in.
- Full Ember portal: rejected. It would bootstrap the forum application and its current-user state. Server-rendered pages keep the forum shell out of the portal.

**Rate limiting**: Portal start page and link requests use `RateLimiter` per IP and per address to stop address enumeration beyond the uniform response (FR-042).

## R12: Linked-file download and private-network policy

**Decision**: A `SupportDesk::LinkedFiles::Fetch` service downloads only when the URL host exactly matches a trusted host (case-insensitive, FR-036). Each hop is validated with `FinalDestination.new(url).validate_uri` (per CLAUDE.md SSRF rules). For a trusted start host, private-network connection is permitted; for any redirect target that is not itself trusted, the redirect is refused when it resolves to a private or internal address (FR-039). Downloads stop at 250 MB (FR-040) by counting bytes while streaming. Retries are scheduled by a `Jobs::Base` job with `retry: false`, which re-enqueues itself at +5 minutes and +30 minutes from the original link (FR-041, Assumptions).

**Rationale**: `FinalDestination::HTTP` filters private IPs at connect time with no per-host allowance. The spec's private-network permission must apply to trusted downloads only (FR-038), so it needs a narrow, explicit option, not a global change.

**Open dependency**: `FinalDestination` has no per-call opt-in for private addresses. The planned change is a narrow option on `FinalDestination` that the fetch service sets only for trusted start hosts. This touches a shared core class. It must keep TLS verification and redirect validation unchanged (CLAUDE.md TLS and SSRF rules). If core maintainers decline, the fallback is a dedicated HTTP client inside the plugin that reuses the same validation. That fallback is more code and must be reviewed as security-sensitive.

**Alternatives considered**: Disabling private-IP filtering globally: rejected, forbidden by FR-038.

## R13: Transcript PDF generation

**Decision**: Add the `prawn` gem (pure Ruby, Ruby/GPL-compatible licence) to the plugin. `SupportDesk::Transcript::Render` builds one document with two audiences: customer (public replies, author, timestamp, attachments as links) and agent (adds internal notes). Both share one layout (Assumptions, same transcript conflict).

**Rationale**: Core has `pdf-reader` only (read path). No writer exists. Prawn is a small pure-Ruby dependency, so no browser or external binary is needed.

**Alternatives considered**:
- HexaPDF: rejected for licence reasons (AGPL/commercial).
- Headless browser rendering: rejected. It adds a runtime dependency and a larger attack surface for user content.

**Verification**: `prawn` needs a Gemfile/lockfile update for the plugin, which requires review (new dependency).

## R14: API key scopes

**Decision**: Register `support_desk:read` and `support_desk:write` through `add_api_key_scope` in `plugin.rb`, mapping to the plugin's API actions (FR-065).

**Rationale**: `ApiKeyScope.scope_mappings` already merges `DiscoursePluginRegistry.api_key_scope_mappings`, so no core change is needed. The plugin API covers this.

## R15: Response clock and reporting

**Decision**: `response_due_at` is set when the ticket is created from `desk.first_response_target_minutes` (default 240 minutes, Assumptions). It is satisfied by the first public agent reply, not by whispers or auto-generated mail (FR-059). The dashboard aggregates ticket counts per status, breaches and first-response time from indexed ticket columns. Per-agent CSAT is restricted to leads and admins (Assumptions, CSAT visibility).

**Rationale**: Aggregates come from the ticket row, which avoids scanning posts on each dashboard load and keeps agent pages unaffected by portal traffic (FR-071).

## R16: Portal performance during release-day bursts

**Decision**: Portal list and ticket queries use the `(requester_user_id|participant)` and `(desk_id, status, updated_at)` indexes. Portal pages render with a 60-second cache window, matching the spec's "up to one minute stale" assumption (SC-004). Burst handling and outbound mail volume are tested with a load script, not assumed.

**Rationale**: A cache window is the spec's explicit freshness trade-off. It is what makes the 300 ms target achievable.

**Alternatives considered**: Live reads with no cache: kept as the fallback if the cache adds complexity during build.

## R17: Plan restriction (Business and Enterprise)

**Decision**: Do not implement plan gating in this repository. Core has no plan concept (`grep` of `app`, `lib`, `config` found none). The feature is enabled by the site setting. Hosted plan gating is a deployment-level control that belongs to the hosting platform. This is noted as a dependency in plan.md.

**Rationale**: Implementing a plan check here would invent an entitlement model the codebase does not have.

## R18: Frontend and admin UI

**Decision**:
- Agent UI (ticket sidebar, timeline, macro picker, dashboard) is Ember in the plugin, built from `ui-kit` primitives and FormKit (CLAUDE.md JavaScript rules). Templates use the `discourse-writing-html-css` conventions and BEM. Models follow `discourse-warpdrive-models` if they are WarpDrive-backed.
- Desk and macro settings are admin pages built with `discourse-admin-ui`.
- The portal is server-rendered ERB with plugin SCSS, so it never loads the forum app.

**Rationale**: Matches the repository's frontend rules and keeps the portal outside the forum shell.

## R19: Testing approach

**Decision**: RSpec for services, routing, parser, portal and jobs (`discourse-writing-rspec-tests`). QUnit for agent components (`discourse-writing-js-tests`). System specs for the portal sign-in and agent reply flows. Email-routing scenarios are table-driven against the spec's acceptance scenarios.

## Summary of open dependencies

| Item | Owner | Blocking? |
|------|-------|-----------|
| Generic inbound email hook in `Email::Receiver` (R4) | Core receiver owners | Yes for routing, fallback exists |
| Trusted-host private-network option on `FinalDestination` (R12) | Core networking owners | Yes for FR-038, fallback exists |
| `prawn` gem added to plugin (R13) | Plugin maintainers | Yes for PDF |
| Hosted plan gating (R17) | Hosting platform | No for build; needed before GA |
| Confirm proposed thresholds SC-001, SC-003, SC-010 (spec Assumptions) | Product owner | No |
