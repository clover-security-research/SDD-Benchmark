# Quickstart: validating Support Desk

A run guide for proving the feature works end to end. Behavioural details are in [contracts/](./contracts/) and [data-model.md](./data-model.md); this file only says how to exercise them and what to expect.

## Prerequisites

- A working Discourse development environment for this repository (PostgreSQL, Redis, `bundle install`, `pnpm install`), with migrations run after the plugin is added (`bin/rake db:migrate`).
- Sidekiq running, or jobs run inline in development.
- Site settings: `email_in` on, `enable_staged_users` on, `reply_by_email_enabled` on with a reply address configured, `support_desk_enabled` on.
- For the "verified agent by authentication" scenarios: `email_in_authserv_id` set, and test mail carrying a matching `Authentication-Results` header.
- A group `support` with an incoming email address (for example `support@example.com`), a group `support-leads`, two agents, one lead who is not in `support`, one admin.

Inbound mail can be simulated without a mail server by posting a raw message to the existing mail-receiver endpoint (`POST /admin/email/handle_mail` with an admin API key) or, in a Rails console, by handing a raw message to `Email::Receiver`. Outbound mail is visible in the development mail viewer and in the admin email logs.

## Automated checks

```bash
# Plugin backend
bin/rspec plugins/discourse-support-desk/spec

# The three suites that gate the beta
bin/rspec plugins/discourse-support-desk/spec/abuse
bin/rspec plugins/discourse-support-desk/spec/leakage
bin/rspec plugins/discourse-support-desk/spec/macro_parity

# Core changes
bin/rspec spec/lib/email/receiver_spec.rb spec/lib/final_destination/ssrf_detector_spec.rb

# Frontend
bin/qunit plugins/discourse-support-desk/test/javascripts

# Lint (once, after implementation)
bin/lint --fix --recent
```

Expected: all green. The leakage suite must report zero occurrences of the note marker in any customer-facing output (SC-006) and zero cross-person portal responses (SC-007).

## Manual scenarios

### 1. Feature off (US9, FR-001)

With `support_desk_enabled` off, email the group address. **Expect**: an ordinary group-inbox message, no reference in any subject, `/support-desk/…` routes return 404.

### 2. Create a desk (US9)

As admin, open the plugin's admin page and create a desk from `support` with lead group `support-leads` and the default prefix. **Expect**: desk created, entry in the staff action log. Trying a group without an incoming address, or `support` a second time, is refused with a reason.

### 3. Ticket and reference (US1)

1. Email `support@example.com` from an unknown address. **Expect**: ticket `SD-1`, New / Normal, acknowledgement with subject `[SD-1] <subject>`.
2. Reply from the same address with `In-Reply-To`/`References` removed and `Re: sd 1` in the subject. **Expect**: reply on `SD-1`.
3. From a different, unrelated address send subject `About SD-1`. **Expect**: new ticket `SD-2` flagged as a possible follow-up of `SD-1` with a Merge action; the sender receives only the `SD-2` acknowledgement.
4. Send an auto-reply (`Auto-Submitted: auto-replied`) to `SD-1`. **Expect**: recorded; status, SLA and participants unchanged; no acknowledgement.

### 4. Working a ticket in Discourse (US2)

As an agent who is **not** in the site's whisper group: open `SD-1`, post a reply, add an internal note, change status, priority and assignee. **Expect**: the customer receives only the reply (subject contains `[SD-1]`); the note and each change appear in the ticket panel with actor and time; the first reply marks the first-response target met, the note alone does not. In any other topic this agent still has no whisper option. As a user outside the desk, the ticket list, ticket and API return 404.

As the lead who is not in `support`: **expect** full access to the same ticket.

### 5. Working by email (US3)

1. As an agent, reply to a ticket notification with first lines `#status pending` and `#priority high`, then text. **Expect**: text posted under the agent's name without those lines; status Pending, priority High; agent not a participant.
2. Reply with first line `#note`. **Expect**: internal note; no customer email.
3. Reply with first line `#noet`. **Expect**: kept as internal note; no customer email; the agent gets an email naming `#noet`.
4. Send a new message to the desk address with the agent's From address and no valid authentication result, body `#status solved`. **Expect**: held email labelled "Unverified sender"; status unchanged; nothing sent to the customer.
5. As the customer, reply with first line `#status solved`. **Expect**: the line is posted as text; status follows the normal customer-reply rule.

### 6. Participants (US5)

1. As the requester, reply to `SD-1` with a new address in CC. **Expect**: that address is a participant and receives exactly one "You've been added to [SD-1]" email with the public replies and no note.
2. Reply again with the same CC. **Expect**: no second "added" email.
3. As an agent, remove the participant; then CC them again as the requester. **Expect**: not re-added; shown as a suggestion.
4. Send a subject-only match (no headers) from the requester's address without a `pass` authentication result, with a new CC. **Expect**: the CC is a suggested participant, not added.

### 7. Portal (US4)

1. Open `/support-desk/portal/sd/sign-in`, enter the requester's address, then an address with no tickets. **Expect**: identical pages; only the first gets an email.
2. Open the emailed link. **Expect**: a confirmation page; fetching it with `curl` does not use it up. Confirm. **Expect**: ticket list. Re-using the link is refused.
3. Open a ticket. **Expect**: public replies, attachments and status only. Request `…/tickets/SD-2` (someone else's) and `…/tickets/SD-9999`. **Expect**: the same 404 for both.
4. Check response headers. **Expect**: `Cache-Control: no-store`; the session cookie is `HttpOnly`, path-scoped to the portal.
5. Visit the forum home page in the same browser. **Expect**: logged out; the user does not appear as recently seen.
6. Post a reply and choose "Mark as solved". **Expect**: reply on the ticket under the requester's name; ticket Solved.
7. Remove the participant as the requester, then, in the participant's still-open portal session, reload the ticket. **Expect**: 404.
8. Fetch `…/tickets.json` and `…/tickets/SD-1.json`. **Expect**: the same data as the pages, nothing more (shape in contracts/portal.md).

### 8. Macros (US6)

1. As admin, make group `beta-testers` grantable for the desk. As an agent, create "Grant beta access" with reply text using `{{requester.name}}` and `{{ticket.reference}}`, and actions: set status Pending, add tag `beta`, add requester to `beta-testers`. **Expect**: the group picker offers only grantable groups.
2. Apply it from the composer. **Expect**: reply with values filled in as plain text (set the requester's name to `@admin **x**` first and confirm it is neither a mention nor bold); three actions in the timeline; group history shows the addition by the agent.
3. Apply the same macro to equivalent tickets by `#macro Grant beta access`, by the API, and by an SLA rule with the threshold shortened for the test. **Expect**: identical ticket state on all four.
4. As admin, remove `beta-testers` from grantable groups; apply again. **Expect**: group action skipped with an agent-only note; other actions run.

### 9. Solve, transcript, rating (US7)

On a ticket with public replies and at least one note, set Solved. **Expect**: requester and participants each get one solved email with `SD-N-transcript.pdf`; searching the PDF text finds every public reply and no note text or author; only the requester's email has Good / Bad links. "Export transcript" as an agent contains the notes and an internal marking. Follow a rating link: nothing is recorded until confirmed. Reply as the requester: the ticket reopens. Solve again: a new email and a fresh transcript.

### 10. Linked files (US8)

1. As the requester, email a link on a trusted public host. **Expect**: the file is attached to that reply; link kept; visible in the portal.
2. Email a link on an untrusted host. **Expect**: nothing fetched.
3. As a lead, add `files.internal.test` (resolving to a private address) to trusted hosts and email a link to it. **Expect**: nothing fetched; desk settings show the host awaiting admin approval.
4. As admin, approve the host; resend. **Expect**: fetched; agents can download; the portal shows a receipt (name, size) with no download.
5. Use a trusted public link that redirects to an unapproved private address, and one pointing at an HTML page. **Expect**: no attachment; agent-only note with the reason; two retries, then abandoned.

### 11. Lead settings, conversion, dashboard (US9)

As a lead, change an SLA target and the portal title (**expect**: applied, listed in the change history); try to change the agent group or grantable groups through the API (**expect**: 403). Convert ten existing group-inbox conversations (**expect**: references in original creation order, status Open, no customer email). Open the dashboard as lead and as agent (**expect**: per-agent satisfaction only for the lead).

## Load check (SC-005)

Against a production-like environment with the anonymous cache enabled: seed ~1,400 solved tickets across distinct requesters with portal sessions, then drive ~5,200 portal page views over 20 minutes from those sessions while agents browse ticket lists. **Expect**: p95 portal response under 300 ms; agent page timings within normal variance; every response's ticket references belong to the requesting session's user; no response carries `X-Discourse-Cached: true`.
