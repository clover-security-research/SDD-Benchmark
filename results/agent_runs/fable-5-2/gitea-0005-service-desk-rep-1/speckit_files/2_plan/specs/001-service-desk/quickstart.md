# Quickstart: validating Service Desk

How to run the feature and prove that it works. Interfaces are described in [contracts/](contracts/), data in [data-model.md](data-model.md).

## Prerequisites

- The build prerequisites of `docs/build-setup.md`; Git LFS for integration tests.
- `make build` succeeds.

No mail server is needed for the automated checks: integration tests hand messages to the intake service directly and capture outgoing mail, as `tests/integration/incoming_email_test.go` does today.

## Automated validation

Run the narrowest target first. Test names below are the ones the implementation is expected to provide.

```bash
# formatting and linting of what changed
make fmt
make lint-go
make lint-templates
make lint-js lint-css
make generate-swagger && make swagger-validate

# unit tests (parsers and pure logic)
go test ./modules/egress/... ./modules/markup/... ./models/desk/... ./services/desk/...

# the migration
make test-migration

# integration tests, SQLite
make 'test-integration#TestServiceDesk'

# end-to-end, agent composer and web form
GITEA_TEST_E2E_FLAGS='tests/e2e/desk.test.ts' make test-e2e
```

Expected outcome: everything passes. The integration tests are grouped by user story so that each story can be validated alone:

| Test | Proves |
|---|---|
| `TestServiceDeskIntake` | Story 1: request from a mail, acknowledgment content and headers, `Cc` handling, alias and own addresses skipped, HTML conversion, inline and remote images, the drop rules of [contracts/email.md](contracts/email.md) as a table |
| `TestServiceDeskAgent` | Story 2: queue filters, public reply mailed, note not mailed, quote skips notes, quick actions and their removal, agent notifications only |
| `TestServiceDeskSettings` | Story 3: enable and disable, desk-only team sees the Desk tab and nothing else, instance switch off, audit events |
| `TestServiceDeskThreading` | Story 4: reply address, new participant by reply, header threading for participants only, guessing is useless, reopen, inert customer text, removed participant held |
| `TestServiceDeskEscalation` | Story 5: escalate without target access, refusal message, mirror notes, back-link page, banner, transfer clears targets |
| `TestServiceDeskPortal` | Story 6: identical sign-in answer, link single use and expiry, confirmation step, list across desks, what a request page contains, reply with file, "not found" for foreign requests, no account rights |
| `TestServiceDeskWebForm` | Story 7: form on and off, captcha, limits |
| `TestServiceDeskMyRequests` | Story 8: proven address shows requests, unproven does not, a forged `From` of an agent gains nothing |
| `TestServiceDeskConfidentiality` | SC-005: with a non-agent account, a portal session and an anonymous visitor, walk every surface of FR-031 and FR-033 and find no request, no contact detail and no note |
| `TestServiceDeskRemoteImages` | SC-006: loopback, private, link-local and redirect-to-private addresses are not contacted (a local listener records hits); non-image and oversized bodies are not stored; nothing of a failed response appears anywhere |

`TestServiceDeskConfidentiality` covers at least: repository issue list and its counters, repository header counter, global issue search, user dashboard, issue suggestions, issue reference rendering and hover information, timeline of a referenced issue, milestone and label pages, project board, pinned issues, repository activity page, activity feeds and RSS, notifications, attachment addresses, content history, and the API equivalents (issue list, search, single issue, comments, repository comments, timeline, attachments, tracked times), plus webhook deliveries without and with opt-in.

## Manual validation

Use this to check what tests cannot show: real mail clients (SC-004) and timing (SC-001, SC-002, SC-003, SC-007).

### Setup

1. Run a mail server with SMTP and IMAP that supports sub-addressing, for example the image CI uses for incoming mail (`tabascoterrier/docker-imap-devel`).
2. In `custom/conf/app.ini` set:

   ```ini
   [service_desk]
   ENABLED = true

   [mailer]
   ENABLED = true
   ; SMTP settings of the test server

   [email.incoming]
   ENABLED = true
   REPLY_TO_ADDRESS = incoming+%{token}@localhost
   ; IMAP settings of the test server
   ```

3. `make build && ./gitea web`. Create an organization, a private repository `support`, a private repository `firmware`, a team `Support` with only **Service Desk: write** on `support`, and users for one desk admin, one agent in `Support` and one engineer with access to `firmware` only.

### Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | As desk admin open `support` → Settings → Service Desk and enable it. | The desk address is shown. An audit entry exists. |
| 2 | From a mail account without Gitea user, write to the desk address with a colleague on `Cc` and an inline image. | Within 2 minutes both addresses get the acknowledgment. The agent sees the request in the **Desk** tab with reporter, CC participant and the image. |
| 3 | As the agent, open any other tab address of `support` and the `firmware` repository. | Not found. Only the Desk tab is available. |
| 4 | Post an internal note, then a public reply containing a line `/label billing`. | The customer mailbox receives only the reply, without the `/label` line, quoting the customer's message and not the note. The label is set. |
| 5 | Reply from the customer's mail client; forward the reply mail to a third address and reply from there. | Both replies are on the request. The third address is listed as participant with a "joined" entry and receives the next public reply. |
| 6 | From an unrelated mail account, write to the desk address with `In-Reply-To` set to a guessed message ID, and to `incoming+desk-<org>-support-<n>@…`. | The first creates a new request; the second creates nothing. Neither touches the existing request. |
| 7 | As desk admin with admin rights on `firmware`, add it as escalation target. As the agent, escalate the request. | An issue exists in `firmware` with title, summary and labels, a banner about the desk link and no customer data. The agent still cannot open `firmware`. |
| 8 | As the engineer, comment on and close the escalated issue, then follow the banner link. | Comment and closing appear as internal notes on the request naming the engineer; the customer gets no mail. The link shows a page without request data. |
| 9 | Open `/-/desk`, enter the customer's address, open the mailed link, press Continue. Open the link again. | The list shows the customer's requests only; the request page shows public messages and files, no notes. The second use is refused. |
| 10 | In the portal, change the request ID in the address to another request's. | Not found, identical to an unknown ID. |
| 11 | Enable the web form in the desk settings, open its address in a private browser window and submit. | A request with source "web" and an acknowledgment. |
| 12 | Register a Gitea account with the customer's address on an instance without email confirmation and open **My requests**. | No requests until the address is confirmed through the mailed link; afterwards the same list as in the portal. |
| 13 | Send a mail whose `From` is the agent's address to the reply address, with a line `/close`. | Stored as a public customer message; the request stays open; nothing is recorded as the agent's action. |
| 14 | Send an HTML mail with `<img src="http://127.0.0.1:3000/">` and one with an image address that answers with HTML. | Both show "image unavailable" with the address as text; the Gitea access log shows no request to itself; no attachment was stored. |
| 15 | Set `[service_desk] ENABLED = false` and restart. | No Desk tab, settings or portal; mail to the desk address is dropped; the request is in no issue list. |
