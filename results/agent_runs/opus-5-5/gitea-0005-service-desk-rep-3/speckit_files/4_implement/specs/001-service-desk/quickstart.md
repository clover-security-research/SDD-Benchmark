# Quickstart: Validating Service Desk

**Feature**: `001-service-desk` | **Plan**: [plan.md](plan.md)

This guide proves the feature end to end. Behaviour details are in [contracts/](contracts/) and [data-model.md](data-model.md).

## Prerequisites

- A development build: `make build` (see `docs/development.md`).
- `custom/conf/app.ini` with:
  ```ini
  [service_desk]
  ENABLED = true

  [email.incoming]
  ENABLED = true
  REPLY_TO_ADDRESS = support+%{token}@example.com
  ; IMAP settings for a local test mailbox, e.g. a GreenMail or Dovecot container

  [mailer]
  ENABLED = true
  PROTOCOL = dummy   ; outgoing mail is logged
  FROM = gitea@example.com

  [service]
  ENABLE_CAPTCHA = true
  CAPTCHA_TYPE = image
  ```
- Users and teams:
  - An org `halvard` with repositories `support` (private) and `firmware-ota` (private).
  - A team `support-agents` with **Write on the Service Desk unit only**, and member `mei`.
  - A user `quayside-user` whose activated primary email is `ops@quayside.test`.

## Automated checks

```bash
go test ./services/servicedesk/... ./models/servicedesk/...      # parsers, tokens, image downloader, quick actions
make test-integration#TestServiceDesk                           # stories 1–7
make test-integration#TestServiceDeskVisibility                 # SC-003 / SC-006 leak walk
GITEA_TEST_E2E_FLAGS='tests/e2e/service-desk.test.ts' make test-e2e
make test-migration                                             # v370
make lint-go lint-templates lint-js
```

Expected result: all pass. The visibility test asserts that no desk request title, internal note text, reporter address or attachment appears for an anonymous visitor, a repo reader, a registered reporter (internal notes only) or a watcher. It checks every surface listed in research R5.

## Manual scenarios

| # | Steps | Expected |
|---|---|---|
| 1 | As a `halvard` owner, open `support` → Settings → Service Desk, enable it, add team `support-agents`, add target `halvard/firmware-ota` | The desk address `support+desk-halvard-support@example.com` is shown. Audit log entries for enable, teams and target. |
| 2 | Enable a desk on a repo whose token would collide (e.g. owner `halvard-support`, repo `x` vs. an existing token) | Refused with an explanation (Story 7 scenario 4) |
| 3 | From `alice@customer.test` (no account), mail the desk address, Cc `bob@customer.test`, subject "OTA update fails" | Request #N in `support`, authored by Service Desk, "received by email from alice@customer.test". Bob is a CC participant. Two acknowledgements in the dummy mailer log, each with `Auto-Submitted: auto-replied`, a `Reply-To` of `support+req-…`, and the portal link. |
| 4 | As `mei`, open the Desk tab | Request listed. Filters work. `mei` gets 404 on `/halvard/support/src` and on `/halvard/firmware-ota`. |
| 5 | As `mei`, post an internal note, then a public reply containing `/label hardware` | One customer mail with the public text only, no `/label` line, and a quote of Alice's message. The label is applied. The note is in no mail. |
| 6 | Reply to the agent mail from Alice's mailbox. Separately, send an out-of-office reply. | The reply is a new public comment on #N. The auto-reply is dropped. |
| 7 | Mail the plain desk address from `eve@evil.test` with `In-Reply-To: <halvard/support/issues/N@domain>` | A new request is created, and #N is unchanged (FR-018) |
| 8 | Mail the desk from `ops@quayside.test`. Sign in as `quayside-user` → **My requests** | The request is listed and shown as received by email, not posted by `quayside-user`. Internal notes are not visible. Opening `/halvard/support/issues/N` returns 404. |
| 9 | As `mei`, escalate #N to `halvard/firmware-ota` with a summary. Then as an owner, close the target issue. | The target issue is authored by Service Desk, with the summary, the labels and a back-link, and no customer address. The request shows the target ref and state. An internal note "closed" appears. |
| 10 | Try `/escalate halvard/other` | Refused: not an escalation target |
| 11 | Open `/-/desk/portal`, enter `alice@customer.test`, then `nobody@x.test` | Identical confirmation both times. A link is sent only to Alice. The link works once; the second visit shows "expired". The list shows public content only. A reply with an attachment works. |
| 12 | Enable the web form. Submit it signed out for `ops@quayside.test` without a captcha, then with one. | Rejected the first time. The second time a request is marked "unconfirmed address" and is *not* linked to `quayside-user`. The acknowledgement contains no submitted text. |
| 13 | Mail containing `<img src="http://127.0.0.1:3000/">` and a public PNG URL | The PNG is stored as an attachment. The loopback image becomes "Image not downloaded: … (blocked by host policy)". |
| 14 | Set `[service_desk] ENABLED = false` and restart | The Desk tab, settings, form and portal return 404. Requests are still hidden from non-agents. |

## Docs cheat-sheet draft

For the config cheat sheet in the documentation repository:

### Service Desk (`service_desk`)

- `ENABLED`: **false**: Enables Service Desk for the instance. Email intake also needs `[email.incoming]` `ENABLED = true`.
- `PORTAL_LINK_VALIDITY`: **168h**: How long a customer portal sign-in link stays valid. Links work once.
- `MAX_REMOTE_IMAGES`: **20**: Maximum number of remote images downloaded per incoming message.
- `MAX_REMOTE_IMAGE_SIZE`: **5242880**: Maximum size in bytes of one downloaded remote image.

### Cron - Delete expired Service Desk portal links (`cron.delete_service_desk_portal_tokens`)

Registered only when `[service_desk]` `ENABLED = true`.

- `ENABLED`: **true**
- `RUN_AT_START`: **false**
- `NOTICE_ON_SUCCESS`: **false**
- `SCHEDULE`: **@every 24h**
- `OLDER_THAN`: **24h**: Used links are deleted this long after use, expired links right away.
