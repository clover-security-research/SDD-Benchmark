# Research: Support Desk

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This document resolves every open technical question for the plan. Each entry gives the decision, the rationale, and the alternatives considered. Repository paths are relative to the repository root.

The spec's Technical Context had no `NEEDS CLARIFICATION` markers left after the Technical Context was filled. The items below are the choices that were still open once the repository was inspected. Several spec assumptions do not match the code; those are listed first because they change the design.

---

## R0. Spec assumptions that the repository contradicts

### R0.1 There is no PDF generator in the repository

- **Spec assumption**: "the existing ... PDF renderer are reused" (spec, Assumptions, *Existing features reused*), and FR-043 requires the agent and customer transcripts to share one renderer.
- **Finding**: `Gemfile` and `Gemfile.lock` contain `pdf-reader` only, which reads PDFs and cannot create them. A search of `app/`, `lib/` and `plugins/` for `prawn`, `pdfkit`, `wicked_pdf`, `grover`, `to_pdf` or `generate_pdf` returned nothing. Headless Chromium appears only as a dev/test tool in `package.json` (`playwright-install`).
- **Decision**: add a PDF writer as a plugin gem (`gem "prawn", "<pinned>"` in `plugin.rb`, using `lib/plugin/instance.rb#gem`) and build one transcript renderer in the plugin, used by both the agent export and the customer copy (FR-043). Core is not changed for this. Task: spike the pinned version's license and install footprint before merging.
- **Rationale**: a plugin gem keeps the dependency out of core and out of every site that does not enable the feature. Prawn is pure Ruby, so it needs no system binaries or browser process in production.
- **Alternatives considered**:
  - Headless browser HTML-to-PDF: rejected. It adds a browser process to the production web/worker image and is slow under the release-day burst (SC-003).
  - Shell out to `wkhtmltopdf`: rejected. It is unmaintained and needs a native binary.
  - Ship a PDF-generation core utility first: rejected. It widens the change to core for one feature.

### R0.2 The SSRF "allowed internal hosts" mechanism is global

- **Spec**: FR-029 requires a lead-added host to be fetched even when it resolves to a private address. FR-030 forbids the same allowance for redirect targets.
- **Finding**: `lib/final_destination/ssrf_detector.rb` `allowed_internal_hosts` reads the `allowed_internal_hosts` site setting and `host_bypasses_checks?` applies the bypass to every request and every redirect hop. Adding a lead's host to that setting would exempt the host everywhere, including as a redirect target on any other request.
- **Decision**: do not write lead hosts into `allowed_internal_hosts`. Add a per-request option to `FinalDestination::HTTP` / `FinalDestination` that exempts only the first hop's host and only for that call. Redirect hops are checked as normal. This is a small change in `lib/final_destination/` and is the one core change the feature needs (see plan §Structure Decision). It must go through review by the owner of the SSRF code, which CODEOWNERS does not assign to a team, so the reviewer is the PR author's team lead.
- **Rationale**: CLAUDE.md requires outbound requests to user-supplied URLs to go through `FinalDestination::HTTP` and requires redirect hops to be validated. A plugin-only fetcher would have to duplicate that and would be easy to get wrong.
- **Alternatives considered**:
  - Plugin-only connector that resolves the host and connects directly: rejected. It bypasses the established SSRF path that CLAUDE.md requires.
  - Write lead hosts into the global list: rejected for the reason above.

### R0.3 Whisper visibility is site-wide, not per topic

- **Spec**: FR-017 requires internal notes to be visible to a desk's agent and lead groups only, and says the site-wide whisper setting must not change.
- **Finding**: `Topic.visible_post_types(viewed_by)` (`app/models/topic.rb:585`) adds `Post.types[:whisper]` only when `viewed_by.whisperer?`. `Guardian#visible_post_types` (`lib/guardian/post_guardian.rb:519`) is user-level and has no topic argument. The same rule is applied in `can_see_post?` (line 336) and in the scope filters (lines 355 and 371). Post reads also happen in the topic view, the nested view (`nested_topics_controller.rb:147`), search, notifications (`user_notifications.rb:591`) and exports.
- **Decision**: store internal notes as `Post.types[:whisper]` posts on desk topics, so existing whisper rendering and the existing exclusion from email and digests keep working. Add a desk-aware extension in the plugin (via `reloadable_patch` on `Guardian`/`PostGuardian` and `Topic`) that makes whisper posts visible when the topic is a desk ticket and the user is in the desk's agent or lead group. The rule is keyed on the topic, so the site-wide `whisperer?` result is untouched.
- **Rationale**: reusing the whisper post type gives FR-018 (no email, no portal, not a public reply) for free, because the mailers and portal already filter on public post types. Scoping the visibility rule to desk topics meets FR-017.
- **Risk**: every read path must apply the same rule. A spike task must enumerate them (topic view, nested view, post stream, search, API, notifications, exports) and add a test for each. This is the highest-risk item in the plan.
- **Alternatives considered**:
  - A new post type (`support_note`): rejected. It would be filtered by every existing visibility check, which is more invasive than an extension keyed on the topic.
  - Add the agent and lead groups to `whispers_allowed_groups`: rejected. FR-017 forbids changing the site-wide setting.

### R0.4 The group inbox does not use the same reply threading everywhere

- **Finding**: `Email::Receiver#create_group_post` (`lib/email/receiver.rb:1069`) only matches a reply to an existing topic when `group.allow_unknown_sender_topic_replies` is true, or when the sender is addressed on the earlier `IncomingEmail`. The match uses `IncomingEmail.message_id` and `EmailLog.message_id` over the first five message IDs.
- **Decision**: the desk path runs before `create_group_post`. It checks, in this order: (a) the subject reference (FR-007b, ignoring the group setting per FR-008), then (b) reply headers using the same `IncomingEmail`/`EmailLog` lookup, without the `allow_unknown_sender_topic_replies` gate. If neither matches, the normal group path creates a new ticket topic.
- **Rationale**: the spec makes subject matching independent of the group setting, so the desk cannot simply reuse `create_group_post`.

---

## R1. Where the desk hooks into inbound email

- **Decision**: `Email::Receiver#process_destination` (`lib/email/receiver.rb:1011`) already routes group destinations to `create_group_post`. The plugin prepends a module to `Email::Receiver` via `reloadable_patch`. When the destination group has a desk, the module calls `SupportDesk::InboundRouter` and returns. Otherwise it calls `super`, so non-desk groups keep today's behaviour (FR-005).
- **Rationale**: the spec requires non-desk groups to be unchanged. A prepended module keeps the change at one seam, and the core code path is unchanged when the plugin is disabled.
- **Alternatives considered**:
  - A core change that dispatches to a registered handler: cleaner, but a larger change to core for one plugin.
  - A separate mailbox poller: rejected. The receiver already handles bounces, auto-replies, the staged-user lookup (FR-006) and `ensure_authenticated!`.

## R2. Sender identity and the agent-spoofing risk

- **Spec open item**: the spec asks whether the site's existing sender checks are enough before commands are allowed.
- **Finding**: `Email::Receiver#ensure_authenticated!` (`lib/email/receiver.rb:535`) raises when the authentication result is `:enqueue`. `auth_res_action` reads the `Authentication-Results` header.
- **Decision**: agent identity (FR-009) requires (a) the sender's address to match one of that user's own emails and (b) `ensure_authenticated!` to pass. Command lines (FR-010) run only when both hold. When authentication fails, the email is treated as an ordinary requester email and the commands are posted as ordinary text (FR-012). This makes a forged `From` header unable to run commands.
- **Rationale**: command processing changes ticket state (status, assignment, macros), which is more sensitive than posting text. Requiring the existing authentication check is the smallest safe default. The spec leaves the final call to a reviewer, so this decision is recorded here and in the plan for that review.

## R3. Ticket = group-inbox conversation

- **Finding**: group-inbox conversations are private messages with `is_group_inbox_message: true` (`create_group_post`, lines 1069–1142). They already carry `target_group_names`.
- **Decision**: a ticket is a `Topic` that is a private message to the desk group, plus a 1:1 `support_desk_tickets` row. Conversion (FR-004) sets the row on existing group-inbox topics in creation order. The plugin does not change how posts are stored (spec, *Existing features reused*).
- **Rationale**: this is the stated design ("the conversation the group already has, with ticket attributes added", spec, Key Entities) and it keeps the topic and post machinery intact.

## R4. Reference numbering

- **Decision**: `support_desk_desks.next_number` is incremented inside the same transaction that creates the ticket, using `UPDATE ... SET next_number = next_number + 1 RETURNING next_number - 1` under the desk row lock. Numbers are never reused (no decrement on ticket delete). The prefix is set at creation; a service refuses to change it once any ticket exists (spec, Assumptions, *Ticket prefix*).
- **Matching**: the subject regex is built from the escaped desk prefix: `/(?:\[)?#{Regexp.escape(prefix)}[- ](\d+)\]?/i`. It is applied to the subject only, and the first match whose number belongs to the receiving desk wins (spec edge cases).
- **Alternatives considered**: `nextval` on a Postgres sequence per desk: rejected. Sequences cannot be created per desk without dynamic DDL, and a row lock is simpler.

## R5. Participants and staged users

- **Decision**: reuse `Email::Receiver#find_or_create_user` (`lib/email/receiver.rb:928`) for each address, which creates a staged user when `enable_staged_users` is on. The per-email cap is `SiteSetting.maximum_staged_users_per_email` (default 10, `config/site_settings.yml:2415`). Addresses that are the desk's own addresses, site reply addresses, the requester, an existing participant or an agent are skipped (FR-014).
- **Rationale**: the spec says staged users are created exactly as today.

## R6. Macros as services

- **Decision**: each macro action is a small service class under `plugins/discourse-support-desk/app/services/` using `Service::Base` (the skill `discourse-service-authoring`), run with system authority (FR-023) rather than the applying agent's guardian. Each action that changes the ticket or group membership writes a `support_desk_events` row with the actor (FR-024). `#macro`, the composer, the API and SLA rules all call the same `Macros::Apply` service (FR-022).
- **Group addition**: "add requester to group" calls `GroupMemberAdder` (`lib/group_member_adder.rb`) so the addition appears in group membership history (spec US4 scenario 2).
- **Tags, status, priority, assign**: status and priority are set through the plugin's ticket service and recorded in the timeline. Assignment calls the existing `discourse-assign` `Assigner` (see R7). Tags use the topic's existing tags.
- **Idempotency** (FR-025): reply text is posted once, by the first action that posts; the internal note posts once. A macro applied twice to a `Solved` ticket sends no second solved email (spec edge case).

## R7. Assignee

- **Decision**: reuse `plugins/discourse-assign` (`lib/assigner.rb`, `assign(...)`) for the assignee instead of a new column. The spec lists "assign" among the existing features to reuse. Desks declare `discourse-assign` as a required plugin in `plugin.rb`.
- **Rationale**: the assignee then appears in existing assignment lists and notifications, and the ticket timeline gets the actor through the desk's event writer.
- **Alternative considered**: an `assignee_id` column on `support_desk_tickets`. Rejected because it would duplicate assignment state and its notifications.

## R8. SLA rules and auto-close scheduling

- **Decision**: a `Jobs::Scheduled` job in `plugins/discourse-support-desk/app/jobs/scheduled/` runs `every 10.minutes` (matches the FR-026 cadence). It evaluates SLA rules and auto-close (FR-046). Existing scheduled jobs in `app/jobs/scheduled/` (e.g. `detect_crawler_pageviews.rb`, `every 10.minutes`) show the pattern.
- **Rule evaluation**: a rule fires once per ticket per status entry. It is skipped for tickets already Solved or Closed (spec edge case). A rule whose macro was deleted is marked `needs_attention` and an agent-only note is added (spec edge case).
- **Timezone**: 24/7 clocks (spec, Assumptions, *Beta SLA*).

## R9. Inbound file downloads

- **Decision**: after the reply is created, `Jobs::Regular::SupportDeskFetchLinkedFile` downloads each trusted link (max 250 MB, FR-027). It runs with `FinalDestination` (R0.2 option) and writes to a temporary file. On success it calls `UploadCreator` (`lib/upload_creator.rb`) owned by the email's sender (FR-033) and attaches the upload to the reply. On failure it adds an agent-only note (FR-031).
- **Retries**: the first attempt runs immediately. Retries are enqueued with `enqueue_in` at 5 and 30 minutes after the first attempt (FR-031). A partial download is discarded and counted as a failure (spec edge case).
- **Redirects**: at most a small fixed number of hops (spec, Assumptions). Every hop is validated with `FinalDestination.new(url).validate_uri` (CLAUDE.md, SSRF).
- **Non-file responses**: a response that is not a file, such as an HTML login page, is refused and recorded as a failure (spec edge case). Content type and magic bytes are checked before attaching.
- **Shipped trusted hosts**: the list in FR-028 is a constant in `lib/support_desk/trusted_hosts.rb`. Lead additions are stored in `support_desk_trusted_hosts` with `allow_private = true`.

## R10. Portal sign-in and sessions (separate from forum sessions)

- **Decision**: a portal sign-in link is a random token. Only `SHA256` of it is stored (`support_desk_sign_in_links.token_digest`), so stored data cannot be used to sign in (spec entity, *Portal Sign-in Link*). Links are single use and expire after 30 minutes. A consumed link works from any browser (spec edge case).
- **Session**: a portal session is a random token in an HTTP-only, same-site cookie named separately from the forum's `_t` cookie. Only its digest is stored in `support_desk_portal_sessions`, which lasts 30 days (FR-035). The portal never writes to the forum session, so the forum treats the visitor as anonymous (FR-036).
- **Anti-enumeration** (FR-034, SC-007): the sign-in request returns the same response and takes the same time whether or not the email has tickets. The sign-in email is enqueued in both cases, and only the enqueued job differs. Rate limiting uses Discourse's `RateLimiter` per IP and per email.
- **Rejected alternatives**: reusing `EmailToken`/`email_login_code` for the portal. They create forum sessions, which FR-036 forbids.

## R11. Portal rendering and the forum shell

- **Finding**: the forum's Ember application boots for anonymous visitors and includes forum UI, so a portal page under the forum shell would show forum interface (FR-036).
- **Decision**: the portal is a standalone page. Its controller does not inherit the forum's session or user tracking, and it renders a plugin-owned layout that loads a plugin-owned client bundle. All portal screens render from the JSON contract in `contracts/portal-api.md` (FR-040). The exact mechanism for loading a standalone client bundle outside the forum shell is the spike in the plan's risk list.
- **Caching** (spec, Assumptions, *Portal freshness*): the static shell and sign-in page may be cached publicly for up to 60 seconds. Ticket lists and ticket pages are per-person and are served with `Cache-Control: private`, so the shared cache never holds another person's tickets.
- **Verify**: the anonymous-session and active-user counters. `lib/middleware/request_tracker.rb` and `lib/middleware/anonymous_cache.rb` must skip portal paths. This is checked in a spike.

## R12. Rating links and state changes

- **Spec**: FR-044 and US8 describe a one-click Good or Bad rating.
- **Constraint**: CLAUDE.md requires POST for state-changing requests.
- **Decision**: the solved email links to a landing page. The landing page shows Good and Bad buttons that POST the rating, along with an optional comment field. The link carries a signed, per-ticket, per-person token with an expiry. The rating is recorded only on POST. This is one click from the page the link opens, but it is two clicks from the inbox.
- **Recorded conflict**: the spec's "one-click" wording and CLAUDE.md's POST rule do not fully agree. CLAUDE.md wins. Product should confirm before beta.

## R13. Transcript attachment size

- **Decision**: the customer transcript is attached when it is smaller than `SiteSetting.email_total_attachment_size_limit_kb` (`config/site_settings.yml:2520`, a file-size setting where 0 means no limit, capped at 50 MB). Otherwise the solved email links to the transcript through the portal (spec, Assumptions). Note that the setting caps the total of all attachments in one email, so the transcript check must account for other attachments on the same email.

## R14. JSON:API Kit

- **Finding**: `CODEOWNERS` lists the JSON:API Kit (`lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb`) under `@Flink`.
- **Decision**: the desk API (FR-052) and portal JSON (FR-040) use ordinary plugin controllers, not the Kit. The plan needs no change to the Kit, so no Kit owner approval is required.
- **Rationale**: the desk API is small and needs plugin-specific scopes. Using the Kit would require a framework change, which is out of scope here.

## R15. API key scopes

- **Decision**: register the desk resources with `add_api_key_scope(:support_desk_tickets, :read)` and `:write` (`lib/plugin/instance.rb:1181`). FR-052 says access follows the read and write permissions of the API key, and these scopes do that.

## R16. Plan gating (Business and Enterprise)

- **Finding**: the repository has no plan or entitlement model.
- **Decision**: the feature is gated by a `support_desk_enabled` site setting (default false, FR-053). The Business and Enterprise restriction is enforced by the hosting entitlement, which is outside this repository. The plan records this and does not invent an in-repo plan check.

## R17. Hosting and ops

- **Decision**: the plugin uses Sidekiq jobs for downloads, solved emails and SLA evaluation. No new infrastructure is added. The release-day burst (SC-003) is handled by the portal caching rule in R11 and by keeping email processing off the request path.

---

## Open items carried into the plan

1. Spike: Prawn version, license and footprint (R0.1).
2. Spike: enumerate and test every read path for desk internal notes (R0.3). **Highest risk.**
3. Spike: standalone portal client bundle outside the forum shell (R11).
4. Spike: confirm the anonymous-session and request-tracker exclusions (R11).
5. Review: the core `FinalDestination` per-request exemption (R0.2) and the authentication requirement for commands (R2).
6. Product: the rating interaction (R12) and the customer-transcript omission of internal notes (spec, Assumptions).
