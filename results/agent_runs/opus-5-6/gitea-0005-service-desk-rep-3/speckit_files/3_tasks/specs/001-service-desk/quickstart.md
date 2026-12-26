# Quickstart: validating Service Desk

Contracts: [visibility](contracts/visibility.md), [email](contracts/email.md), [web](contracts/web.md), [API](contracts/api.md), [webhooks and settings](contracts/webhooks.md). Tables: [data-model.md](data-model.md).

## Prerequisites

- A build environment as in `docs/build-setup.md`.
- An IMAP and SMTP server that supports `+` addresses. A local GreenMail container is enough:

```bash
docker run --rm -p 3025:3025 -p 3143:3143 -e GREENMAIL_OPTS='-Dgreenmail.setup.test.all -Dgreenmail.hostname=0.0.0.0 -Dgreenmail.auth.disabled' greenmail/standalone
```

```ini
[service_desk]
ENABLED = true

[mailer]
ENABLED = true
PROTOCOL = smtp
SMTP_ADDR = localhost
SMTP_PORT = 3025
FROM = gitea@example.com

[email.incoming]
ENABLED = true
REPLY_TO_ADDRESS = incoming+%{token}@example.com
HOST = localhost
PORT = 3143
USERNAME = incoming@example.com
PASSWORD = incoming
TRUSTED_AUTHSERV_ID = mx.example.com
```

If the test server does not deliver `+` addresses to the base mailbox, address the envelope to `incoming@example.com` and keep the desk address in `To`.

## Automated checks

```bash
make fmt && make lint-go lint-js lint-css lint-templates
make generate-swagger swagger-check
go test ./models/servicedesk/... ./services/servicedesk/... ./services/mailer/incoming/... ./modules/egress/...
make test-integration#TestServiceDesk
make test-migration
GITEA_TEST_E2E_FLAGS='tests/e2e/service-desk.test.ts' make test-e2e
```

Repeat the integration tests with `GITEA_TEST_DATABASE` set to `mysql`, `pgsql` and `mssql`.

## Scenarios

Setup: organization `halvard`; private repositories `support` and `firmware-ota`; user `agent` in a team whose only unit is Service Desk (write) on `support`; user `engineer` with access to `firmware-ota` only.

| # | Do | Expect |
|---|---|---|
| 1 | As repository admin, enable the desk | Address shown, Desk tab for agents only, audit event |
| 2 | Email the desk with an attachment and one Cc | Request with reporter and CC; both get a confirmation without the submitted text |
| 3 | Send the same message again, then an automatic reply | Nothing new |
| 4 | As `agent`, write a note, then a public reply | Customer gets only the reply, quoting the customer's message |
| 5 | Reply with `/label bug` and `/assign @agent` on own lines | Applied; the email has no command lines |
| 6 | From the customer, send `/close` | Plain text, request stays open |
| 7 | Reply from an unknown address to the reply address | Comment; sender joins and is marked |
| 8 | Remove that participant and send again | Message is held |
| 9 | Send with a forged `Authentication-Results` of another ID and a Gitea user's address | Author is Service Desk, sender unverified |
| 10 | Email an image at `http://127.0.0.1:3000/…` and one that redirects there, with downloads on | No connection, "image unavailable" |
| 11 | Allow `firmware-ota` as owner, escalate as `agent`, comment and close as `engineer` | Notes appear, state closed; `agent` still cannot open `firmware-ota`, `engineer` cannot open the request |
| 12 | Request a sign-in link for a known and an unknown address | Same page; only the known one gets an email |
| 13 | Open the link with `curl`, then in a browser, then again | Works once, in the browser. The token is in no log |
| 14 | In the portal, open another request's URL | Not found |
| 15 | Submit the web form signed out with a Gitea user's address | Unverified, not authored by them |
| 16 | With two confirmed addresses on one account, send from both | Both under My requests |
| 17 | Make `support` public and repeat the URL, search and API checks signed out | Same as a missing issue; no count changes |
| 18 | Add a webhook with "All events" | No request events until desk events are selected |
| 19 | Disable the desk, email it, open the form | Nothing created, form not found, old requests still agent-only |

## Before release

- SC-001: 100 messages with slow images; 95% in the queue within one minute.
- SC-004: replies from Outlook, Gmail, Apple Mail and Thunderbird, including forwarded threads.
- SC-008: sign-in links through common link-rewriting products.
