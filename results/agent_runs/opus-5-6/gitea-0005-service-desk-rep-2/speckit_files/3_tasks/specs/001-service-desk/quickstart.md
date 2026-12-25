# Quickstart: Validating Service Desk

How to check that the feature in [plan.md](./plan.md) works end to end. Commands run from the repository root. The tests named here are created during implementation and do not exist yet.

## Prerequisites

- Go and Node.js/pnpm as described in `docs/build-source.md`
- For the manual scenarios: a test mail server with SMTP and IMAP, one mailbox that receives `incoming+*@example.test`, and two customer mailboxes. Sender verification also needs the server to add `Authentication-Results`.

Settings in `custom/conf/app.ini`, see [configuration.md](./contracts/configuration.md):

```ini
[service_desk]
ENABLED = true

[mailer]
ENABLED = true
; SMTP settings of the test server

[email.incoming]
ENABLED = true
REPLY_TO_ADDRESS = incoming+%{token}@example.test
TRUSTED_AUTHSERV_IDS = mx.example.test
; IMAP settings of the test server
```

```bash
make build
./gitea web
```

Test data: organization `acme` with private repositories `support` and `firmware`, public repository `docs`, a team `helpdesk` with only the Service Desk permission (write), and users `owner`, `agent` (in `helpdesk`), `engineer` (write on `firmware`) and `reader` (no team).

## Automated checks

```bash
make fmt && make lint-go && make lint-js && make lint-css && make lint-templates
make generate-swagger && make swagger-validate

go test ./models/servicedesk/ ./services/servicedesk/ ./services/mailer/... ./modelmigration/v29/
make test-integration#TestServiceDesk
GITEA_TEST_E2E_FLAGS='tests/e2e/service-desk.test.ts' make test-e2e
```

Expected: all pass. Run the integration tests on MySQL, PostgreSQL and MSSQL too, as described in `docs/testing.md`; unique constraints and conditional updates differ between them.

## Scenarios

### 1. Enable a desk (Story 7)

1. As `owner`, open `acme/support` → Settings → Service Desk, enable it and add `helpdesk`.
2. Expected: address `incoming+desk-acme-support@example.test`; `agent` sees the Desk tab but no code, issues or pull requests; the audit log has both changes.
3. Create organization `acme-support` with repository `x`, and organization `acme` repository `support-x`, and enable both desks. Expected: two different addresses.

### 2. Email conversation (Story 1)

1. From customer A, with customer B in Cc, email the desk address.
2. Expected within 2 minutes: request 1 on the Desk tab with subject, body and participants; a confirmation as in [email.md](./contracts/email.md).
3. As `agent`, reply publicly. Expected: A and B each get one email quoting A's message.
4. Reply from A's mail client. Expected: a comment on request 1, no new request.
5. Email `incoming+desk-acme-support-1@example.test`, and the same with a made-up last part. Expected: nothing is created and no answer is sent.
6. Send the message from step 1 again with the same `Message-ID`. Expected: nothing new.

### 3. Forged sender (Story 1, SC-006)

1. Send a message with `From` set to `engineer`'s address, without a trusted header, then with a self-added `Authentication-Results` below the server's own.
2. Expected: the bot is the author, the sender is marked unverified, and lines such as `/close` do nothing.

### 4. Notes and visibility (Story 2, SC-005)

1. As `agent`, add an internal note with an attachment, then a public reply.
2. Expected: the email quotes the last public message; the note is absent from portal, My requests, email, API and webhook deliveries.
3. Make the repository public. As `reader` and signed out, try each surface in [visibility.md](./contracts/visibility.md), including the attachment link. Expected: 404 or no trace.
4. Disable the desk and repeat step 3. Expected: the same.

### 5. Escalation (Story 3)

1. As `agent`, try to escalate before the owner allows it. Expected: refused, no repository names.
2. As `owner`, allow all repositories. As `agent`, escalate to `acme/firmware`.
3. Expected: an issue by the bot naming `agent`, with the sharing notice and a link that is 404 for `engineer`; `agent` still cannot open `firmware`.
4. As `engineer`, comment, edit the comment, close the issue. Expected: matching internal notes within 1 minute, no customer email.
5. Escalate to `acme/docs`. Expected: explicit confirmation in the dialog; `/escalate acme/docs` is refused.
6. Withdraw the scope and comment again. Expected: nothing is copied.

### 6. Portal (Story 4)

1. Open `/-/desk` and enter A's address, then an unknown address. Expected: identical pages; only A gets an email.
2. Fetch the link with `curl`, then open and confirm it. Expected: the fetch does not use it up; a second confirmation fails and offers a new link.
3. Expected in the portal: only A's requests, public messages only. Reply with a file, then check that the closed request was reopened.
4. As `agent`, remove B while B has a session. Expected: the request is gone for B at once, and B's reply to an earlier email is dropped.

### 7. Web form (Story 5)

1. Enable the form and open `/-/desk/form/acme/support` signed out, also with `REQUIRE_SIGNIN_VIEW = true`.
2. Submit with a file and with `engineer`'s address. Expected: a request by the bot, marked unverified.
3. Submit with a wrong captcha. Expected: an error, input kept, nothing created.
4. Disable the form. Expected: 404.

### 8. My requests (Story 6)

1. As an account that owns A's address and has no access to `support`, open `/user/requests`.
2. Expected: A's requests in customer view; the repository stays 404.

### 9. Images (SC-007)

1. Send an HTML message with an embedded image and links to a public image, `http://127.0.0.1:3000/`, a public URL redirecting there, an HTML page, and a file over 5 MB.
2. Expected: the first two are shown from the instance; the others show a marker with the URL as text, and a reason for agents. The browser contacts no other host, and the instance's log has no request from itself.

### 10. Limits, logs and deletion

1. Submit the form 11 times within an hour. Expected: the last one is refused.
2. Search the log at trace level for the reply address secret, a sign-in token and a message's text. Expected: none.
3. As `owner`, delete request 1. Expected: no rows for it in the tables of [data-model.md](./data-model.md) except mail hashes, and its files are gone from storage. A reply to its old address creates nothing.
