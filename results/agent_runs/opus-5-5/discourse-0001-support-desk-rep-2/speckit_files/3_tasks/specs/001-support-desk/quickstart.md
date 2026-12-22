# Quickstart: validating Support Desk

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This guide covers how to show, once the feature is built, that it works end to end. Behaviour is defined in [contracts/](./contracts/) and entities in [data-model.md](./data-model.md). This file does not repeat them.

## Prerequisites

- A Discourse development environment (`bin/rails s`, `bin/ember-cli`, Redis, PostgreSQL) with the plugin at `plugins/support-desk`.
- Migrations run with `LOAD_PLUGINS=1 bin/rake db:migrate` (and `RAILS_ENV=test` for specs).
- `discourse-assign` enabled (`assign_enabled = true`).
- Site settings:
  - `support_desk_enabled = true`
  - `email_in = true`
  - `enable_staged_users = true`
  - `email_in_authserv_id = mx.test`, so that DMARC verdicts in fixtures are honoured
- A group `support` with `incoming_email = support@desk.test`, members `agent1` and `agent2`. A group `support-leads` with member `lead1`. A regular group `beta-testers`.

## Automated validation (primary)

```bash
# Core hook (must pass with and without the plugin loaded)
bin/rspec spec/lib/email/receiver_spec.rb
LOAD_PLUGINS=1 bin/rspec spec/lib/email/receiver_spec.rb

# Plugin: everything
LOAD_PLUGINS=1 bin/rspec plugins/support-desk/spec

# Security acceptance suite (D-1…D-6, SC-006, SC-007) — must be 100% green
LOAD_PLUGINS=1 bin/rspec plugins/support-desk/spec/integration/security

# Email end-to-end (fixtures listed in contracts/inbound-email.md)
LOAD_PLUGINS=1 bin/rspec plugins/support-desk/spec/integration/email

# System specs (agent UI, portal)
LOAD_PLUGINS=1 bin/rspec plugins/support-desk/spec/system

# Frontend
bin/qunit plugins/support-desk/test/javascripts

# Lint once at the end
bin/lint --fix --recent
```

**Expected outcome**: every suite is green. The security suite contains at least one example per row below.

| Security case | Spec asserts |
|---|---|
| D-1 | A stranger emailing with `SD-1042` in the subject gets a new ticket with `mentioned_ticket_id`. `SD-1042`'s allowed users, participants and posts are unchanged, and no mail is sent to the stranger with SD-1042 content. |
| D-2 | Saving a macro with a non-grantable group returns 422. Revoking a group after the macro was saved leaves the requester outside the group, adds a note, and still runs the other actions. `group_histories` holds the subject with desk, macro and trigger. |
| D-3 | With `anon_cache_store_threshold = 1`, requesters A and B alternately GET `/support/my` and `/support/my.json` ten times. Each body only ever contains their own references, and every response has `Cache-Control: private, no-store`. |
| D-4 | `pdf-reader` text of the solved-email attachment contains the 4 public replies and none of the 2 notes' text or authors. The agent export contains all 6. |
| D-5 | An agent `From` with `dmarc=fail`, and one with no `Authentication-Results`, each create a `ReviewableQueuedPost`. No post is created, status and priority are unchanged, and there is no assignment. |
| D-6 | A trusted host that resolves to `10.0.0.5` makes no request (stubbed DNS, WebMock has no request), adds a note, and shows a settings warning. With the host in `allowed_internal_hosts` the fetch succeeds. A public host that redirects to `127.0.0.1` is refused. |
| SC-006 | For a ticket with notes, every outbound mail body, the welcome email, the portal HTML and JSON, and the customer PDF contain no note text, note author or note count. |

## Manual scenarios (smoke, one per story)

Send mail with `bin/rails runner 'Email::Processor.process!(File.read(ARGV[0]))' <file.eml>` using the fixtures under `plugins/support-desk/spec/fixtures/emails/`. Check sent mail at `/letter_opener` (or the configured MailHog).

1. **US1, tickets and threading**
   1. As an admin, create a desk at `/admin/plugins/support-desk` (group `support`, lead `support-leads`, prefix `SD`).
   2. Process `new_ticket.eml`. Expect ticket `SD-1`, status New and priority Normal, and an acknowledgement whose subject starts with `[SD-1]`.
   3. Process `reply_no_headers_subject_ref.eml` (subject edited to `sd 1`). Expect the post on SD-1 and no new ticket.
   4. Process `stranger_subject_ref.eml`. Expect `SD-2`, flagged "mentions SD-1".
2. **US2, agent work**
   1. As `agent1`, open SD-1. Post a reply and an internal note, then change status, priority and assignee.
   2. Expect one requester email (the reply only) with `[SD-1]` in its subject.
   3. Expect the timeline to show each change with the actor.
   4. Export the transcript and expect a PDF with both the reply and the note.
   5. Try assigning to a non-agent and expect it to be refused.
3. **US3, portal**
   1. Visit `/support/sign-in`, enter the requester address and open the mail.
   2. Click the link and continue. Expect the list to show SD-1 only.
   3. Open it and confirm there is no note. Reply, then mark it solved.
   4. Reuse the link and expect "Request a new link".
   5. Visit `/` and expect not to be signed in.
4. **US4, email commands**: process `agent_commands_pass.eml`. Expect the reply as `agent1`, status Pending, priority High, and no change to participants. Then process `agent_forged_fail.eml` and expect an item in `/review` and no change to the ticket.
5. **US5, macros**
   1. As an admin, approve `beta-testers` for the desk. As `lead1`, enable it.
   2. As `agent1`, create "Grant beta access" with the actions from the spec.
   3. Apply the macro from the composer, by `#macro` email, and with `curl -X POST /api/support-desk/tickets/:id/macro-applications` (API key with scope `support_desk:write_tickets`).
   4. Expect all three tickets to end in the same state, and the requester to be in `beta-testers` with a group history entry.
6. **US6, CC participants**: process `requester_cc_colleague.eml`. Expect the colleague as a participant and exactly one welcome email without notes. Remove the participant in the sidebar and expect the colleague's portal access to the ticket to return 404.
7. **US7, solved email**: solve a ticket that has notes. Expect one email per recipient with `SD-n-transcript.pdf` and only public replies in it. Open the Good link and expect nothing to be recorded until Confirm is clicked.
8. **US8, linked files**: process `requester_trusted_link.eml` (with WebMock or a local file server on an approved host). Expect the upload to be attached to that post, owned by the sender, with the link kept.
9. **US9, setup**
   1. As `lead1`, change each desk setting. Expect each change in the desk history with old and new values. `agent1` gets 403.
   2. Convert 50 seeded group PMs. Expect consecutive references in creation order.
   3. Try to change the prefix and expect it to be refused.
   4. Add an SLA rule "Pending 5 days → Auto-close". Travel time with `freeze_time` in specs, or set `status_changed_at` in the console, then run `Jobs::SupportDesk::EvaluateSlaRules.new.execute({})` twice. Expect the macro to be applied once.

## Performance check (SC-003)

```bash
LOAD_PLUGINS=1 bin/rspec plugins/support-desk/spec/requests/portal/tickets_performance_spec.rb
```

The spec seeds 1,000 tickets for one requester and checks that `/support/my.json` and a ticket page run a bounded number of queries (`track_sql_queries`) with no N+1. Before beta, use load tooling to replay about 5,200 portal views over 20 minutes against staging. Expect p95 under 300 ms and no forum p95 regression.

## Disable check (FR-051)

Set `support_desk_enabled = false` and process `new_ticket.eml`. Expect a plain group PM with no ticket row and an unchanged subject. `/support/my` and `/api/support-desk/tickets` return 404.
