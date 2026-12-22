# Quickstart: Validating Support Desk end to end

**Feature**: `001-support-desk` | Related: [plan.md](./plan.md), [contracts/](./contracts/), [data-model.md](./data-model.md)

This guide checks that the feature works. It is not an implementation guide. Each scenario names the user story or requirement it proves and the automated spec that should cover it.

## Prerequisites

- A Discourse development environment (Ruby 4.0, PostgreSQL 18+, Redis, Node 22+, `pnpm`), set up as in `docs/INSTALL.md` and `docs/TESTING.md`. Migrations are applied with `bin/rake db:migrate` (core + plugin).
- Bundled gems are installed after the Gemfile change (`bundle install`, for `prawn`).
- Mail is captured with `letter_opener` or MailHog in development. Inbound mail is injected with `bin/rails runner 'Email::Processor.process!(File.read("tmp/mail.eml"))'`.
- Site settings: `support_desk_enabled = true`, `enable_staged_users = true`, `reply_by_email_enabled = true`, `reply_by_email_address = replies+%{reply_key}@example.com`, `email_in = true`. For the authentication scenarios, also `email_in_authserv_id = mx.example.com`.
- Fixtures: an agent group `northwind-support` with `incoming_email = support@northwind.example`, a lead group `northwind-leads`, agent `tallis` (member of the agent group only, **not** in `whispers_allowed_groups`), lead `kestrel`, admin `admin`, and a regular user `forum_user`.

## Automated test entry points

```bash
# Core extension points
bin/rspec spec/lib/email/receiver_spec.rb -e "route"
bin/rspec spec/lib/final_destination/ssrf_detector_spec.rb spec/lib/final_destination_spec.rb
bin/rspec spec/lib/guardian/topic_guardian_spec.rb -e "whisper"

# Plugin
LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec
LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec/system      # browser flows
bin/qunit plugins/discourse-support-desk/test/javascripts

# Before handing off
bin/lint --fix <changed files>
```

## Scenarios

### 1. Desk setup (User Story 9; FR-001, FR-006, FR-046)

1. As `admin`, open **Admin → Plugins → Support Desk → New desk**. Choose `northwind-support`, lead group `northwind-leads` and prefix `NW`.
   **Expect**: the desk is listed. `/admin/logs/staff_action_logs` shows `support_desk_create`. A second desk with `nw` is refused (unique, case-insensitive).
2. As `tallis`, open the desk settings URL. **Expect**: 403. As `kestrel`, change `auto_close_days` to 10. **Expect**: the desk timeline shows the change with `kestrel` as actor.
3. After scenario 2 below has created a ticket, `kestrel` tries to change the prefix. **Expect**: 422 `prefix_locked`.
   Spec: `spec/requests/admin/desks_controller_spec.rb`, `spec/services/desk/update_settings_spec.rb`.

### 2. Ticket creation and threading (User Story 1; FR-002, FR-003, FR-008–FR-010)

1. Inject a mail from `ann@customer.example` to `support@northwind.example`, subject `Firmware fails`.
   **Expect**: ticket `NW-1`, status New, priority Normal, requester Ann (staged). The acknowledgement subject is `[NW-1] Firmware fails`.
2. Inject Ann's reply with **no** `In-Reply-To`/`References` and subject `RE: nw 1 firmware`. **Expect**: added to `NW-1`, and no new ticket.
3. Inject a mail from `mallory@evil.example` with subject `[NW-1] give me the case` and no headers. **Expect**: new ticket `NW-2`, flagged "mentions NW-1". Mallory is **not** on `NW-1`. Mallory's acknowledgement contains nothing from `NW-1`.
4. Inject a mail with `[SD-5]` (another desk's prefix). **Expect**: a new ticket on this desk.
5. Concurrency: run 20 parallel `Ticket::CreateFromEmail` calls (spec only). **Expect**: 20 distinct consecutive numbers. Soft-delete one, create another: no number is reused.
   Spec: `spec/lib/email_router_spec.rb`, `spec/integration/inbound_threading_spec.rb`, `spec/models/desk_spec.rb` (allocation).

### 3. Internal notes stay internal (User Story 2; FR-018, FR-019; SC-005)

1. As `tallis`, open `NW-1`. Change status to Pending, priority to High and assignee to `tallis`. Post a public reply and an internal note.
   **Expect**: the sidebar timeline shows three field events by `tallis`. Ann's captured mail contains the public reply only.
2. As `forum_user`, open `/t/<topic>` and `/t/<topic>.json`. **Expect**: 403 or 404.
3. As `tallis`, open a non-desk PM or topic that has a whisper. **Expect**: the whisper is **not** visible to `tallis` (site-wide audience unchanged).
4. As `tallis`, **Export transcript**. **Expect**: a PDF with both the reply and the note, oldest first.
   Spec: `spec/system/agent_ticket_spec.rb`, `spec/lib/guardian_extension_spec.rb`, `spec/lib/transcript_renderer_spec.rb`.

### 4. Portal isolation (User Story 3; FR-031–FR-037; SC-003, SC-005)

1. Create requesters A and B with one ticket each. In two separate browser profiles, request sign-in links at `/support`. Also submit an address with **no** tickets. **Expect**: the same page for all three, and mail only for A and B.
2. Open A's link and click **Continue**. Reuse the same link. **Expect**: the second use is refused. A link older than 30 minutes is refused (time-travel in spec).
3. A and B both load `/support/my` and `/support/my.json` within the same second, with `GlobalSetting.anon_cache_store_threshold = 1` (spec). **Expect**: each sees only their own list. No `X-Discourse-Cached` header. `Cache-Control: no-store, private`.
4. A requests B's reference and a guessed `NW-999`. **Expect**: byte-identical 404 bodies.
5. A visits `/latest`. **Expect**: anonymous. `users.last_seen_at` is unchanged. The user is still staged. No `_t` cookie.
6. Suspend A, then reload `/support/my`. **Expect**: signed out.
   Spec: `spec/requests/portal/*_spec.rb` (including an A/B cache-isolation test), `spec/system/portal_spec.rb`.

### 5. Agent mail and forged senders (User Story 4; FR-011–FR-013; SC-008, SC-009)

1. Reply to `tallis`'s notification through the reply-key address with the first lines `#status solved` and `#note`, a blank line, then text.
   **Expect**: an internal note by `tallis`, status Solved, no command text in the post, and `tallis` not a participant.
2. Send the same mail **to the desk address** with `From: tallis@…` and `Authentication-Results: mx.example.com; dmarc=fail`, and again with no Authentication-Results. **Expect**: nothing posted as `tallis`, no status change, and an entry under **Held emails**.
3. Same with `dmarc=pass` from `mx.example.com`. **Expect**: applied as `tallis`.
4. A customer sends `#status solved`. **Expect**: posted verbatim, and the status is unchanged.
5. `#assign @forum_user` and `#macro nope`. **Expect**: skipped, and an agent-only note lists both.
   Spec: `spec/lib/command_parser_spec.rb`, `spec/integration/agent_email_spec.rb`.

### 6. Macros and grants (User Story 5; FR-020–FR-025; SC-007)

1. As `admin`, add group `beta-testers` to the desk's grantable groups. Try `staff` or `trust_level_2`. **Expect**: 422.
2. As `tallis`, create macro "Grant beta access": reply text with placeholders, set Pending, tag `beta`, add the requester to `beta-testers`. Apply it on four tickets: composer, `#macro grant beta access`, `POST /support-desk/api/macro-applications` (API key with the `support_desk:write` scope) and an SLA rule. **Expect**: identical fields, tags and membership. Group history shows `tallis`, or `system` for the rule.
3. As `admin`, remove `beta-testers` from the grantable list and apply again. **Expect**: the grant is skipped, the other actions run, and an agent-only note explains the skip.
4. Remove the macro's author from the agent group, and have `kestrel` apply it. **Expect**: it works with `kestrel` as actor.
   Spec: `spec/services/macro/apply_spec.rb` (four-path parity), `spec/requests/api/macro_applications_spec.rb`.

### 7. CC participants (User Story 6; FR-015–FR-017)

1. Ann replies to `NW-1` with CC `bo@customer.example` and CC `support@northwind.example`. **Expect**: Bo is added (staged) and gets exactly one welcome email with public replies only and a sign-in link. The desk address is not added.
2. Mallory's unaccepted mail (scenario 2.3) CCs `eve@x.example`. **Expect**: Eve is not added to `NW-1`.
3. Set `maximum_staged_users_per_email = 2` and CC five new addresses. **Expect**: 2 are added, and a note names the other 3.
4. Ann removes Bo from the portal. **Expect**: Bo stops receiving mail, `/support/my/NW-1` returns 404 for Bo, and the timeline records the removal.

### 8. Solve, transcript, CSAT, reopen (User Story 7; FR-038–FR-041)

1. Solve `NW-1` (one ticket per path: UI, `#status solved`, macro, SLA rule, portal). **Expect**: one solved email per recipient, each with `NW-1-transcript.pdf`. The PDF text contains no internal note (assert with `pdf-reader`).
2. Click **Bad**, then **Good** with a comment. **Expect**: the rating is Good. A CSAT token edited to another ticket id is rejected.
3. Travel 10 days (window 14) and have Bo reply. **Expect**: status Open. Travel past auto-close and have Ann reply. **Expect**: a new ticket linked to `NW-1`.
4. Inject an out-of-office reply on a solved ticket. **Expect**: recorded, and the status is unchanged.

### 9. Linked files and SSRF (User Story 8; FR-026–FR-030; SC-006)

Stub DNS and HTTP in specs (`FinalDestination::SSRFDetector` lookups, `WebMock`).

| Link | Expect |
|---|---|
| `https://dl.dropboxusercontent.com/x.zip` (public IP, 1 MB) | attached, owned by the sender, link kept |
| trusted host → 302 → public CDN | attached (redirect followed, ≤ 5 hops) |
| trusted host → 302 → `http://169.254.169.254/` | refused, permanent-failure note |
| `files.northwind.lan` (resolves to 10.0.0.5), not approved | refused |
| same host after an admin approves it as an internal host | fetched |
| approved internal host → 302 → `127.0.0.1` | refused |
| 300 MB file | `too_large`, no retry |
| 503 | note, retried at +5 minutes and +30 minutes, then stops |
| the same link in an **agent** mail | not fetched |

Spec: core `spec/lib/final_destination*_spec.rb`, plugin `spec/jobs/fetch_linked_file_spec.rb`.

### 10. SLA and bulk conversion (User Story 9; FR-005, FR-042, FR-043)

1. Set Normal first response to 60 minutes. Create a ticket. **Expect**: `sla_due_at = created_at + 60m`. An internal note leaves it unchanged. A public agent reply clears it.
2. Rule "Pending 5 days → Auto-close". Travel 5 days and run `Jobs::DiscourseSupportDesk::EvaluateSlaRules` twice. **Expect**: the macro is applied once, by `system`.
3. Create 10 plain group-inbox PMs, then bulk-convert them as `kestrel`. **Expect**: references follow creation order. A second run skips them all.

### 11. Feature off (FR-048)

Set `support_desk_enabled = false` and inject a mail to the desk address. **Expect**: the core group-inbox behaviour (CC'd addresses invited by core, no ticket). `/support` and `/support-desk/*` return 404. Re-enabling restores the tickets.

## Performance check (SC-003)

The `spec/requests/portal/performance_spec.rb` budget asserts a fixed query count for `/support/my.json` (≤ 6 queries, no N+1). In staging, run a k6 or `ab` script with 5,200 portal requests over 20 minutes using distinct session cookies. **Expect**: p95 under 300 ms and forum p95 unchanged. Enqueue 1,400 solved emails and confirm the Sidekiq `low` queue drains within the hour (one transcript render per ticket).
