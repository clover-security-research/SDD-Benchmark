# Research: Support Desk

**Feature**: 001-support-desk | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This file resolves every open technical question for the plan and records where the
spec's assumptions do not match the repository. Each entry follows Decision / Rationale /
Alternatives considered.

Code references are repository-relative and were checked against the working tree on
branch-less checkout at `b69b9c02e63`.

---

## R1. Where the feature lives: a plugin, not core

**Decision**: Build the feature as a Discourse plugin, `plugins/discourse-support-desk`,
gated by one site setting `support_desk_enabled` (default `false`). Core changes are limited
to a small number of documented seams (see R2, R4, R6). The JSON:API Kit is not changed.

**Rationale**:
- Every other large optional feature in the repo that extends the group inbox or threads is a
  plugin (`plugins/discourse-assign`, `plugins/discourse-solved`, `plugins/discourse-zendesk-plugin`).
  Plugins have `enabled_site_setting`, `reloadable_patch`, `add_to_class`, and
  `register_api_key_scope_mapping`, which cover what this feature needs.
- The spec requires the feature to be off by default and to be removable without leaving
  core in a changed state (spec Edge Case: "Feature disabled after desks exist").
- `CODEOWNERS` lists the JSON:API Kit under `@Flink`. This plan does not need to change the
  Kit. Portal and agent JSON are served by ordinary controllers and serializers (see R9).
  If implementation finds that the Kit must change, stop and contact `@discourse/dev-xp`
  as CLAUDE.md requires.

**Alternatives considered**:
- *Core feature.* Rejected: it would ship the feature to every site, and the spec makes it a
  hosted-plan feature with a site setting.
- *Separate service outside Discourse.* Rejected: the spec requires the ticket to share message
  history, search and assignment with the group conversation, which only Discourse holds.

**Hosted-plan gating**: The spec requires availability on Business and Enterprise hosted plans
(FR-044). Plan entitlement is a hosting-side concern, not something this repository can
enforce. The plugin exposes only `support_desk_enabled`. Hosting decides who can turn it on.
This is recorded as an open item for the hosting team, not as code.

---

## R2. Group inbox integration: subject references and agent commands

**Decision**: Hook into the existing group-inbox path by prepending to `Email::Receiver` in a
`reloadable_patch` (same pattern as `plugins/discourse-assign/plugin.rb`). The override of
`create_group_post` checks whether the destination group has a desk. If it does, the desk
router runs. Otherwise `super` is called and behaviour is unchanged.

**Facts verified in the repository**:
- `lib/email/receiver.rb:1011` `process_destination` routes group destinations to
  `create_group_post` (`:1069`).
- `create_group_post` already matches replies by `Message-ID`/`In-Reply-To` through
  `IncomingEmail` and `EmailLog`, then falls back to a new PM (`create_topic` with
  `is_group_inbox_message:`). This is the reply-header half of FR-008.
- `Email::Receiver#group_incoming_emails` (`:1390`) and `sent_by_group_mailbox?` (`:1405`)
  already prevent the group's own address being treated as a sender.
- `add_other_addresses` (`:1799`) already enforces `SiteSetting.maximum_staged_users_per_email`
  (`config/site_settings.yml:2415`). FR-013's cap reuses this and needs no new setting.
- `find_or_create_user` (`:928`) creates staged accounts when `enable_staged_users` is on. FR-007
  reuses it.
- `select_body` and the elided-text logic (`:539`+) already strip quoted replies. Command parsing
  runs on that trimmed body, so quoted commands are ignored (spec Edge Case, FR-011).

**Precedence rule for matching (new, decided here)**: For an inbound email on a desk group:
1. If the subject contains a reference for this desk (first match in the subject, this desk's
   prefix only) and that ticket exists on this desk, add the email to that ticket.
2. Else if the reply headers match a ticket on this desk (existing `IncomingEmail`/`EmailLog`
   lookup, restricted to the desk's topics), add to that ticket.
3. Else open a new ticket.

**Rationale**: The subject is an explicit customer statement ("this is about SD-42"). Headers
are sometimes stripped or wrong (forwarding, mail-client bugs). Putting the subject first means
the customer's intent wins over a stale header. Spec FR-008 accepts either signal and does not
rank them, so this choice is recorded here for review.

**Alternatives considered**:
- *Headers first.* Rejected: forwarded threads carry headers to an unrelated ticket.
- *Add a modifier seam in core `create_group_post`.* Viable and less brittle. Not chosen for the
  first increment because the prepend pattern already exists and needs no core change. If the
  prepend proves fragile in the Phase 0 spike (for example when core refactors `create_group_post`),
  replace it with a `DiscoursePluginRegistry.apply_modifier` call in core. That is a small change.

**Agent detection**: The sender is an agent or lead when `User#in_any_groups?` is true for the
desk's agent or lead group. This uses the same membership check as the rest of core. Membership
changes take effect immediately (spec Assumptions).

**Spike result (T006, Phase 1)**:
- *Prepend is stable.* `create_group_post` is public (`lib/email/receiver.rb:1069`, above the
  `private` keyword at `:1899`), has one caller (`process_destination`, `:1021`), and no core or
  plugin code overrides it. The prepend stays. No core seam is needed now.
- *Outgoing-subject hook exists.* `DiscoursePluginRegistry.apply_modifier(:message_builder_subject,
  subject, opts, to)` (`lib/email/message_builder.rb:162`) runs for every subject MessageBuilder
  builds. Core has no group-inbox acknowledgement email (no match for "acknowledg" in `app/mailers`
  or `lib/email`), so the desk's own mailer sets its subject directly. The modifier is the hook for
  any core-built mail that needs the reference (T045). Core subject logic is not changed.
- *Gap found: `create_group_post` is not the only group-inbox path.* Mail sent to a reply-key
  address (`PostReplyKey`) goes to `create_reply` (`receiver.rb:1044`, `:1057`) and never reaches the
  prepend. Such a reply still lands on the right topic, but subject matching, new-ticket routing and
  agent commands (`#status`, `#macro`) do not run on it. **PENDING** a decision from the spec owner:
  either state in `contracts/email-interface.md` that commands apply only to group-address mail, or
  extend the seam to the public `process_destination` (`receiver.rb:1011`). Not changed in tasks.md.

**US1 implementation notes (T041 to T047)**:
- The desk path returns the posted record, because core's `process!` returns the value of `create_group_post`.
- Subject and header matches use `SupportDesk::RouteInboundEmail`. Reply access is granted to a sender who is not already on the topic only when the group allows unknown-sender replies, as core does. A guessable ticket number in a subject must not expose the conversation.
- No core acknowledgement email exists, so no acknowledgement is sent in US1. T045 sets the outgoing subject through `message_builder_subject`, so any mail the desk or core builds for a ticket topic carries `[SD-1]`.
- Gap, not fixed in US1: the linked-ticket first message does not carry the old reference (contract section 6, US7 #5, T123).
- Still open: the reply-key path (`create_reply`) skips the prepend. See the spike note above.

---

## R3. Ticket numbering

**Decision**: Each desk row holds `next_ticket_number`. A ticket number is assigned with one
atomic statement, `UPDATE support_desk_desks SET next_ticket_number = next_ticket_number + 1
WHERE id = ? RETURNING next_ticket_number - 1`, inside the ticket-creation transaction. A unique
index on `(desk_id, number)` is the backstop.

**Rationale**: Numbers must be gapless in order of creation, never reused, and unique under
concurrent email (spec FR-002, SC-011). The single `UPDATE ... RETURNING` takes a row lock and
is simple. A PostgreSQL sequence per desk is not practical, because desks are created at run time.

**Bulk conversion (FR-004, SC-011)**: A job walks the group's private-message topics in
`created_at` order, in batches of 100, and assigns numbers in that order inside one transaction
per batch. It sends no customer email. Conversion is idempotent: a topic that already has a
ticket is skipped.

**Alternatives considered**: UUIDs with a display-only short code. Rejected because the spec
requires sequential numbers starting at 1.

---

## R4. Internal notes and visibility (highest-risk item)

**Decision**: Store internal notes as `Post` rows with `post_type = Post.types[:whisper]` on the
ticket's topic. Add a desk-specific visibility rule for those posts: only agent, lead, and site
admin viewers can see them, on desk topics only. Also mark the post with a plugin post custom
field, `support_desk_internal_note = true`, so the rule is explicit and auditable.

**Facts verified**:
- Core visibility for whispers is based on `Topic.visible_post_types(viewed_by)`
  (`app/models/topic.rb:585`). It includes whispers when `viewed_by.whisperer?`. Whisperers are
  members of `SiteSetting.whispers_allowed_groups` (`config/site_settings.yml:467`), which is
  staff by default.
- `Guardian#can_see_post?` (`lib/guardian/post_guardian.rb:331`) and `visible_post_types` (`:519`)
  use the same rule.
- `Post.with_visible_post_types` (`app/models/post.rb:128`) and the
  `q.where.not(post_type: whisper) unless user.staff?` branch at `:141` are used in several
  read paths.

**Conflict with the spec**: FR-016 says internal notes are visible only to agent and lead
groups, and "site-wide whisper settings MUST NOT change". Core whisper visibility would show
notes to every whisperer on the site, including staff who are not on the desk. So the
built-in whisper rule cannot be used as is.

**Design**:
- Prepend `Guardian` (plugin `reloadable_patch`) so `can_see_post?` returns false for a desk
  internal note unless the viewer is an agent, lead, or admin of that desk. Non-desk whispers are
  unchanged.
- Prepend `Topic.visible_post_types` / the relevant scopes only where needed, so that
  search, `TopicView`, post serializers, exports and notifications all respect the same rule.
  Add a visibility test for each read path (SC-005).
- Customer-facing code (portal, solved emails, participant emails, customer transcript,
  `PostAlerter`) excludes all whisper posts unconditionally. Core already skips whispers for
  alerts (`lib/post_creator.rb:484`, `:532`).

**Risk**: This is the main place a leak can happen. Every post read path must be audited
(R12 covers the test plan). The core `Topic.visible_post_types` rule is wider than the desk
rule, so a missed path would let a non-desk whisperer see a note.

**Read paths not yet covered (T038, for the T156 gate)**:
- The desk rule is in `Guardian#can_see_post?` only. `TopicView` and `PostSerializer` do not call it, so they still apply the core whisper rule. A non-desk whisperer, or a desk agent who is not a whisperer, gets the wrong answer on those paths.
- The T038 spec has pending examples for both paths (`spec/visibility/internal_note_visibility_spec.rb`). They must be replaced with real assertions when T156 adds the hook.

**Status after Phase 12 (T156): implemented by reading, not executed. The SC-005 gate is NOT claimable.**
`bin/rspec` cannot run in this environment, so `spec/visibility/internal_note_visibility_spec.rb` has not
passed. The rule lives in `lib/support_desk/note_visibility.rb`. Seams, all registered in `plugin.rb`:
- `Guardian#can_see_post?` (existing) and `Guardian#filter_visible_posts` (new, covers `Post.secured`).
- `TopicView#filter_post_types` and `TopicView#post_counts_by_user`: replace core's type filter, so desk staff see
  notes even when they are not whisperers, and note authors are left out of participant counts for everyone else.
- `Search#posts_query`: narrows results. Desk staff who are not whisperers do not get notes in search (under-share, accepted).
- `Post.for_mailing_list` (singleton prepend): digests to non-desk staff no longer carry notes.
- `Topic.with_post_keywords` (singleton prepend): notes are excluded from topic-list keyword matching for everyone,
  because that scope has no viewer.
- Post JSON uses `Guardian#can_see_post?` through `ensure_can_see!`.
- Customer paths read `Ticket#public_posts` (portal, participant email, solved notice) or `TranscriptPdf` with notes excluded.

Not reviewed, so a residual risk: `Post.with_visible_post_types` callers outside topic keyword search (for example
`reviewable_post_scope`, flagged posts), post revisions, and any core export. A flagged note could reach a
non-desk whisperer through the review queue. Check these before enabling the feature.

**Alternatives considered**:
- *A new post type in core.* Cleanest, but changes the core `Post.types` enum, which affects
  every consumer. Rejected for v1. Raise it with core owners if the audit finds too many paths.
- *Separate `support_desk_notes` table.* Would not share message history, search or export with
  the conversation, which the spec requires (Key Entities, Ticket).

---

## R5. Transcript PDF (spec assumption is incorrect)

**Decision**: Add a PDF writer dependency through the plugin and build a single transcript layout
with two content rules (FR-036). Candidate: `prawn` (pure Ruby, no headless browser). Adding it
requires a dependency review before merge.

**Facts verified**:
- The spec's Assumptions say "Existing email delivery and the existing site transcript/PDF output
  capabilities are reused". **This is not true of this repository.** A search of `app/`, `lib/` and
  `Gemfile`/`Gemfile.lock` finds only `pdf-reader` (a reader, used for oneboxes). No PDF writer,
  headless-browser renderer, or transcript export exists in core.
- `lib/onebox/engine/pdf_onebox.rb` reads PDFs for previews. It does not generate them.

**Consequence**: The transcript work is larger than the spec assumes. It is not a reuse task. It
adds a gem and a renderer. The spec's Assumptions section should be corrected by the spec owner.
Logged as an open item.

**Rationale for prawn**: No browser or external process, so it is easy to run in the Sidekiq
worker and easy to test. The layout is simple (headings, author/timestamp lines, text, links),
which suits it.

**Alternatives considered**:
- *Headless Chrome/wkhtmltopdf.* Rejected: adds an external process to hosted workers and is a
  larger operational change.
- *Send HTML instead of PDF.* Rejected: the spec fixes the attachment as a PDF (Q4).

**Spike status (T010)**: **PENDING.** Dependency-owner approval for `prawn` has not been obtained.
Nothing in the repository records an approval, and none is assumed. The gem is not in `Gemfile` or
`Gemfile.lock`. Tasks T064 and T126 are blocked from merging until approval is recorded here.

**Implementation note (T064, Phase 4)**: `gem "prawn", "2.5.0", require: false` is declared in
`plugins/discourse-support-desk/plugin.rb`, and `lib/support_desk/transcript_pdf.rb` requires it.
`Gemfile.lock` has not been regenerated. **Merge is blocked** until the dependency owner approves
`prawn` and this section records the approval. If approval is refused, drop the declaration and
choose another renderer before T064 and T126 merge.

---

## R6. Linked-file fetching and private hosts (security-sensitive)

**Decision**: Fetch linked files in a job with a manual redirect loop. Each hop is validated
before connecting. The desk's trusted host list is the only allowance that can reach a private
address. Private targets reached by redirect are refused unless their host is on the same
desk's trusted list. Maximum size is 250 MB, enforced while streaming.

**Facts verified**:
- `lib/final_destination.rb` blocks disallowed IPs at connect time (`SSRFDetector`), so private
  addresses are refused. `FinalDestination#initialize` (`:43`) has no option to allow a private
  host for one call. The only existing allowance is `allowed_internal_hosts`, and it is limited to
  S3 endpoints (`:448`-`:458`).
- CLAUDE.md requires outbound requests to user-supplied URLs to go through `FinalDestination::HTTP`
  and requires validation of every redirect hop with `FinalDestination.new(url).validate_uri`.
  It also forbids disabling TLS verification.

**Design**:
- Use `FinalDestination` for every hop: `validate_uri`, then connect via `FinalDestination::HTTP`.
  Do not bypass its checks.
- For a desk's own trusted host that resolves to a private address, the spec needs a narrow
  allowance (FR-025). Implement it as a documented option on `FinalDestination` used only by this
  feature (`allowed_private_hosts:`), so the allowance is explicit. Do not loosen the default
  behaviour. **This change touches a core SSRF control and needs security review before merge**.
  The spec already calls for that review at the plan stage.
- Redirect rule: a hop to a public host is allowed (share links go to CDN hosts). A hop to a
  private address is allowed only if that exact host is on the desk's trusted list (spec Edge
  Case).
- Timeouts and TLS verification use `Net::HTTP` defaults set before the connection, as CLAUDE.md
  requires.

**Alternatives considered**:
- *Let each trusted host bypass FinalDestination.* Rejected: a second, weaker fetch path is the
  kind of gap SSRF reviews exist to catch.
- *Fetch on a separate worker with no internal network access.* Deferred: a stronger isolation
  option for on-premises hosts. Raised in the security review, not built in v1.

**Spike status (T009)**: **PENDING.** The security review of the `FinalDestination` private-host
option and the per-hop redirect rule has not been obtained. No reviewer decision is recorded, and none
is assumed. Facts from the repository for the reviewer: `FinalDestination#initialize` (`lib/final_destination.rb:43`)
has no per-call private-host allowance. The only allowance is `allowed_internal_hosts`, limited to S3
endpoints (`:448`-`:451`). Tasks T136 and T137 are blocked from merging until the review is recorded
here. Their implementation may proceed.

**Implementation status (T136, T137)**: Implemented, not merged. **Merge is blocked** until the T009
review above is recorded. T009 is not approved here.
- T136 (`lib/final_destination.rb`): the `allowed_private_hosts:` key in the options hash, read from
  `opts` so existing braceless callers are unaffected. An allowed host resolves to a pinned address
  that excludes loopback, unspecified and link-local ranges and still honours `blocked_ip_blocks`.
  Without the key, behaviour is unchanged. Added `connection_options` for `FinalDestination::HTTP.start`.
- T137 (`lib/support_desk/linked_file_fetcher.rb`): each hop calls `FinalDestination.new(url,
  allowed_private_hosts: desk_trusted_hosts).validate_uri`, then connects via `connection_options`.
  A private target not on the desk's list fails the connection's address check.

---

**Security review record (T162, Phase 12): PENDING.** No review has taken place. No reviewer has approved
the `FinalDestination` change, the redirect rule, or the private-host allowance. Nothing in this repository records
an approval, and none is assumed. T136 and T137 stay unmerged.

Confirmed by reading the code (this is not the review):
1. `allowed_private_hosts:` is read in one place (`lib/final_destination.rb`). Its only caller is
   `SupportDesk::LinkedFileFetcher#request`, which passes the desk's `trusted_file_hosts`. The allowance is limited to
   desk trusted hosts.
2. Every hop calls `FinalDestination.new(...).validate_uri` and then connects with `connection_options`. A redirect to a
   private host is refused unless that host is on the same desk's list.
3. Loopback, unspecified and link-local ranges, and `blocked_ip_blocks`, still apply to the pinned address.

Questions for the reviewer:
a. `pinned_address` does a DNS lookup on every call. `validate_uri` and `connection_options` each call it, so the address
   checked can differ from the address connected to (DNS rebinding window). Resolve once per hop and reuse it.
b. Confirm `FinalDestination::HTTP` with `ipaddr:` keeps certificate verification and the correct SNI and Host header on HTTPS.
c. `trusted_file_hosts` is editable by leads (`can_manage_support_desk_settings?`, `UpdateDesk`). A lead can add an internal
   hostname, and the allowance then reaches that private address. Decide whether an admin must approve these hosts.
d. Hostname validation (`Desk::TRUSTED_HOST_FORMAT`) rejects IP literals, but it does not stop a hostname that resolves to
   a private address. That is the case the allowance exists for, so (c) is the real decision.

## R7. Portal sessions and sign-in links (kept separate from forum auth)

**Decision**: The portal has its own tables and its own cookie. Sign-in links use a new
`support_desk_portal_tokens` table, not `EmailToken`. Sessions use `support_desk_portal_sessions`.
The portal never calls the forum login path.

**Facts verified**:
- `EmailToken.scopes` is a fixed enum in core (`app/models/email_token.rb:41`:
  signup, password_reset, email_login, email_update). A plugin cannot add a scope without changing
  core.
- Forum sessions are keyed on the user session. The portal must not set it (FR-032).

**Design**:
- Token: 32 random bytes, stored as a SHA-256 hash. Expires after 30 minutes. Single use: consumed
  with `UPDATE ... WHERE consumed_at IS NULL RETURNING`. Requests are rate-limited per email and
  per IP with `RateLimiter`.
- Session: cookie `_support_desk_portal` holding a random token whose hash is stored. HttpOnly,
  Secure, SameSite=Lax. Expires after 30 days. Stored per desk.
- Unknown addresses get the same response as known ones. No email is sent (FR-028).
- The portal controllers inherit from `ApplicationController` but skip forum session handling. They
  do not call `current_user` for portal authorization, do not create `UserVisit`/active-user
  records, and do not render forum layout or preloaded forum data. Tests assert this (US5 #8).

**Open verification**: confirm in the Phase 0 spike that a plugin controller can skip the forum
layout and active-user tracking without patching core. If not, the minimal fix is a core option on
the controller, which needs a separate decision.

**Spike result (T007, Phase 1)**: achievable **without a core change**.
- *Layout.* `layout :set_layout` (`app/controllers/application_controller.rb:71`) can be overridden in
  a plugin subclass. `plugins/blog/app/controllers/blog/articles_controller.rb:15` does this.
- *Preloading.* `preload_json` (`application_controller.rb:708`) sets `@_preloaded`. Skipping it is an
  established pattern (for example `plugins/blog/app/controllers/blog/articles_controller.rb:9`).
- *Active-user tracking.* `last_seen_at` is written only in
  `Auth::DefaultCurrentUserProvider#current_user` (`lib/auth/default_current_user_provider.rb:266`-`:276`),
  and only when `current_user` is evaluated. Three core paths evaluate it:
  `set_current_user_for_logs` (`application_controller.rb:40`, `:429`), the 404 handler
  (`application_controller.rb:390`), and the redirect and clear-notification callbacks. `UserVisit`
  rows are written only by topic and user-profile actions (`topics_controller.rb:1523`,
  `users_controller.rb:2459`), not by generic controllers.
- *Middleware.* The overload check reads the current user only for API credentials
  (`lib/middleware/overload_protections.rb:36`). `Middleware::RequestTracker` reads the auth cookie
  to choose aggregate page-view counters (`lib/middleware/request_tracker.rb:109`-`:135`). It does not
  write `last_seen_at`.
- *Error pages.* The 404 handler chooses the `no_ember` layout when `@_preloaded` is unset
  (`application_controller.rb:400`). That layout renders the forum header partial
  (`app/views/layouts/no_ember.html.erb:38`). Portal error pages therefore need their own handling.
  Verify in the portal request specs.

**Decision for the portal base controller (plugin code only)**:
1. Use a plugin layout that contains no forum chrome.
2. `skip_before_action :preload_json, :set_current_user_for_logs`.
3. Override `current_user` to return `nil` in the portal base controller. Every path in the controller,
   including the 404 handler and `guardian`, is then anonymous, and no `last_seen_at` write occurs.
4. Request specs assert that `last_seen_at` and `user_visits` are unchanged and that no forum markup
   appears (US5 #8).

**Residual (no core change proposed)**: the aggregate page-view counters can still count a portal page
view as logged-in when the browser also holds a forum cookie. No per-user record is written. The
privacy or security reviewer should confirm this is acceptable. **PENDING** that confirmation.

---

## R8. Portal UI: standalone server-rendered pages

**Decision**: The portal is server-rendered ERB pages in the plugin, with a small stylesheet. It
does not load the forum Ember application. Each page is rendered from the same serializer hash
that the JSON endpoint returns (FR-031), so the two cannot drift.

**Rationale**:
- The spec forbids forum interface for portal visitors (FR-032, US5 #8). The Ember app shell is
  forum chrome and loads forum session state. A standalone page avoids both.
- SC-004 needs p95 under 300 ms for portal loads during a 1,400-notice wave. Server-rendered pages
  with one query are simpler to meet that target than a JavaScript shell.
- FR-031 is satisfied by construction: the HTML is built from the JSON data.

**Deviation from CLAUDE.md**: CLAUDE.md asks for UI built from ui-kit primitives. Those primitives
are Ember components, and the portal cannot use the forum Ember app. The portal is therefore an
explicit exception. Agent-side UI (sidebar, composer, admin/lead screens) does follow
ui-kit and FormKit rules. The user should confirm this exception.

**Alternatives considered**:
- *Plugin Ember route inside the forum app.* Rejected: shows forum chrome, and loads session
  state that the spec forbids.
- *A second Ember app.* Rejected: a large new build surface for a small page set.

---

## R9. Machine-readable API shape

**Decision**: Agent and portal APIs are ordinary Rails controllers that render through
`ActiveModel::Serializer`-style serializers in the plugin (the same pattern used by
`plugins/discourse-assign`). They are not JSON:API Kit endpoints.

**Rationale**: The Kit is owned by `@Flink` (CODEOWNERS, "JSON:API Kit" section). The task does not
need changes to the Kit, and CLAUDE.md forbids framework changes without owner approval. Ordinary
controllers and serializers are enough.

**API permissions (FR-043)**: Register two API key scope mappings with
`register_api_key_scope_mapping` (plugin instance, `lib/plugin/instance.rb:1182`): one for read
actions and one for write actions. Read and write are controlled separately.

---

## R10. SLA sweep and auto-close

**Decision**: A scheduled job `Jobs::Scheduled::SupportDeskSweep`, declared with `every 10.minutes`
(same as `plugins/automation/app/jobs/scheduled/discourse_automation/stalled_wiki_tracker.rb:6`),
evaluates SLA rules and closes tickets. Each ticket is locked (`FOR UPDATE SKIP LOCKED`) and
rechecked before any change. This keeps a reopened ticket from being auto-closed (spec Edge Case).

**SLA due time (FR-040)**: The spec does not define the policy. Decision: the desk policy is
`sla_policy` JSON with a due-hours value per priority, defaulting to Low 72, Normal 24, High 8,
Urgent 4. Due time = assignment-independent creation time + value, recalculated on priority change.
These defaults are proposals for the lead to change. They are not from the spec.

**Alternatives considered**: `discourse-automation` for SLA rules. Rejected for v1: its triggers
and scripts are a separate admin surface, and the spec's SLA rule is tied to desk macros. Revisit
if automation already covers this.

---

## R11. Macros: one applier, four callers

**Decision**: A single service object, `SupportDesk::ApplyMacro` (Service::Base, per
`discourse-service-authoring`), runs the actions in order. Four callers use it: the composer
endpoint, the email command `#macro`, the ticket macro API, and the SLA sweep. The SLA sweep passes
the `system` actor (spec US4 #4). Results are identical across paths (SC-008).

**Facts verified**: `Group#staff?` checks membership of `STAFF_GROUPS` by name
(`app/models/group.rb:1017`). Automatic (built-in) groups are `Group::AUTO_GROUP_IDS`
(`app/models/group.rb:128`-`:142`). Both filter the "add requester to group" picker (FR-020).

**Edge cases from the spec**: a no-op group add is not an error; an unchanged status records no
event but still runs the reply and other actions; an unknown placeholder is left as typed with an
agent note; macros keep working after their creator leaves (`created_by` is informational only).

---

## R12. Testing approach

**Decision**:
- RSpec, under `plugins/discourse-support-desk/spec`. Use `.skills/discourse-writing-rspec-tests`.
  Run with `bin/rspec plugins/discourse-support-desk/spec`.
- Email routing: fixture-based `Email::Receiver` specs, covering each US1 scenario and each edge case.
- Visibility (SC-005): one table-driven spec that seeds a ticket with public replies and notes and
  checks every read path (topic view, post JSON, search, export, portal, solved email, participant
  email, customer transcript) for note leakage.
- Macros (SC-008): one spec that runs the same macro through all four callers and compares the
  resulting state.
- Linked files: specs with stubbed HTTP, covering trusted, untrusted, redirect-to-private, size cap
  and retries.
- Frontend: QUnit tests under `plugins/discourse-support-desk/test/javascript`, run with
  `bin/qunit`. Use `.skills/discourse-writing-js-tests`.
- Lint: `bin/lint --fix` on changed files before handoff.

---

## R13. Staff action log and search

**Decision**:
- Desk creation and agent/lead group changes call `StaffActionLogger#log_custom`
  (`app/services/staff_action_logger.rb:67`) with a plugin custom type. This meets FR-044.
- Ticket references are searchable without changing topic titles. The reference is stored on the
  ticket, and the search indexing hook adds it to the topic's search text. The Phase 0 spike must
  confirm the hook; if it is missing, the fallback is to keep the reference in the first post's
  indexed text.

**Spike result (T008, Phase 1)**:
- *The topic-level hook does not accept extra text.* `SearchIndexer.update_topics_index`
  (`app/services/search_indexer.rb:182`-`:191`) takes only the title and the cooked first post, and it
  has no modifier. A `register_search_index` handler for `Topic` would replace core topic indexing
  (the handler returns early at `search_indexer.rb:301`-`:304`), so it is not additive.
- *Working hook: the post-index modifier.* `DiscoursePluginRegistry.apply_modifier(:post_search_index_text,
  text, post_id, cooked, locale)` (`search_indexer.rb:202`-`:210`) appends extra text to each post's
  indexed body. `plugins/discourse-ai/plugin.rb:347` already uses it. Topic search runs over
  `post_search_data`, so the desk reference appended to the first post's indexed text is searchable.
  This is the fallback R13 named.
- *Requirements for the implementation.*
  1. The reference can be assigned after the first post is indexed (ticket creation for an existing
     conversation, bulk conversion). Call `SearchIndexer.queue_post_reindex(topic_id)`
     (`search_indexer.rb:268`-`:278`). It sets `version` to 0, and the reindex job reloads rows whose
     version differs from `POST_INDEX_VERSION` (`app/jobs/scheduled/reindex_search.rb:158`-`:175`).
  2. The modifier receives only `post_id`, so the callback must look up the desk ticket for the
     post's topic with one indexed query. It runs for every post.
  3. Search tokenisation of `SD-42` (hyphen handling in the tsquery) must be tested. Not verified here.
- *US1 implementation (T046)*: `SupportDesk::SearchText` appends the reference through one query per post. `CreateTicket` calls `SearchIndexer.queue_post_reindex(topic_id)` after the number is assigned. Tokenisation of `SD-42` is still untested, because no Postgres is available in this environment.
- *Decision*: use `post_search_index_text`, registered in `plugin.rb`. T046 is updated to match.

---

## Spec conflicts and gaps raised by this research

| # | Spec statement | Repository fact | Resolution in plan |
|---|---|---|---|
| C1 | Transcript PDF reuses existing site PDF output (Assumptions, Dependencies) | No PDF writer exists in core or `Gemfile` (R5) | Add a PDF writer through the plugin; dependency review needed. Spec owner should correct the Assumption. |
| C2 | Internal notes use site whisper rules | Core whisper visibility includes all whisperers (R4) | Desk-specific visibility rule on desk topics only. Highest-risk item. |
| C3 | Trusted hosts may resolve to private addresses (FR-025) | `FinalDestination` blocks private IPs with no per-call allowance (R6) | Narrow, documented allowance; security review before merge. |
| C4 | Constitution principles apply | `.specify/memory/constitution.md` is still the unfilled template | No constitution gates can be evaluated. Gates are taken from CLAUDE.md instead (see plan Constitution Check). |
| C5 | Feature available on hosted plans | Not enforceable in this repository (R1) | Hosting-side. Plugin exposes only the site setting. |

## Items not verifiable from the repository alone

Resolved by the Phase 1 spike: prepend stability and the subject hook (R2, T006), the portal layout
path (R7, T007), and the topic search hook (R13, T008). Still open: the reply-key gap (R2), the
`FinalDestination` review (R6, T009), and the `prawn` approval (R5, T010).

- Whether a plugin controller can skip the forum layout and active-user tracking without core
  changes (R7). Verify in the Phase 0 spike.
- Whether the search indexing hook for topics accepts extra text (R13). Verify in the spike.
- Whether `Email::Receiver#create_group_post` is stable enough for a prepend (R2). Verify in the
  spike.

---

## Phase 12 record (T156 to T165 and known gaps)

Environment for this pass: no Ruby, Bundler, Postgres, Redis or `node_modules`. Nothing in this section was executed.
Every result below comes from reading code or from the static checks named here.

### T161: migration review (`.skills/discourse-migration`)

Passes: all eight migrations (T011 to T018) use `change`, `ActiveRecord::Migration[8.0]` and `# frozen_string_literal`. None
writes rows, calls application code, drops anything, or disables the DDL transaction. Indexes required by T012, T013, T017 and
T018 are present (the `requester_id`, `user_id` and `token_hash` indexes come from `t.references` and `unique: true`).

Open, not changed (owner decision):
1. **Foreign keys.** All eight migrations add FKs. The skill's default is no FKs. data-model.md lists them column by column,
   so they are kept. Risk: the plugin registers no user-destroyer hook, so deleting a user who is a requester, participant,
   assignee, event actor or macro author is likely to fail with an FK error. Verify, then choose between a
   destroyer hook for these tables and dropping the FKs on user columns.
2. **Timestamps.** Versions are hand-set (`20261224120000` to `120007`). The skill says to use the generator. Not renamed here:
   a rename changes versions and cannot be regenerated without Rails. Regenerate before the first ship.

### T162: FinalDestination security review

**PENDING.** See the R6 record above. T162 stays unchecked until a review record exists.

### T163: SC-004 load check

**Not run. Unmeasured.** The check needs a running site with Postgres and Redis. What to run, on the staging profile:
1. Create one desk with a portal and 1,400 tickets. Give each two public replies and one internal note, and mark it solved within one hour.
2. Queue `Jobs::SupportDesk::SendSolvedNotice` for each ticket. Record the job queue depth and time to drain.
3. Load the portal ticket list and a ticket page with a signed-in portal session cookie, at the notice rate. Record p95 and
   p50 from the load tool, plus query counts from the logs.
4. Run `EXPLAIN` on the portal query (`Ticket#public_posts`). Its `NOT IN (SELECT post_id FROM post_custom_fields WHERE name = ...)`
   should use `index_post_custom_fields_on_name_and_value`. Confirm that with the plan.
5. Separately, time `TopicView` on a large desk topic. Phase 12 added the note filter there, and it has not been measured.

Unmeasured: all portal latency, the drain time, and the cost of the new note filters on TopicView, search, the digest and
`Guardian#filter_visible_posts`.

### T164: static pass (lint and tests not run)

`bin/lint` and `bin/rspec` / `bin/qunit` were not run. Static results:
- **Ruby syntax.** No Ruby interpreter here. A block-balance scan of 134 plugin `.rb` files flagged none. The scanner was checked
  on a sample with a missing `end` and did catch it. This is not a parse.
- **Constants.** Every `SupportDesk::*` reference resolves to a class, module or constant assignment in the plugin.
- **Frontend imports.** 125 relative and `discourse/...` imports in the plugin's JS, GJS and TS resolve to existing files, in the
  plugin or under `frontend/discourse`. npm imports (`@ember/*`, `@glimmer/*`, `discourse-i18n`, `qunit`, `ember-cli-htmlbars`)
  were not checked, because `node_modules` is absent.
- **i18n keys.** 122 literal `support_desk.*` references resolve to `server.en.yml` or `client.en.yml`. Five dynamic prefixes
  built by concatenation (`statuses.`, `priorities.`, `linked_files.statuses.`, `macros.action_types.`, `timeline.event_types.`)
  each resolve to a complete group. Not checked: that each dynamic value matches a key.

Specs added in this phase and not executed: `spec/visibility/internal_note_visibility_spec.rb` (rewritten),
`spec/system/agent_sidebar_spec.rb`, `spec/system/portal_flow_spec.rb`, `spec/lib/support_desk/feature_disabled_spec.rb`,
and one example in `spec/services/support_desk/add_participant_spec.rb`.

### T165: quickstart coverage

Checked by reading (code and existing spec exist; results not observed): sections 1 (desk endpoint), 2 and 3 (subject
matching and fixtures), 4 (agent commands), 5 (note endpoint and visibility), 6 (macro parity), 7 (portal request and system
specs), 8 (participant removal, re-add fixed for email), 9 (solved notice, rating), 10 (linked file fetcher), 11 (desk settings
and prefix lock), 12 (conversion service), and the Rollback section (`feature_disabled_spec`).

Needs a running site: every section end to end, including the acknowledgement subject (no core acknowledgement email exists,
see R2), the transcript PDF content, forum-side checks in section 7 (no account created, `current_user` nil, active-user counts),
and the performance check.

### Known gaps from earlier phases

1. **Topic-to-ticket id (fixed).** `plugin.rb` adds `support_desk_ticket_id` to `topic_view` JSON when the setting is on.
   `SupportDesk::Ticket.staff_id_for_topic` returns it only when `can_view_support_desk_ticket?` is true, so customers never receive it.
   The frontend initializer reads it from the topic, so this is a topic attribute, not a `TicketSerializer` attribute.
2. **Agent email with no matching ticket (open question).** `RouteInboundEmail` creates a new ticket for any unmatched sender, with the
   agent as requester. contracts/email-interface.md does not say what an agent email with no matching ticket should do. Sections 1,
   2 and 4 assume a ticket exists, and section 1 step 3 has no sender rule. Decision needed. Options: (a) reject and tell the agent
   with an agent-only reply, (b) treat it as a customer email from the agent's address, which is wrong for a requester, or (c) keep
   the current behaviour and document it. Not changed.
3. **Removed participant re-added by email (fixed).** `AddParticipant` now refuses to re-add a removed participant when there is no
   guardian, which is the email path. An agent or the requester can still re-add one (explicit action). Covered by a new example in
   `add_participant_spec.rb`. Open question: whether the removed person's own email should still be posted as a reply. Access was
   revoked, so the reply path may refuse it. The contract is silent. Decision needed.
