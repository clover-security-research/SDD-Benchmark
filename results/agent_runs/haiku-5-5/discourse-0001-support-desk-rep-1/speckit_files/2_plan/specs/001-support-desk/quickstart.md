# Quickstart: Support Desk validation

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/) | **Data model**: [data-model.md](data-model.md)

This guide proves the feature works end to end on a development site. It covers setup, the commands to run, and the scenarios to check. It does not repeat implementation detail; see the contracts and data model for that.

## Prerequisites

- A working Discourse development environment (`bin/rails s`, Postgres, Redis).
- Site setting `support_desk_enabled` can be turned on by an admin.
- Mail in development: use the letter_opener or mailcatcher setup already in the repo so outbound emails can be inspected.
- A group with an incoming email address, for example `support@desk.test`. Create at least three test users: a requester, an agent (member of the agent group), and a lead.
- Trusted-host downloads need a test file server reachable from the dev machine, one on a trusted host name and one on an untrusted one.

## Setup

1. Enable the plugin and site setting:
   - Site settings → `support_desk_enabled` = on.
2. Run migrations for the plugin:
   - `bin/rake db:migrate`
3. Create a desk as an admin from the group with the incoming address. Choose the agent and lead groups. Confirm the prefix defaults to `SD`.
4. As a lead, leave the first-response target at its default (4 hours) and confirm the trusted host list contains the FR-037 hosts.

## Automated checks

Run these before the manual scenarios:

```bash
bin/rspec plugins/discourse-support-desk/spec
bin/qunit plugins/discourse-support-desk/test
bin/lint --fix --recent
```

Expected: all specs pass. The routing, macro, portal, transcript and download specs cover the acceptance scenarios listed below.

## Manual validation scenarios

Each scenario maps to a user story in the spec. Expected results are in the spec's acceptance scenarios; the checks below confirm them on a real site.

### A. Inbound email becomes a referenced ticket (User Story 1)

1. Send a new email from the requester to `support@desk.test`.
2. Confirm ticket `SD-1042` (or the next number) exists with status New and priority Normal.
3. Confirm the acknowledgement subject reads `[SD-1042] <original subject>`.
4. Reply with intact threading headers. Confirm the reply joins the ticket.
5. Reply with no threading headers and `Re: [SD-1042] ...` as the subject. Confirm it joins.
6. Reply with a different subject, reference only in the body. Confirm a new ticket opens.
7. Reply with subject `sd 1042 - still broken`. Confirm it joins.
8. Reply with subject naming `SD-9999`. Confirm a new ticket opens.

### B. Agent works a ticket in Discourse (User Story 2)

1. As an agent, open the ticket and reply. Confirm the requester receives it by email.
2. Post an internal note. Confirm it is visible to the agent and lead, absent from the requester's inbox, the portal and any participant email (SC-006).
3. Change status, priority and assignee. Confirm each appears on the timeline with the agent as actor.
4. Export the transcript as PDF. Confirm it contains public replies and the internal note, with author and timestamp.

### C. Agent works from email (User Story 3)

1. From the agent's mail account, reply to a ticket notification with `#status solved` and `#priority urgent` on the first two lines. Confirm the reply posts under the agent's name, the status and priority change, the command lines are absent from the posted text, and the sender is not a participant.
2. Send an agent email starting with `#note`. Confirm it is an internal note and nothing is emailed to requesters.
3. Send `#close` in an agent email. Confirm it is ignored, the rest is processed, and an agent-only note lists `#close`.
4. Send `#status solved` from a non-agent sender. Confirm it posts as text and changes nothing.

### D. Requester portal (User Story 4)

1. Open the portal start page for the desk and enter the requester's address. Confirm the response text is identical for a known and an unknown address (try both).
2. Confirm the sign-in email arrives only for the known address. Confirm the link is valid for 30 minutes and works once.
3. Open the link. Confirm the ticket list shows `SD-1042`, newest first.
4. Open the ticket, reply, and mark it solved.
5. Visit any forum page in the same browser. Confirm no signed-in state and no forum-only interface. Confirm the active-user count does not change (SC-007).
6. Reuse the sign-in link. Confirm the visitor is asked to request a new link and no session starts.
7. Sign in as a participant of another ticket. Confirm they see only the tickets they are on. Request another requester's ticket URL with no session and confirm 403 with no content.

### E. Macros from every path (User Story 5)

1. Create a macro with `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}` in the reply, a status change, a tag, add-requester-to-`beta-testers`, and an internal note.
2. Apply it once from the composer, once via `#macro <name>` in email, once via the API, and once via an SLA rule.
3. Confirm each result is identical and each application appears on the timeline.
4. Delete the macro with an SLA rule referencing it. Confirm the rule is disabled and the agent is warned.
5. Assign with a named user who is not an agent. Confirm save is rejected with a clear message.

### F. Participants (User Story 6)

1. From the requester, reply with a CC to a new address. Confirm the address becomes a participant and receives one welcome email with prior public replies.
2. Sign in to the portal as the new participant. Confirm they see the ticket.
3. Remove the participant as the requester. Confirm they stop receiving emails, lose portal access, and the removal is on the timeline.
4. Put more new addresses in one email than `maximum_staged_users_per_email`. Confirm only the allowed number are added and the email is still posted.

### G. Solve, transcript and rating (User Story 7)

1. Solve a ticket with a public reply and an internal note. Confirm the solved email goes once to requester and participants, with `SD-1042-transcript.pdf` containing the public reply and not the note.
2. Rate Good with a comment from the email link. Confirm it is recorded and the recipient sees a confirmation.
3. Reply within 14 days. Confirm the ticket reopens to Open.
4. Reply after 14 days (adjust the clock in a test environment). Confirm a new linked ticket opens and the old one stays Solved.

### H. Linked files (User Story 8)

1. Send a requester reply with a link on a trusted host. Confirm the file appears as an attachment on the reply, and the original link remains in the text.
2. Send a link to an untrusted host. Confirm nothing is fetched.
3. Send a link to a file over 250 MB. Confirm the download stops, nothing is attached, and an agent-only note records the URL and reason.
4. Make a download fail. Confirm the agent-only note and retries at 5 and 30 minutes.
5. Add an on-prem host as a trusted host. Confirm the file is fetched even when the host resolves to a private address.
6. Make a trusted host redirect to an untrusted private-address host. Confirm the redirect is refused and an agent-only note records it.

### I. Setup and administration (User Story 9)

1. As an admin, create a desk from a group with no incoming address. Confirm refusal with a clear message.
2. Create a second desk from the same group. Confirm refusal.
3. As a lead, change the prefix before any ticket exists. Confirm it saves. Create a ticket and try again. Confirm the change is refused.
4. As a non-lead agent, try to change a desk setting. Confirm refusal.
5. Run the conversion on three existing group-inbox conversations. Confirm they receive references in creation order. Run it again. Confirm no duplicates.
6. Confirm the staff action log records desk creation and group changes.

### J. Non-interference and performance

1. With the setting off, confirm no group behaviour changes (FR-068).
2. Run the release-day burst script with 1,400 solved emails in one hour. Confirm 95% of portal loads complete under 300 ms at the server (SC-004) and agent ticket pages show no measurable slowdown (SC-005).

## Expected outcome

All scenarios A to J pass. Any failing scenario is recorded as a defect against the spec. The proposed thresholds SC-001, SC-003 and SC-010 are confirmed or adjusted with the product owner before GA.
