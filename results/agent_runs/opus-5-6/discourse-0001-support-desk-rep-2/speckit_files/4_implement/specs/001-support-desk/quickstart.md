# Quickstart: validating Support Desk

Scenarios that show the feature works end to end. Behaviour is defined in the [contracts](./contracts/) and [data model](./data-model.md).

## Setup

```bash
bundle install && pnpm install
LOAD_PLUGINS=1 bin/rake db:migrate
LOAD_PLUGINS=1 RAILS_ENV=test bin/rake db:migrate
bin/dev
```

Site settings (console or `/admin/site_settings`):

| Setting | Value | Why |
|---|---|---|
| `support_desk_enabled` | true | Off by default |
| `email_in`, `manual_polling_enabled` | true | Receive mail |
| `reply_by_email_address`, then `reply_by_email_enabled` | `reply+%{reply_key}@example.com`, true | Personal reply addresses |
| `email_in_authserv_id` | `mx.example.com` | Allows verified senders |
| `authorized_extensions` | add `dmp`, `zip`, `txt` | Only images are allowed by default |

Create the groups `support` (incoming address `help@example.com`), `support-leads` and `beta-testers`. As an admin, create a desk at `/admin/plugins/support-desk/desks` with prefix `SD`.

Deliver test mail with an admin API key:

```bash
curl -X POST http://localhost:3000/admin/email/handle_mail \
  -H "Api-Key: $KEY" -H "Api-Username: system" \
  --data-urlencode "email_encoded=$(base64 -w0 message.eml)"
```

A message is verified when it has
`Authentication-Results: mx.example.com; dmarc=pass header.from=example.org`. Leave the header out for an unverified one. Use a new `Message-ID` every time, since repeats are ignored.

## Automated checks

```bash
bin/rspec plugins/support-desk/spec
bin/rspec spec/lib/email/receiver_spec.rb spec/services/post_alerter_spec.rb \
          spec/lib/upload_creator_spec.rb spec/jobs/clean_up_unused_staged_users_spec.rb
bin/rspec plugins/discourse-assign/spec
bin/qunit plugins/support-desk/test/javascripts
bin/lint --fix --recent
```

Run them with `LOAD_PLUGINS=1`. Existing receiver, alerter and upload specs must pass unmodified, with the plugin loaded but disabled (SC-011). System specs also need the plugin's JavaScript: `RAILS_ENV=test LOAD_PLUGINS=1 bin/rake assets:precompile:build_plugins`.

## Scenarios

**1. Tickets and references (US1)**
1. Email the desk from `ana@example.org`. Expect ticket `SD-1`, status New, and an acknowledgement starting `[SD-1]`.
2. Reply from Ana without threading headers, subject `question about sd 1`. Expect the reply on `SD-1` and no new ticket.
3. Send `SD-1` from `eve@example.net`. Expect a held message, no participant and no mail to Eve.
4. Approve it. Expect a public reply, with Eve a participant.

**2. Working a ticket (US2)**
1. As an agent, reply and add a note. Expect one email to Ana, with the reply only.
2. Give Ana a full account in a group listed in `whispers_allowed_groups`. Expect no sign of the note in her topic view, search, notifications, `/t/:id.json`, unread counts or MessageBus messages.
3. As an agent of another desk, open the ticket. Expect it to be refused.

**3. Portal (US3)**
1. Ask for a link for Ana, then for an unknown address. Expect identical pages, and one email.
2. Open the link twice with GET. Expect it to still work. Confirm. Expect the ticket list, and the forum still signed out.
3. With the anonymous cache on, load `/support` as Ana and as Eve within seconds. Expect each to see only their own list, and no `X-Discourse-Cached` header.
4. Remove Eve from the ticket. Expect 404 on her next request, including for an attachment link she already had.

**4. Mailbox and forgery (US4)**
1. Send a verified agent email starting `#status solved`. Expect the ticket solved and the command line gone.
2. Send the same without the authentication header. Expect a held message, no status change, no customer mail and a notice to the agent.
3. Send one with `dmarc=none` and a second, injected `dmarc=pass`. Expect it to be unverified.

**5. Macros (US5)**
1. Allow `beta-testers`, and create a macro with a reply, a status and the group. Apply it from the composer, by email, by API and by rule. Expect the same result, apart from the FR-036 differences.
2. Remove `beta-testers` from the list and apply again. Expect the group step refused, the others done, and a note.
3. Repeat an API call with the same `idempotencyKey`. Expect no second reply.

**6. CC (US6)**
1. Verified reply from Ana with a new CC. Expect one "added" email with public replies only.
2. The same, unverified. Expect a proposal, no new user and no email.

**7. Solving (US7)**
1. Solve a ticket with notes. Expect one email per customer. Once transcripts are approved, expect `SD-1-transcript.pdf` with it, read it with `pdf-reader` and check that no note text is present.
2. Open the rating link with GET. Expect no rating until confirmed.
3. Reply 13 days later (reopens) and 15 days later (new linked ticket).

**8. Linked files (US8)**

Covered mostly by specs, because it needs name resolution to be controlled: a trusted public host succeeds; an unapproved internal host waits for approval; a redirect to an internal or loopback address is refused; an approved host that resolves to `169.254.169.254` is refused; an HTML answer fails and is retried after 5 and 30 minutes.

**9. Setup (US9)**
1. As a lead, try to change groups or approve a host by calling the endpoint directly. Expect 403.
2. Convert existing conversations. Expect numbers in creation order, and no `EmailLog` rows.
3. Turn the plugin off. Expect `/support` and `/api/support-desk/tickets` to give 404 and group inboxes to behave as before.

## Load check (SC-006)

Seed 20,000 tickets, then run 5,200 portal page views over 20 minutes, alongside 1,400 solves in an hour with a running Sidekiq. Expect the 95th percentile under 300 ms for the list and ticket pages.

`plugins/support-desk/script/portal_load_check.rb` does this. Its first lines show how to run it. It takes one minute at the target rate by default; `--minutes` and `--speed` change that.

### Result, 25 December 2026

Target met. `RAILS_ENV=profile`, 4 web workers, Sidekiq with 5 threads, PostgreSQL 17, all on one shared 192-core machine that other jobs were using heavily.

| Run | Views | Solves | List, 95th percentile | Ticket, 95th percentile | Slowest | Failed |
|---|---|---|---|---|---|---|
| 20 min at the target rate | 5,200 | 467 | 74 ms | 79 ms | 625 ms | 0 |
| 1 min at five times the rate | 1,300 | 117 | 46 ms | 43 ms | 282 ms | 0 |

Earlier runs missed the target, with 95th percentiles of up to 1,033 ms. The causes were outside the portal. With the log in memory, the slowest of 2,782 page actions took 192 ms on the server:

- Looking up the name `localhost` took up to 1.8 s on this machine. The script now uses an address.
- Views were timed inside a Rails process, whose garbage collection stopped it for about 450 ms. They now run in a process of their own.
- The server's log was on a disk that other jobs kept busy, and writing to it blocked the workers. For the results above the log was in memory. A server whose log disk stalls will be slower.
