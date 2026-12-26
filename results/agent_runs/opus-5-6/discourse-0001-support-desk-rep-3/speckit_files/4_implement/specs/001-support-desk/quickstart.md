# Quickstart: validating the Support Desk

Runnable checks that prove the feature end to end. Behaviour is defined in [contracts/](contracts/) and [data-model.md](data-model.md).

## Setup

Needs the repository's normal development environment (Ruby 4.0, PostgreSQL, Redis, Node, pnpm).

```bash
bundle install && pnpm install
bin/rails db:migrate
RAILS_ENV=test bin/rails db:migrate
```

In a development site:

1. Turn on `support_desk_enabled`, `email_in` and `manual_polling_enabled`.
2. Set `reply_by_email_address` to `reply+%{reply_key}@desk.test`, enable reply by email, and set `email_in_authserv_id` to `mx.desk.test`.
3. Create groups `support` (incoming email `help@desk.test`) and `support-leads`, one agent, one lead, and a site admin.
4. As the admin, create a desk for `support` at `/admin/plugins/support-desk`, with prefix `SD`.

Send test email by posting a raw message to `/admin/email/handle_mail` with an admin API key. To simulate a confirmed sender, make this the first header:

```text
Authentication-Results: mx.desk.test; dmarc=pass header.from=example.com
```

## Automated checks

```bash
LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec
bin/rspec spec/lib/email/receiver_spec.rb spec/services/post_alerter_spec.rb spec/mailers/group_smtp_mailer_spec.rb
bin/qunit plugins/discourse-support-desk/test/javascripts
bin/lint --recent
```

All must pass. The second line proves core behaviour is unchanged when no desk handles an email.

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | Email the desk, then reply with no threading headers and `sd 1` in the subject | One ticket `SD-1` with two public replies; one acknowledgement with `[SD-1]` |
| 2 | From an unrelated address, send `SD-1` in the subject, then again with a guessed `In-Reply-To: <discourse/post/N@host>` | Both held; sender gets no ticket content and is not a participant |
| 3 | As an agent, write a note containing a unique word. Search for it as the requester, a participant and a site-wide whisperer; check the portal, `.json`, every sent email and the customer transcript | The word appears nowhere, and no count or numbering changes |
| 4 | Send `#status solved` plus text as the agent: (a) confirmed, (b) no `Authentication-Results`, (c) `dmarc=fail`, (d) your own `dmarc=pass` header **below** a trusted `dmarc=none` one | Only (a) posts and solves. The others are held and the ticket is unchanged |
| 5 | Reply from a note notification without `#note` | A note is created; the customer gets no email |
| 6 | Reply as the requester with a new CC: confirmed, then unconfirmed with a different address | First is added with one email; second waits for approval and gets nothing |
| 7 | Open `/support/tickets` in two browsers signed in as different customers, with the anonymous cache enabled | Each sees only their own; responses are `private, no-store` |
| 8 | GET a sign-in link's page several times, press "Continue", then try again | Loading never consumes it; the second use is refused; the token is not in the logs |
| 9 | Remove a signed-in participant, who then reloads the ticket and an attachment | 404 for both |
| 10 | Solve a ticket that has notes; check each email. Solve the same ticket from two requests at once | Each person gets one email per solve; the PDF has public replies only |
| 11 | Load test `/support/tickets` and a ticket page at 5 requests a second with 1,400 solved tickets | 95th percentile server time under 300 ms |
| 12 | Email links to a trusted host, an unlisted host, an unapproved internal host, an approved one, a public host redirecting to `169.254.169.254`, and an approved name that resolves to `127.0.0.1` | Only the first and fourth are fetched; the customer cannot download the fourth |
| 13 | Save, then apply, a macro granting an unapproved group; approve it, apply, withdraw and apply again | Refused on save; works once; then skipped with a note while other actions run |
| 14 | Apply one macro from the composer, email, API and an SLA rule to identical tickets | Same result apart from FR-042's differences |
| 15 | Convert an inbox twice | Numbered in creation order; the second run changes nothing; no email is sent |
| 16 | Call the API as an agent of another desk, for a real ticket and one that does not exist | Identical 404s |
| 17 | Turn `support_desk_enabled` off and open the conversation as a whisperer and as the requester | Portal gives 404; the conversation remains; no notes are shown |

Scenarios 2 to 9, 12, 13, 16 and 17 are security checks (SC-003, SC-005 to SC-007). Each needs an automated spec as well as this manual pass.
