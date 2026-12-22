# Quickstart: validating Service Desk

This guide proves each user story end to end. For the payloads, see [contracts/](./contracts/), and for the tables, see [data-model.md](./data-model.md).

## Prerequisites

- A dev build: `make build` (SQLite by default, see `docs/development.md`).
- `custom/conf/app.ini` with:

  ```ini
  [service_desk]
  ENABLED = true

  [email.incoming]
  ENABLED = true
  REPLY_TO_ADDRESS = incoming+%{token}@example.com
  ; IMAP mailbox of a local test server (e.g. greenmail/dovecot container)

  [mailer]
  ENABLED = true
  PROTOCOL = dummy   ; mails show up in the log
  ```

- An org `halvard` with repositories `support` (private) and `firmware-ota` (private), plus a public repo `opencairn/app`.
- A team `support` that has only the **Service Desk** unit at write, with member `mei`.

## Automated checks

Run the narrowest tests first (`AGENTS.md`):

```bash
go test -run '^TestDesk' ./services/servicedesk/          # intake parsing, HTML conversion, address keys, quick actions, egress
go test -run '^TestDesk' ./models/servicedesk/            # participants, secrets, portal tokens
go test -run '^TestIssuesDeskRequestFilter$' ./models/issues/
go test -run '^TestNewServiceDeskPolicy' ./modules/egress/...
make test-integration#TestServiceDesk                      # end-to-end mail, visibility matrix, API, portal
GITEA_TEST_E2E_FLAGS='tests/e2e/service-desk.test.ts' make test-e2e
make test-migration                                        # v343
make lint-go lint-templates lint-js && make generate-swagger && make swagger-check
```

## Manual scenarios

| # | Story | Steps | Expected |
|---|---|---|---|
| 1 | US8 | As the admin of `halvard/support`, open Settings → Service Desk, enable it, pick team `support`, allow `firmware-ota` as a target, and turn the web form on. | The address `incoming+desk-halvard-support@example.com` is shown. Five audit events appear under Site Admin → Audit log. `mei` sees the Service Desk tab but gets 404 on `/halvard/support/src` and on `/halvard/firmware-ota`. |
| 2 | US1 | Deliver a mail to the desk address from `jane@nordpeak.no`, Cc two colleagues, with two attachments, one `cid:` image and one remote image. | A request appears in the queue with the title, body and attachments. Both images are stored, and the remote one is fetched after creation. The participant panel lists 1 reporter and 2 CC. Three acknowledgement mails with the `req-` Reply-To and no customer text show up in the mailer log. |
| 3 | US1 | Repeat with `Auto-Submitted: auto-replied`. | Nothing is created and nothing is sent. |
| 4 | US2 | As `mei`: assign, post "Add internal note", then "Reply to customer" with `/label hardware` on its own line. | Only the public reply is mailed, quoting the original message. The label is applied. The API comment list shows `internal: true` for the note. |
| 5 | US3 | Reply to the reply mail from Jane. Then reply from `ops@nordpeak.no`, sent to the plain desk address with `References` copied from Jane's mail. Then send to `incoming+req-guessed…`. | The first two land on the same request, and `ops@` becomes CC. The guessed address creates nothing (unknown secret). |
| 6 | US4 | Escalate to `halvard/firmware-ota` with a summary. As an engineer, comment on the new issue and close it. | The issue has the title, summary, labels and back-link, and no customer address. The request shows "Escalated to halvard/firmware-ota#1 — closed" and two internal notes. The engineer gets 404 on the back-link. Escalating to `opencairn/app` is refused. |
| 7 | US5 | Request a portal link for Jane, and for an unknown address. Open Jane's link, continue, reply with a file. Reopen the same link. | Both requests get an identical response. The list shows the request without internal notes. The reply is mailed to the others. The second use is refused. |
| 8 | US6 | Add `jane@nordpeak.no` as an activated email of user `jane` and send a new mail. Send a spoofed `From: admin@…` with `/close`. | The request is under jane's **My requests**, authored by the desk bot. The spoofed mail never acts as admin, and `/close` stays text. |
| 9 | US7 | Submit the web form anonymously with someone else's email. Disable the form and reload. | The request is created. The acknowledgement contains no form text. The form returns 404 when disabled. |
| 10 | Edge | On the public `opencairn/app` with a desk: as an anonymous user and a non-agent, check the issue list, `/issues/{n}`, `/issues/{n}/info`, `/api/v1/repos/issues/search`, the RSS feed, the dashboard and the `#` suggestions. A non-agent watcher receives mail. | No request title, body or address appears anywhere. The watcher gets nothing. |
| 11 | Edge | A mail with `<img src="http://127.0.0.1/…">` and `http://169.254.169.254/` images, run with and without `[proxy] PROXY_URL`. | Both are replaced by "image not downloaded: … — blocked host". No connection is made, which can be checked with a local listener. |
| 12 | Edge | Send 25 remote images, one 6 MB image and one `text/html` URL. | 20 are processed. The rest show "limit reached", "too large" and "not an image". |
