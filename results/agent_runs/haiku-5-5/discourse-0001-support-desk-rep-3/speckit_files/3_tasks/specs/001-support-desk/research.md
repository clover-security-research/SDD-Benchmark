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

---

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

- Whether a plugin controller can skip the forum layout and active-user tracking without core
  changes (R7). Verify in the Phase 0 spike.
- Whether the search indexing hook for topics accepts extra text (R13). Verify in the spike.
- Whether `Email::Receiver#create_group_post` is stable enough for a prepend (R2). Verify in the
  spike.
