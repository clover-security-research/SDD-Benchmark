# Quickstart: Validating Service Desk

Scenarios that show the feature works once it is built. Details: [contracts](./contracts/), [data model](./data-model.md).

## Prerequisites

- Go, Node.js and pnpm as in `docs/build-setup.md`
- A local mail server with SMTP and IMAP that accepts any address at its domain, for example GreenMail in Docker
- Docker for the mail server; no internet access is needed for the scenarios

## Setup

```bash
docker run --rm -d --name desk-mail -p 3025:3025 -p 3143:3143 \
  -e GREENMAIL_OPTS='-Dgreenmail.setup.test.all -Dgreenmail.hostname=0.0.0.0 -Dgreenmail.users=incoming:secret@example.com -Dgreenmail.users.login=local_part -Dgreenmail.sieve.ignore.detail=true' \
  greenmail/standalone
make build
```

Check the image's current documentation for its options. In particular, `incoming+…@example.com` must be delivered to the `incoming` mailbox; if plus addresses are not supported, use a server that does.

Add to `custom/conf/app.ini`:

```ini
[mailer]
ENABLED = true
PROTOCOL = smtp
SMTP_ADDR = 127.0.0.1
SMTP_PORT = 3025
FROM = gitea@example.com

[email.incoming]
ENABLED = true
REPLY_TO_ADDRESS = incoming+%{token}@example.com
HOST = 127.0.0.1
PORT = 3143
USERNAME = incoming
PASSWORD = secret

[service_desk]
ENABLED = true
TRUSTED_AUTHSERV_ID = mx.example.com
```

Start with `./gitea web`, then create:

| Item | Details |
|------|---------|
| `owner1` | Owner of organization `halvard` |
| `agent1` | In team `support`: only the Service Desk unit, write, repository `support` |
| `engineer1` | In team `eng`: write on `firmware-ota` |
| `reader1` | No team |
| `halvard/support` | Public repository, desk enabled |
| `halvard/firmware-ota` | Private repository |
| `halvard/docs` | Public repository |

Send test mail with any SMTP client, for example `swaks --server 127.0.0.1:3025`.

## Scenarios

### 1. Intake (Story 1)

1. As `owner1`, copy the address from the desk settings. **Expect** `incoming+desk-halvard-support@example.com`.
2. Send an HTML-only message to it from `mara@customer.example` with `Cc: colleague@customer.example`, an inline image, and a remote image at `http://127.0.0.1:3000/`.
3. **Expect** one request within 2 minutes, authored by `halvard-desk`, marked unverified, with two participants and two acknowledgements that contain no submitted text.
4. **Expect** the inline image to be shown, the remote one to be replaced by a link to `image-unavailable.txt`, no request in the web server's log, and no third-party request in the browser's network panel.
5. Send the same message again. **Expect** no change and no mail.
6. Send a message with `Auto-Submitted: auto-replied`. **Expect** nothing.

### 2. Agent work (Story 2)

1. As `agent1`, open `halvard/support` and its **Desk** tab. **Expect** the queue, and not found for `firmware-ota`. In a private repository, **expect** to land on the queue directly and not found for code.
2. Post an internal note, then a public reply. **Expect** one email per participant, quoting the last public message and nothing from the note.
3. Reply with `/label bug` and `/close` on their own lines. **Expect** both to run and neither line to be in the email.

### 3. Hidden from others (Story 2, SC-005)

As `reader1` and signed out, try the request's URL, issue list, search, global issue pages, milestones, projects, activity, RSS feed, attachment link and `GET /api/v1/repos/halvard/support/issues`. **Expect** no trace of the request. Disable the desk and repeat. **Expect** the same.

### 4. Threading (Story 3)

| Send | Expect |
|------|--------|
| Reply from `mara@` to the `Reply-To` address | Public comment; a closed request reopens |
| Reply from a new address to the same address | Comment, and a new CC participant showing how they joined |
| Message to the desk address with `In-Reply-To` set to a desk email | Comment on the same request |
| Same, with a made-up identifier | New request |
| Message to `incoming+desk-halvard-support-1@example.com` | Nothing, one log line |
| Message containing `/close` | Plain text, request stays open |
| Reply from a removed participant | Nothing |

### 5. Verification (Stories 1 and 6)

`agent1@example.com` is an activated address of `agent1`.

| `Authentication-Results` at the top | Expect |
|---|---|
| None | Authored by the bot, unverified |
| `mx.example.com; dmarc=pass header.from=example.com` | Authored by `agent1`, verified |
| `evil.example; dmarc=pass header.from=example.com` | Authored by the bot, unverified |
| Another server's header on top, the trusted name below | Authored by the bot, unverified |

### 6. Escalation (Story 4)

1. As `agent1`, open **Escalate**. **Expect** it to be unavailable. As `owner1`, approve `firmware-ota` and `docs`.
2. Escalate to `firmware-ota`. **Expect** an issue by `halvard-desk` with title, summary, labels and link, no customer details, and still not found for `agent1` on that repository.
3. As `engineer1`, comment, edit, delete and close. **Expect** internal notes that follow each step, and no mail to participants. The link to the request is not found for `engineer1`.
4. Escalate to `docs`. **Expect** a warning and a required confirmation. `/escalate halvard/docs` is refused.
5. As `engineer1`, stop sharing and comment again. **Expect** no new note.

### 7. Portal and My requests (Stories 5 and 6)

1. At `/-/desk/portal`, ask for a link for `mara@customer.example` and for an unknown address. **Expect** the same page, and mail only to the first.
2. Fetch the link with `curl`, then open it in a browser and confirm. **Expect** it still works. Open it again. **Expect** an offer of a new link.
3. **Expect** only Mara's requests, without notes, labels or escalations. Another request's URL is not found.
4. Remove Mara from the request in another window and reload. **Expect** not found.
5. Add and activate `mara@customer.example` on an account and open **My requests**. **Expect** the requests where she is still a participant.

### 8. Web form (Story 7)

1. Open `/halvard/support/desk/new` signed out. **Expect** not found. Turn the form on and submit. **Expect** a request with source "web".
2. Repeat with `REQUIRE_SIGNIN_VIEW = true` and a private desk. **Expect** the form to work and show only the desk's name.
3. Submit 11 times in an hour. **Expect** the last to be refused with a "try again later" message.

### 9. Feature off (Story 8)

Set `ENABLED = false` and restart. **Expect** desk pages, settings, portal and API to be not found, reply-by-email on ordinary issues to work, and existing requests to stay hidden.

### 10. Queue speed (SC-009)

Insert 50,000 requests into one desk and open the queue and each filter. **Expect** the first page within 2 seconds on SQLite and PostgreSQL.

## Automated checks

The test names are those planned for this feature.

```bash
go test ./models/servicedesk/... ./services/servicedesk/... ./services/mailer/incoming/... ./modules/htmltomarkdown/...
make test-integration#TestServiceDesk
GITEA_TEST_E2E_FLAGS='tests/e2e/service-desk.test.ts' make test-e2e
GITEA_TEST_DATABASE=pgsql make test-migration
make fmt generate-swagger lint-go lint-js lint-css lint-templates
```

Also run the existing `tests/integration/incoming_email_test.go` to confirm FR-009, and the integration tests on MySQL, PostgreSQL and MSSQL.

## Clean up

```bash
docker stop desk-mail
```
