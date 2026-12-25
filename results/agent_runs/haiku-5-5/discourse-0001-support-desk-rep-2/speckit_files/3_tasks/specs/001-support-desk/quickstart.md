# Quickstart: Support Desk validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Data model**: [data-model.md](./data-model.md) | **Contracts**: [contracts/](./contracts/)

This is a run-and-verify guide. It does not repeat the design. Each scenario links to the contract that defines the behaviour.

## Prerequisites

- A local Discourse development environment (see `docs/developer-guides/docs/02-development-environments/`), with PostgreSQL and Redis running and `bin/rails db:migrate` applied.
- The `discourse-support-desk` plugin checked out at `plugins/discourse-support-desk/`, with its gem installed (`bundle` for Ruby, `pnpm` for JavaScript; see CLAUDE.md).
- `discourse-assign` enabled (the desk depends on it, research R7).
- A test mail inbox or the `Email::Receiver` path for inbound email (see step 4).

## 1. Enable the feature

Use the Rails console (`bin/rails console`) or the admin settings UI:

```ruby
SiteSetting.support_desk_enabled = true
```

Expected: the `/admin/plugins` area lists "Support Desk". The feature is off by default (FR-053).

## 2. Create a desk

Prerequisite: a group with an incoming email address, for example `support` with `incoming_email = "support@example.test"`.

As a site admin, `POST /support-desk/desks` (see [contracts/desk-api.md](./contracts/desk-api.md#desks)):

```bash
curl -s -X POST "$DISCOURSE/support-desk/desks" \
  -H "Api-Key: $ADMIN_KEY" -H "Api-Username: system" \
  -H "Content-Type: application/json" \
  --data '{"desk":{"group_id":<support_group_id>,"agent_group_id":<agents>,"lead_group_id":<leads>,"prefix":"SD"}}'
```

Expected: `201` and a staff action log entry. A group without an incoming address returns `422` (spec US9 scenario 2).

## 3. Run the automated suites

```bash
bin/rspec plugins/discourse-support-desk/spec
bin/qunit plugins/discourse-support-desk/test/javascripts
```

Expected: all green. Focus areas:
- reference allocation and immutability (FR-002)
- subject and header matching (FR-007, [email-commands.md](./contracts/email-commands.md#test-cases-acceptance))
- internal-note visibility across every read path (FR-017, FR-018, SC-005) — see research R0.3
- portal enumeration equality (SC-007)
- redirect and private-address refusal (FR-030, SC-012)

Run `bin/lint --fix` on changed files before handing off (CLAUDE.md).

## 4. Inbound email scenarios

Feed raw messages to the receiver from a Rails runner, so the real routing runs:

```ruby
raw = File.read("/absolute/path/to/fixture.eml")   # a file you create; keep it out of the repo tree
Email::Receiver.new(raw).process!
```

Work through the scenarios in [contracts/email-commands.md](./contracts/email-commands.md#test-cases-acceptance) E1 to E20. Each one names its input and the expected ticket state.

Check the result:

```ruby
ticket = SupportDesk::Ticket.last
[ticket.reference, ticket.status, ticket.priority, ticket.topic.posts.count]
SupportDesk::Event.where(ticket: ticket).order(:created_at).pluck(:kind, :actor_user_id)
```

Expected for scenario E11: the ticket is `solved`, one solved email was enqueued, and the post text has no `#status` line.

## 5. Agent workflow in Discourse

1. Open a ticket topic as an agent (sidebar shows status, priority, assignee, SLA due, requester, participants, linked files).
2. Change status and assignee. Each change appears in the timeline with the agent as actor (US2 scenario 4).
3. Post a public reply, then an internal note. As a requester, confirm the note is not visible (FR-017).
4. Export the transcript: `GET /support-desk/tickets/:id/transcript.pdf` contains both replies and the note (FR-043).

## 6. Macro in four paths

Create the macro from [contracts/desk-api.md](./contracts/desk-api.md#macros), the "Grant beta access" example. Apply it to four tickets:

1. Composer (Apply macro in the ticket view)
2. Email: a reply starting with `#macro grant-beta`
3. API: `POST /support-desk/tickets/:id/macros/:macro_id/apply`
4. SLA: a rule "Pending for 1 day, apply macro" (minimum is 1 day, data-model). Set the ticket's `status_changed_at` one day back in the console, then run the scheduled SLA job manually

Expected (SC-006): all four tickets end in the same status and tags, and the requester is in group `beta-testers` on each. The timeline records the actor, `system` for the SLA path (FR-024).

## 7. Portal

1. Visit `/support/<desk-slug>` as an anonymous visitor. Enter the requester's email.
2. Read the response. It must be the same for an address with tickets and one without (SC-007).
3. Open the sign-in email and follow the link within 30 minutes. Confirm the ticket list shows the ticket (FR-037).
4. Open the ticket, reply, and mark it solved. The reply appears as the requester (US5 scenario 6).
5. Check that the forum shows no signed-in state in the same browser, and that no internal note appears anywhere in the portal (SC-008, SC-005).
6. Follow the sign-in link a second time. Expect the "request a new link" page (US5 scenario 3).

## 8. Linked files

1. Send a requester email with a link to a trusted host (for example `drive.google.com`) and a link to an untrusted host.
2. Check that the trusted file attaches to the reply and the link stays in the post. The untrusted link must not be fetched (FR-032).
3. Add a lead-trusted internal host and repeat. The file must attach even if the host resolves to a private address (FR-029).
4. Point a trusted link at a redirect to a private address. It must be refused (FR-030, SC-012).

## 9. Solve, transcript and rating

1. Solve a ticket with public replies and an internal note.
2. The solved email has `[SD-1042]` in the subject, a transcript named `SD-1042-transcript.pdf` (when under the attachment limit), and the rating link (FR-041, FR-042, FR-044).
3. The customer transcript has no internal note.
4. Open the rating link, choose Good, and submit. The rating appears on the ticket (FR-044).
5. Reply within 14 days: the ticket returns to `open`. Reply after 14 days (set `solved_at` back in the console): a new linked ticket is created (FR-045).

## 10. Load check (release-day burst)

Scripted burst of 1,400 portal ticket page loads in 20 minutes, plus concurrent inbound email. Expected (SC-003): 95% of portal page loads under 300 ms, and no email backlog over 5 minutes. Run against a staging site, not a developer machine.

## Troubleshooting

| Symptom | Check |
|---|---|
| Reply makes a new ticket | Subject reference matches the desk prefix and number; headers present (research R0.4) |
| Commands ignored | Sender is agent-group member, from their own address, and `ensure_authenticated!` passes (research R2) |
| Internal note visible to a requester | Desk-aware visibility rule not applied on that read path (research R0.3). File a bug and block the release. |
| Download never attaches | Host is trusted for this desk; check the retry schedule and the agent note with the failure reason |
