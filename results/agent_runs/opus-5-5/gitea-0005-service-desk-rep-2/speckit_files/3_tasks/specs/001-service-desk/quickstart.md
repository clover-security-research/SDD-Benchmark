# Quickstart: validating Service Desk

How to prove the feature works end to end. Behaviour details are in [contracts/](contracts/) and [data-model.md](data-model.md); this guide only lists scenarios and expected outcomes.

## Prerequisites

- Build: `make build` (backend + frontend).
- A local mail sink and IMAP server, e.g. [GreenMail](https://greenmail-mail-test.github.io/greenmail/) in Docker: `docker run --rm -p 3025:3025 -p 3143:3143 greenmail/standalone`.
- `custom/conf/app.ini` additions:

```ini
[service_desk]
ENABLED = true

[email.incoming]
ENABLED = true
REPLY_TO_ADDRESS = gitea+%{token}@localhost
HOST = localhost
PORT = 3143
USERNAME = gitea@localhost
PASSWORD = gitea
USE_TLS = false

[mailer]
ENABLED = true
PROTOCOL = smtp
SMTP_ADDR = localhost
SMTP_PORT = 3025
FROM = gitea@localhost

[service]
ENABLE_CAPTCHA = true

[metrics]
ENABLED = true
```

- Data: org `acme` with public repo `acme/support` (desk) and private repo `acme/engine` (escalation target); team `support` with only **Service Desk = Write** and user `agent1`; user `eng1` with write on `acme/engine`; user `cust1` whose activated email is `cust1@example.com`; a non-member `outsider`.

## Automated checks

| Area | Command |
|---|---|
| Unit: address/token parsing, HTML→Markdown, quick-action parser, rate limiter, auto-reply detection | `go test ./services/servicedesk/... ./services/mailer/incoming/...` |
| Unit: permission floor exclusion for the new unit | `go test -run '^TestServiceDeskUnitPermission' ./models/perm/access/` |
| Migration | `make test-migration` |
| Integration: intake, threading, visibility surfaces, escalation, portal, form | `make 'test-integration#TestServiceDesk'` |
| E2E: agent reply vs internal note, escalation in ≤ 3 interactions | `GITEA_TEST_E2E_FLAGS='tests/e2e/service-desk.test.ts' make test-e2e` |
| Lint | `make lint-go lint-js lint-templates`, `make swagger-check` |

## Manual scenarios

1. **Enable desk (Story 8)** — As `acme` owner open `acme/support` → Settings → Service Desk, enable, pick team `support`, set ack text, add `acme/engine` as escalation target. Expect the page to show `gitea+desk-acme-support@localhost` and the form URL `/-/service-desk/acme/support/new`; the admin audit log shows each change.
2. **Email intake (Story 1)** — Send to the desk address from `alice@example.com`, `Cc: bob@example.com`, HTML-only body with an inline image, one remote image (`https://picsum.photos/50`), one image pointing to `http://127.0.0.1/x.png`, and a PDF. Expect within 2 minutes: request #N visible in `/acme/support/desk` for `agent1`; inline and remote image stored as attachments; loopback image replaced by `[image not retrieved: … (not allowed)]`; alice and bob each received an ack with only number, ack text and portal link.
3. **Auto-reply** — Send with `Auto-Submitted: auto-replied`. Expect no request, no mail.
4. **Visibility (FR-024, SC-003)** — As `outsider` and anonymously: `/acme/support/issues`, `/acme/support/issues/N`, `/api/v1/repos/acme/support/issues/N`, `/issues?type=…` search, `/acme.rss`, `/acme/support.atom`, dashboard. Expect 404 or no trace of #N and no `@example.com` addresses. Mention `acme/support#N` from an issue in another repo; `outsider` sees no cross-reference.
5. **Reply vs note (Story 2)** — As `agent1` post an internal note, then a public reply. Expect only one mail to alice and bob, quoting the original message (not the note). As `outsider`, still nothing visible. `agent1` cannot open `/acme/support/src`.
6. **Quick actions** — As `agent1` comment `/label bug` and `/assign @agent1` on separate lines. Expect both applied; `/escalate acme/other` reports "not a configured escalation target".
7. **Threading (Story 3, SC-006)** — Reply to the reply mail from alice; forward and reply from `carol@example.com`; send a fresh mail to the desk address with `In-Reply-To` set to a desk Message-ID. Expect all three on #N, carol added as CC "via message …". Send to `gitea+deskr-<id>-wrongsecret@localhost`: expect nothing added.
8. **Escalation (Story 4, SC-004)** — As `agent1` (no access to `acme/engine`) choose Escalate → `acme/engine` → summary → confirm. Expect an issue in `acme/engine` authored by the desk bot naming `agent1`, labels copied, back-link, no customer addresses. As `eng1` comment and close it; expect two internal notes on #N.
9. **Portal (Story 5)** — Open `/-/service-desk/portal`, submit `alice@example.com` and `nobody@example.com`; identical confirmation, only alice gets a link. Open it: #N listed with public messages only; reuse the link → "expired or used". Reply with a file; it appears on #N. Open a request id alice is not on → 404.
10. **My requests (Story 6)** — Mail the desk from `cust1@example.com`; as `cust1` open `/user/requests`: request listed, public only; request poster is the desk bot, not `cust1`.
11. **Web form (Story 7)** — Submit the form anonymously with captcha and attachment; request created with source "web form", ack sent. Disable the form → 404. Exceed the per-IP limit → "try again later".
12. **Instance off** — Set `[service_desk] ENABLED = false`, restart: settings page, desk tab, form and portal return 404; mails to the desk address are ignored.
13. **Metrics** — `curl -s localhost:3000/metrics | grep gitea_service_desk_` shows request counts by source and escalation count.
