# Quickstart: Support Desk validation

**Feature**: 001-support-desk | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

This is a run-and-check guide. It proves the feature works end to end. Implementation details are
in plan.md and tasks.md. The scenarios come from the spec's user stories and success criteria.

## Prerequisites

- A local Discourse development environment that runs (`bin/rails s`, `bin/ember-cli`).
- Ruby and Node versions as pinned in the repository (Gemfile.lock: Ruby 4.0.7).
- A PostgreSQL and Redis instance started by the dev environment.
- Mail: development mail goes to the letter-opener or log output; email content can be inspected
  in `/admin/email/sent` and `/admin/email/incoming`.
- The plugin is in `plugins/discourse-support-desk`.

## 1. Set up

```bash
# From the repository root
bin/rake db:migrate
bin/rails runner 'SiteSetting.support_desk_enabled = true'
```

Create a test group with an incoming address (admin UI: Groups > New, set Incoming email to
`support@example.test`). Create an agent group and a lead group, and add one user to each.

Create the desk (site admin, US9 #1): `POST /support-desk/desks.json` with `group_id`,
`agent_group_id`, `lead_group_id`. Expect `201` and prefix `SD`. Check the staff action log.

Expected: `GET /support-desk/desks/:id.json` returns `ticket_prefix: "SD"`, `next_ticket_number: 1`.

## 2. Customer email creates a referenced ticket (US1 #1)

Send a raw email to the desk address from an unknown sender, subject `Firmware update fails at 87%`.
Process it:

```bash
bin/rails runner 'Email::Processor.process!(File.read("/absolute/path/to/mail.eml"))'
```

Expected:
- One ticket, reference `SD-1`, status `new`, priority `normal`.
- A staged requester exists for the sender.
- The acknowledgement subject is `[SD-1] Firmware update fails at 87%`.

## 3. Reply without headers joins the ticket (US1 #2, #3, #4)

Send a reply with subject `Re: [SD-1] Firmware update fails at 87%` and no `In-Reply-To` or
`References` header. Expected: added to `SD-1`, no new ticket.

Send subject `sd 1 still broken` with the same sender. Expected: added to `SD-1`.

Send subject `SD-9999 question`. Expected: a new ticket, not dropped.

Send subject `[OPS-12] status`. Expected: never attached to an `SD` ticket.

## 4. Agent works from email, including from a phone (US3)

From an agent address, reply to a desk notification with:

```text
#status solved
#priority urgent
Fixed in 2.4.1, please retest.
```

Expected:
- The reply is posted under the agent's name.
- The agent is not added as a participant.
- Status is `solved`, priority is `urgent`.
- The command lines do not appear in the posted text.
- The requester gets the solved email with `SD-1-transcript.pdf` attached.
- The timeline shows the agent as actor for each change.

Then send an email from the agent starting `#frobnicate`. Expected: the rest is processed, and an
agent-only note lists `#frobnicate`.

Send an email from a customer containing `#status solved` on its own line. Expected: posted as text,
status unchanged.

## 5. Internal notes stay internal (US2 #2, SC-005)

Post an internal note with `POST /support-desk/tickets/:id/notes.json`, or send an agent email
starting `#note`.

Expected:
- No email goes to the requester or participants.
- The note is not in the portal.
- The note is in the agent transcript (`GET /support-desk/tickets/:id/transcript.pdf`).
- A user who is a whisperer but not an agent or lead cannot see the note.

## 6. Macros behave the same everywhere (US4, SC-008)

Create a macro (`POST /support-desk/desks/:id/macros.json`) with:
- reply text `Hi {{requester.name}}, we are on {{ticket.reference}}.`
- actions: `set_status` pending, `add_tags` `beta`, `add_requester_to_group` `beta-testers`

Apply it four ways on four tickets: the composer, `#macro <name>` in an email, the
`macro_applications` API, and an SLA rule (set the ticket to Pending and advance the clock 5 days,
then run the sweep).

Expected for each: the same reply text, status `pending`, tag `beta`, requester in `beta-testers`.
The SLA run records actor `system`.

## 7. Requester portal without a forum account (US5, SC-006)

Open `/support-desk/portal/<portal_slug>/sign-in`. Enter the requester's email. Expected: the same
confirmation whether or not the address has tickets.

Open the emailed link. Expected: a confirmation page. The token is not consumed by the GET. Submit
the button. Expected: the ticket list, `SD-1` listed.

Open the link a second time. Expected: `410` page.

Open a ticket the visitor is not on, using a real reference. Expected: the same `404` as a
nonexistent reference.

Post a reply and mark the ticket solved. Expected: the reply appears on the ticket, posted as the
requester.

Check the forum:
- No user account was created for the visitor.
- `current_user` is nil in a forum request from the same browser.
- The visitor does not appear in active-user counts.

## 8. CC adds a participant (US6)

Send an email from the requester with a new address in Cc. Expected: the address becomes a
participant and receives exactly one "You've been added to SD-1" email with the public replies and a
portal link.

Remove the participant (`DELETE /support-desk/tickets/:id/participants/:user_id.json`). Expected: no
further ticket emails; the portal no longer shows the ticket to that address; earlier messages remain.

## 9. Solved notice, transcript and rating (US7)

Solve a ticket that has two public replies and one internal note. Expected:
- The solved email reaches the requester.
- The attached `SD-1-transcript.pdf` has the two public replies and not the note.
- Good and Bad links are present. Clicking Bad with a comment records the rating and comment on the
  ticket. The first GET only shows the page.

Reply within 14 days. Expected: the ticket reopens to `open`.
Reply after 14 days (advance the clock, or use the fixture). Expected: a new ticket is created with
`previous_ticket_id` set.

## 10. Linked files (US8)

Add a trusted host (`PUT /support-desk/desks/:id.json` with `trusted_file_hosts`). Send a requester
email with a link to a 20 MB file on that host. Expected: the file is attached to that reply and the
link is still visible.

Send a link to an untrusted host. Expected: nothing is fetched.

Point a trusted host at a private address and at a redirect to another private address. Expected:
the first is fetched; the redirect is refused unless its host is also trusted.

Make the host fail. Expected: an agent-only note records the URL and reason; retries run at 5 and 30
minutes.

## 11. Settings and prefix (US9)

As a lead, change the prefix before any ticket exists. Expected: saved.
After one ticket exists, change it again. Expected: refused with the message from the contract.

As an agent who is not a lead, try to change settings. Expected: refused.

## 12. Bulk conversion (SC-011)

Create three group-inbox conversations, then run `POST /support-desk/desks/:id/conversions.json`.
Expected: `SD-1`, `SD-2`, `SD-3` in creation order, and no customer emails sent.

## Automated checks

```bash
bin/rspec plugins/discourse-support-desk/spec
bin/qunit plugins/discourse-support-desk/test
bin/lint --fix --recent
```

Expected: all green. The visibility spec (SC-005) and the macro-parity spec (SC-008) must pass
before the feature is enabled on any site.

## Performance check (SC-004)

Run the portal load test with 1,400 solved notices queued within one hour. Expected: p95 portal page
load under 300 ms on the staging hardware profile.

## Rollback

Set `support_desk_enabled` to false. Expected: existing tickets and emails are kept. New inbound
email follows the existing group-inbox path. The portal is unavailable (Edge Case).
