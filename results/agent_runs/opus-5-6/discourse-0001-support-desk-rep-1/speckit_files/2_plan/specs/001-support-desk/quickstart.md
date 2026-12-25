# Quickstart: Validating Support Desk

Scenarios that show the feature works end to end. Rules and fields are in [contracts/](contracts/) and [data-model.md](data-model.md).

## Prerequisites

- A working Discourse development environment (Ruby, PostgreSQL, Redis, pnpm).
- `bundle install`, `pnpm install`, then `LOAD_PLUGINS=1 bin/rake db:migrate`.
- A mail catcher for outgoing email.

## Setup

1. Set `email_in`, `enable_staged_users` and `reply_by_email_enabled` on. Set `email_in_authserv_id` to `mx.test`.
2. Create groups `support` (incoming address `support@example.com`), `support-leads`, `beta-testers` and `partners`.
3. Create users: an agent in `support`, a lead in `support-leads`, an agent of a second desk, and a moderator in none of them.
4. Turn on `support_desk_enabled`. As an admin, create a desk for `support` with prefix `SD` and lead group `support-leads`.

Send test mail by posting a raw message to `/admin/email/handle_mail` with an admin API key. A **verified** message has this as its first header:

```text
Authentication-Results: mx.test; dmarc=pass header.from=example.com
```

## Automated checks

```bash
LOAD_PLUGINS=1 bin/rspec plugins/support-desk/spec
bin/rspec spec/lib/email/receiver_spec.rb spec/services/post_alerter_spec.rb
bin/qunit plugins/support-desk/test/javascripts
bin/lint --recent
```

All pass. The core specs also pass with the plugin loaded and its setting off.

## Scenarios

### 1. Email becomes one ticket (Story 1)

| Do | Expect |
|---|---|
| Email the desk from `customer@example.com` | `SD-1`, New, Normal; acknowledgement subject starts `[SD-1]` |
| Reply without threading headers, subject `sd 1` | added to `SD-1`; no new ticket |
| Email from `stranger@example.net`, subject `SD-1` | held on `SD-1`; no email sent to the stranger |
| Send an out-of-office reply | recorded; status unchanged; no email sent |
| Process two new emails in parallel | two different references |

### 2. Notes stay private (Story 2)

1. Add a note containing `CANARY-NOTE` and a file `canary.txt`.
2. Reply publicly, solve the ticket, and collect every email, attachment, portal page and portal JSON.
3. Expect no `CANARY-NOTE`, no `canary.txt`, and the same portal time and message count as before the note.
4. As a participant who can read whispers elsewhere, open the topic: no note.
5. As the moderator and the other desk's agent, request the ticket, note, note file and API: 404 or refused each time.
6. Export the full transcript as an agent: the note is there, and every page is labelled.

### 3. Agent email (Story 3)

| Do | Expect |
|---|---|
| Verified: `#status pending`, `#assign me`, text | Pending, assigned, reply by the agent, no command lines |
| Verified: `#NOTES`, text | internal note; no customer email |
| Same message, no authentication header | held; nothing runs |
| Forged `dmarc=pass` **below** the real header with `dmarc=none` | held; nothing runs |
| Customer sends `#status solved` | shown as text; status follows the normal reply rule |
| Verified reply to a note notification | internal note |

### 4. Portal (Story 4)

| Do | Expect |
|---|---|
| Request links for a known and an unknown address | same page; one email |
| `GET` the link repeatedly, then confirm in a browser | works once; a second use fails |
| Two customers load `/support/tickets` alternately, 50 times, with `DISCOURSE_ANON_CACHE_STORE_THRESHOLD=1` | each sees only their own; no `ANON_CACHE_*` key for `/support` |
| Same request with cookies stripped by the load protection | 503 "try again" |
| Open the forum in that browser | signed out; `last_seen_at` unchanged |
| Request another customer's ticket and `SD-99999` | identical 404 |
| Suspend the customer, then reload | session ends |

### 5. Macros (Story 5)

1. As an admin, approve `beta-testers`. As an agent, build a macro with a reply, status, tag and that group.
2. Apply it from the composer, by `#macro`, through the API and from an SLA rule on four tickets: same ticket fields and membership.
3. Try to save a macro naming `partners` or `admins`: refused.
4. Withdraw approval and apply it: other actions complete, and a note says what was skipped.
5. Submit the same application twice: one reply.

### 6. Solving (Story 6)

Solve a ticket with notes. Expect one email per person with `SD-1-transcript.pdf` and no notes in it. Open the rating link without confirming: nothing recorded. Confirm: recorded. Reply on day 5: reopens. Reply after day 14: new linked ticket.

### 7. Participants (Story 7)

| Do | Expect |
|---|---|
| Verified requester CCs a colleague | one "added" email, public replies only |
| Unverified requester CCs a colleague | waits for approval; receives nothing |
| Remove the colleague while a reply email is queued | not sent; portal and forum access end |
| The colleague emails again | held |

### 8. Linked files (Story 8)

Use local test servers and stubbed DNS.

| Link | Expect |
|---|---|
| Trusted public host | attached; link kept |
| Internal host, not approved | not contacted; "awaiting admin approval" |
| Same host, approved for this desk | attached here; still refused for another desk |
| Trusted host redirecting to an unapproved internal address | stops before contact |
| Approved name resolving to `127.0.0.1` or `169.254.169.254` | refused |
| Name whose address changes after the check | only the checked address is contacted |
| 251 MB with a false `Content-Length` | stopped at the limit; note added; no retry |

### 9. Setup and conversion (Story 9)

Convert 500 existing conversations: references in creation order, no email, and nothing new on a second run. Try desk settings as an agent: refused. Turn the feature off: pages return 404 and mail reaches the group inbox as before.

## Load check (SC-003, SC-004)

On a production-like build with 10,000 tickets, request portal pages for 200 signed-in customers at 10 requests a second for one minute. This is about twice the stated peak. Expect a 95th percentile under 300 ms and every response to contain only its customer's references.

## Before release

- [ ] Every row in the plan's "Security-Critical Design" table has a passing test.
- [ ] Sign-in and rating tokens do not appear in Rails logs, `EmailLog`, `IncomingEmail` or exports.
- [ ] Beta sites have a trusted authentication ID configured.
