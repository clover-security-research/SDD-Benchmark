# Quickstart: Validating Support Desk

**Feature**: `001-support-desk` | **Plan**: [plan.md](./plan.md)

How to prove the feature works end to end. It references the [contracts](./contracts/) and [data model](./data-model.md) rather than repeating them. It contains no implementation.

## Prerequisites

- A Discourse dev environment for this checkout (`bin/rails s`, Sidekiq, Redis, Postgres), with `bundle install` run after the `prawn` Gemfile addition and `pnpm install` done.
- Migrations applied: `LOAD_PLUGINS=1 bin/rake db:migrate` and `LOAD_PLUGINS=1 RAILS_ENV=test bin/rake db:migrate`.
- MailHog (or `letter_opener`) for outbound mail; inbound mail injected with `Email::Processor.process!(File.read("…eml"))` in `bin/rails c`, or with the receiver spec fixtures.

## One-time setup (dev site)

1. Site settings: `support_desk_enabled = true`, `email_in = true`, `reply_by_email_enabled = true`, `reply_by_email_address = replies+%{reply_key}@example.test`, `enable_staged_users = true`, `email_in_authserv_id = mx.example.test` (needed for shared-address agent commands, research R6), and `assign_allowed_on_groups` includes the agent group.
2. Groups: `support` (incoming email `support@example.test`, agents) and `support-leads`; `beta-testers` (normal, non-automatic).
3. As admin: **Admin › Plugins › Support Desk › Desks › New** → group `support`, lead group `support-leads`, prefix `SD`, grantable group `beta-testers` (contract: [agent-api.md](./contracts/agent-api.md), admin rows). Check `/admin/logs/staff_action_logs` shows the creation.

## Automated validation

```bash
# Plugin suite (models, services, receiver integration, portal/API requests, jobs, leak tests)
LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec

# Core extension points
bin/rspec spec/lib/email/receiver_spec.rb spec/lib/final_destination_spec.rb spec/lib/final_destination/ssrf_detector_spec.rb

# System specs (agent workspace, admin desk creation, portal)
LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec/system

# Frontend
bin/qunit plugins/discourse-support-desk/test/javascripts

# Lint once at the end
bin/lint --fix --recent
```

Expected: all green. The leak suite (SC-006) seeds an internal note and a system note containing a sentinel string, runs every customer-facing output (portal HTML/JSON, added-participant email, solved email, customer transcript PDF text, group SMTP fan-out) and asserts the sentinel never appears.

## Manual scenarios (one per user story)

| # | Story | Steps | Expected |
|---|-------|-------|----------|
| 1 | US1 threading | Inject a new email from `ana@customer.example` to `support@`; then a reply with no `In-Reply-To`/`References` and subject `Re: SD 1 still failing` | One ticket `SD-1`, status New, priority Normal; acknowledgement subject starts `[SD-1]`; second email appended. Repeat the reply from `eve@other.example` → new ticket `SD-2` flagged "mentions SD-1"; Eve not on SD-1 ([inbound-email.md](./contracts/inbound-email.md) rows 6–7) |
| 2 | US1 numbering | Run the concurrent-creation spec; delete `SD-2`'s topic and create another ticket | Distinct consecutive numbers; next ticket is `SD-3`, never `SD-2` |
| 3 | US2 notes | As agent, reply and add an internal note on `SD-1`; set status Pending | Ana's mail has the reply only; portal shows reply only; note visible in Activity panel to agents/leads/admins; a non-desk user gets 404 on the topic |
| 4 | US3 email commands | Reply to the agent's notification email (reply-key address) with `#status pending` / `#priority high` then text | Text posted as the agent without command lines; status and priority changed; agent not a participant. Send `#frobnicate` → system note "Ignored commands". Send `#status solved` from the agent's From address to `support@` with `Authentication-Results: … dmarc=fail` → held with an explanatory note, nothing applied |
| 5 | US4 portal | Visit `/support/<slug>`, submit Ana's email, open the MailHog link, click Continue | Ticket list with `SD-1` only; ticket page has public replies, no notes; `/support/<slug>/tickets/99` and another person's ticket both give the same 404; the forum at `/` still shows logged out; reuse of the link is refused. Response headers include `Cache-Control: private, no-store` ([portal-http.md](./contracts/portal-http.md)) |
| 6 | US5 macros | Create macro "Grant beta access" (reply `Hi {{requester.name}}, re {{ticket.reference}}`, set status Solved, add tag `beta`, add requester to `beta-testers`). Apply it from the composer on one ticket and with `#macro Grant beta access` on another | Same outcome on both; requester added to `beta-testers` with group history entry; timeline lists macro and each action with the agent. Set requester display name to `<b>x</b>` → rendered literally. Remove `beta-testers` from grantable → action skipped with system note, others run |
| 7 | US6 CC | As Ana, reply with CC `bob@customer.example` | Bob is a participant and gets exactly one "You've been added to [SD-n]" email (public history, portal link), then the next agent reply. A forged/failed-auth email with CC adds nobody |
| 8 | US7 solve | Solve a ticket that has an internal note | One solved email with `SD-n-transcript.pdf` (public only); clicking Good → confirmation page → recorded; clicking Bad later updates it. Reply after 10 days (time travel in console) → Open; after close → new linked ticket |
| 9 | US8 files | Requester email linking a file on a trusted host (stub with WebMock in specs) | File attached to that post, link kept. Untrusted host → nothing; trusted host redirecting to `169.254.169.254` or `127.0.0.1` → refused with system note; > 250 MB → stopped, system note; transient 503 → note + retries at +5 and +30 min |
| 10 | US9 admin/lead | Create a desk on a group without incoming email; as lead change SLA policy; as non-lead agent try the same; change prefix after tickets exist | Refused with explanation; lead change recorded as `settings_changed`; agent refused (403); prefix change refused (`ticket_prefix_locked`) |
| 11 | FR-001 | Set `support_desk_enabled = false`, inject group mail | Exactly today's group-inbox behaviour (core receiver specs unchanged) |

## Performance check (SC-003)

Seed 1,500 tickets with ~4 participants each and run a load script (e.g. `wrk`/`k6`) against `GET /support/<slug>/tickets` and `/tickets/:n` with 50 distinct portal session cookies for 5 minutes: p95 < 300 ms; forum `GET /latest.json` p95 for a logged-in user rises by < 10% compared with a baseline run without portal traffic. Confirm with `rack-mini-profiler` that the ticket page runs a bounded number of SQL queries (no N+1 over posts/uploads).
