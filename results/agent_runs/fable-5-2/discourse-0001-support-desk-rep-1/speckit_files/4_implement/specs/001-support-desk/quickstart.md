# Quickstart: Validating Support Desk

**Feature**: `001-support-desk` | **Plan**: [plan.md](./plan.md)

A run guide for proving the feature works end to end once implemented. Shapes and rules are in [data-model.md](./data-model.md) and [contracts/](./contracts/); they are not repeated here.

## Prerequisites

- A working Discourse development environment for this repository (PostgreSQL, Redis, `bundle install`, `pnpm install`, migrated dev and test databases).
- The three approvals in [contracts/core-extension-points.md](./contracts/core-extension-points.md) merged (inbound handler, topic-aware whispers, PDF gem). Without them the inbound, internal-note and transcript scenarios cannot pass.
- Site settings for local validation:
  - `support_desk_enabled`: on
  - `enable_staged_users`: on
  - `reply_by_email_enabled` with a reply-by-email address, **or** `email_in_authserv_id` set to the value used in the fixtures (needed for *verified* agent and requester mail)
  - `whispers_allowed_groups`: leave as it is — do **not** add the agent group (that is what scenario B checks)
- Seed data:
  - Group `support` with an incoming email address, e.g. `support@example.test`; members `agent_a`, `agent_b` (not staff, not in any whisper group)
  - Group `support-leads`; member `lead_l` (not in `support`)
  - Group `beta-testers` (ordinary, closed membership)
  - An unrelated regular user `outsider`

## Automated checks

Run from the repository root.

```bash
# Plugin backend
bin/rspec plugins/discourse-support-desk/spec

# Core extension points (must leave existing behaviour unchanged)
bin/rspec spec/lib/email/receiver_spec.rb spec/lib/guardian_spec.rb spec/lib/topic_view_spec.rb

# System specs (agent sidebar, macros, portal)
bin/system_rspec plugins/discourse-support-desk/spec/system

# Frontend
bin/qunit plugins/discourse-support-desk/test/javascripts

# Lint once, before hand-off
bin/lint --fix --recent
```

Expected: all green. The security properties each have a dedicated spec group; these are the ones to look at first when reviewing:

| Property | Success criterion | Spec location (planned) |
|---|---|---|
| No portal response contains another person's ticket; none is shared-cached | SC-004 | `spec/requests/portal/isolation_spec.rb` |
| No internal note in any email body, attachment, transcript, portal page/JSON, added-email | SC-005 | `spec/integration/internal_note_confidentiality_spec.rb` |
| Forged agent/requester/participant mail does nothing privileged | SC-006 | `spec/lib/inbound/forged_sender_spec.rb` |
| Knowing a reference grants nothing (email, portal, API) | SC-007 | `spec/integration/reference_is_not_a_credential_spec.rb` |
| No macro route grants a non-grantable group | SC-008 | `spec/services/macros/apply_group_grant_spec.rb` |
| No fetch reaches an unapproved internal address, directly or by redirect | SC-009 | `spec/lib/linked_files/fetcher_ssrf_spec.rb` |
| Macro equivalence across four routes | SC-010 | `spec/integration/macro_route_equivalence_spec.rb` |
| Portal session never becomes a forum session | SC-014 | `spec/requests/portal/session_confinement_spec.rb` |

## Manual scenarios

Inbound mail can be simulated in development by feeding `.eml` files to the receiver from a Rails console or runner (`Email::Receiver.new(File.read(path)).process!`); fixtures live in `plugins/discourse-support-desk/spec/fixtures/emails/`. Outgoing mail is visible at `/admin/email-logs/sent`.

### A. Desk, ticket, threading (User Stories 1 and 9)

1. As admin, open the Support Desk admin page and create a desk: group `support`, lead group `support-leads`, prefix `SD`.
   - Expect: desk listed; entry in the staff action log.
   - Try `trust_level_1` as agent group → refused. Try prefix `SD` on a second desk → refused.
2. Process `new_ticket.eml` (from `sam@customer.test` to `support@example.test`).
   - Expect: ticket `SD-1`, New / Normal / unassigned; acknowledgement subject starts with `[SD-1]`.
3. Process `reply_no_headers.eml` (same sender, no `In-Reply-To`, subject `RE: SD 1 printer`).
   - Expect: reply on SD-1; no new ticket.
4. Process `stranger_guess.eml` (from `mallory@elsewhere.test`, subject `[SD-1]`).
   - Expect: new ticket `SD-2`; sidebar of SD-2 shows "Possibly related to SD-1" with Merge; Mallory's acknowledgement mentions only SD-2; Mallory is not on SD-1.
5. Process `auto_reply.eml` for SD-1.
   - Expect: recorded for agents; status unchanged; no acknowledgement.

### B. Agent view and internal notes (User Story 2)

1. As `agent_a`, open SD-1. Expect the sidebar with status, priority, assignee, SLA due, requester, participants, linked files.
2. Reply. Expect Sam's email with `[SD-1]` in the subject; status New → Open.
3. Post an internal note. Expect: visible to `agent_a`, `agent_b`, `lead_l` and admins; no email to Sam.
4. As `agent_a`, open any non-desk topic that contains a whisper. Expect: whisper not visible.
5. As `outsider`, request the ticket topic, `/support-desk/tickets/<id>`, and `/api/support-desk/tickets`. Expect: refused / empty.
6. Export transcript. Expect: PDF with replies and the note, marked as an internal copy.

### C. Portal (User Story 3)

1. Open `/support` in a private window; enter `sam@customer.test`; then `nobody@nowhere.test`.
   - Expect: identical pages; one email, to Sam only.
2. Open the link. Expect a confirmation page. `curl` the link twice first to imitate a scanner, then press Continue.
   - Expect: signed in at `/support/my`; the list shows SD-1.
   - Press back and submit the link again → refused, offered a new link.
3. In the same browser open `/` and `/latest`. Expect: logged-out forum; no user menu.
4. Open `/support/my/SD-1` and `/support/my/SD-1.json`. Expect: public replies only — search the page source and JSON for the note text from B3: absent.
5. Open `/support/my/SD-2` and `/support/my/SD-9999`. Expect: the same not-found page.
6. Reply; then Mark as solved. Expect: reply appears under Sam's name; agents notified; status Solved.
7. Inspect response headers on `/support/my`: `Cache-Control: no-store, private`.

### D. Agent by email (User Story 4)

1. Process `agent_verified_commands.eml` (verified `agent_a`: `#status pending`, `#priority high`, `#assign me`, then text).
   - Expect: reply posted as `agent_a` without the command lines; Pending / High / assigned; three timeline entries with route "email".
2. Process `agent_forged.eml` (From `agent_a`, no verification, `#status solved`).
   - Expect: nothing posted publicly; status unchanged; held email in the sidebar; no mail to Sam.
3. Process `agent_note_misplaced.eml` (`Hi team,` then `#note`).
   - Expect: internal note with a notice explaining why.
4. Process `requester_commands.eml` (Sam, first line `#status solved`).
   - Expect: line posted as text; status unchanged.

### E. Solved email, transcript, rating (User Story 5)

1. Solve SD-1 as an agent.
   - Expect: one email per requester/participant, subject "Your request SD-1 has been solved", attachment `SD-1-transcript.pdf`.
2. Open the attachment. Expect: public replies with authors, timestamps, attachment names; the note from B3 is absent. Compare with the internal export: public replies identical.
3. `curl` both rating links. Expect: no rating recorded. Open one in a browser, add a comment, submit. Expect: rating on the ticket; no cookie set by the rating pages.
4. Set status to Solved again. Expect: no second email.
5. Reply as Sam → ticket Open. Solve again, move `solved_at` back 15 days in a console, run the close job, reply as Sam → new ticket linked to SD-1.

### F. Macros (User Story 6)

1. As admin, approve `beta-testers` as grantable for the desk.
2. As `agent_a`, create macro "Grant beta access": reply text with `{{requester.name}}` and `{{ticket.reference}}`, set status Pending, add requester to `beta-testers`. The group picker offers only `beta-testers`.
3. Apply it from the composer, by `#macro Grant beta access`, by the API (`POST /api/support-desk/macro-applications`) and by an SLA rule on four tickets.
   - Expect: same status and membership on all four; group history shows who applied; timeline shows the route.
4. As admin, remove `beta-testers` from grantable groups; apply the macro again.
   - Expect: status changes; no membership added; agent-only note "group is not approved as grantable".
5. Remove `agent_a` from `support`; apply the macro as `agent_b`. Expect: still works.

### G. Participants (User Story 7)

1. Process `requester_verified_cc.eml` (Sam, verified, CC `lee@customer.test`).
   - Expect: Lee is a participant; exactly one "You've been added to [SD-n]" email with public replies and a sign-in link; timeline entry.
2. Process `requester_forged_cc.eml` (Sam's address, unverified, CC `mallory@elsewhere.test`).
   - Expect: reply posted flagged unverified; Mallory pending in the sidebar; no email to Mallory. Dismiss.
3. In the portal as Sam, remove Lee. With Lee's existing portal session, reload `/support/my`. Expect: ticket gone.

### H. Linked files (User Story 8)

1. Process `links.eml` containing `https://www.dropbox.com/…` and `https://dropbox.com.example.net/…`.
   - Expect: only the first fetched and attached; both links remain in the post.
2. As `lead_l`, add `files.northwind.lan` (resolving to a private address) to trusted hosts; process an email linking to it.
   - Expect: not fetched; agent-only note says admin approval is needed. Add the host to the site's allowed internal hosts as admin; process again → fetched.
3. Point a trusted test host at a redirect to `http://169.254.169.254/`. Expect: fetch ends, reason "blocked address", no response content in the note.
4. Make a fetch fail. Expect: note with link and reason; retries at about 5 and 30 minutes; then none.

### I. Settings, conversion, dashboard (User Story 9)

1. As `lead_l`, change SLA policy, reopen window, portal title, trusted hosts → saved, recorded with the lead's name. As `agent_b` → refused. As `lead_l`, try changing the agent group or grantable groups → refused.
2. With older group-inbox conversations present, run bulk conversion twice.
   - Expect: references in creation order; no customer email; second run changes nothing.
3. Open the dashboard as agent (no satisfaction-by-agent) and as lead (shown).

### J. Feature off

Turn `support_desk_enabled` off. Expect: `/support` → not found; new mail to the group behaves as a plain group inbox; tickets remain stored and reappear when re-enabled.

## Load check (SC-003)

With 1,400 tickets being solved over an hour (solved-email jobs running) and about 5,200 portal page views in 20 minutes spread over at least 200 distinct portal sessions: 95th percentile of `/support/my` and `/support/my/:reference` under 300 ms, zero cross-session responses (reuse the isolation assertion), no measurable regression on agent topic pages. No shared cache is enabled for portal pages during the test.

Measured on 2026-12-24 with `plugins/discourse-support-desk/script/portal_load_check.rb` (200 sessions, 1,400 tickets, 5,200 views, 467 concurrent solves):

| Page | median | p95 | max |
|---|---|---|---|
| `/support/my` | 28 ms | 58 ms | 565 ms |
| `/support/my/:reference` | 35 ms | 68 ms | 834 ms |

Zero cross-session or failed responses, zero anonymous-cache entries. This run is indicative only and must be repeated on a production-like site before release: it ran in the test environment, in-process through the Rack stack with a single client (the test database pool is 2), compressed into 192 s instead of 20 minutes, with solved-email jobs enqueued but not executed, and the agent topic-page regression was not measured.

## Known limitation to confirm, not a failure

Agents who are not site-wide whisperers see and are notified of internal notes on tickets, but topic-list unread counts do not include notes ([research R8](./research.md)).
