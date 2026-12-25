# Quickstart: validating Service Desk

**Feature**: `001-service-desk` | **Date**: 2026-12-24

Use this guide to check the feature end to end after implementation. It describes scenarios and expected results. Behavior is defined in [spec.md](spec.md), the data in [data-model.md](data-model.md), and the interfaces in [contracts/](contracts/).

## Prerequisites

- A build of Gitea from this branch (`make help` lists the targets).
- Incoming mail configured in `app.ini`, for the email scenarios:

  ```ini
  [email.incoming]
  ENABLED = true
  REPLY_TO_ADDRESS = incoming+%{token}@gitea.example.test
  ```

- A test mailbox that receives outbound mail and accepts forwarded inbound mail (Mailpit or the existing test SMTP/IMAP setup used by `services/mailer` tests).
- `[service_desk] ENABLED = true` (FR-035).
- Two test users, one admin and one plain, an organization `acme` with a team `support` and a team `engineering`, and a desk repository `acme/helpdesk` with the Service Desk unit enabled for `support` (write) only.

## Run the automated checks

```bash
# Unit tests for the new package and the changed mailer code
go test -run '^TestServiceDesk' ./services/servicedesk/
go test -run '^TestSearchTokenInHeaders' ./services/mailer/incoming/

# Integration tests (sub-2s each), SQLite by default
make test-integration#TestServiceDesk

# Frontend and e2e, for the Desk tab and portal
pnpm exec vitest <path-filter>
GITEA_TEST_E2E_FLAGS='tests/e2e/service-desk.test.ts' make test-e2e

# Generated API spec and lint after API or code changes
make generate-swagger
make lint-go
make lint-templates
```

Expected: all pass. Test names may differ; use `make help` and the test files added by the implementation.

## Scenarios

Each scenario lists the spec scenario it proves, the steps, and the expected result.

### S1. Customer opens a request by email (US1 scenario 1, SC-001)

1. From an address with no Gitea account, send an email to `incoming+desk.acme.helpdesk@gitea.example.test` with a subject and a body.
2. Wait for intake (incoming mail uses IDLE, so this is seconds).

Expected: a request appears in `acme/helpdesk` with the subject as title and the body as text, attributed to the desk bot, with the sender recorded as reporter (FR-002, FR-004). It appears in the Desk tab queue.

### S2. Acknowledgement carries the reply address (US1 scenario 2, FR-027)

Expected: the reporter receives an acknowledgement stating the request number, asking them to reply to add information, and linking to the portal. Its `Reply-To` is the reply address of the request. Its `Auto-Submitted` header is set.

### S3. Customer reply lands on the same request (US1 scenario 3, SC-004)

1. Reply to the acknowledgement from the reporter's mailbox.

Expected: a public comment is added to the same request. No new request is created. The reply is not treated as an automatic reply.

### S4. Agent public reply excludes internal notes (US1 scenario 4, US2 scenario 2, SC-002)

1. As an agent, post an internal note with a sentence marked "internal".
2. Post a public reply.

Expected: the reporter and each CC receive one message each, `Reply-To` is the reply address, the quoted text contains the previous public message only, and no internal note text appears in any outbound message, the portal, or the API for non-agents.

### S5. Quick actions and quoting (US2 scenario 3, FR-014, edge cases)

1. As an agent, post `/label bug` on its own line in a comment.
2. As a reporter, send an email that contains `/close` in the body and in a quoted line.

Expected: the agent's label is applied after save. The reporter's `/close` is kept as text and does not close the request. The quoted `/close` is ignored.

### S6. Agent-only access is enforced (US2 scenario 4, SC-003)

1. Log in as a member of `support` only.
2. Open the Desk tab, act on requests (reply, note, assign, label, close, escalate).
3. Try to open code, a pull request, and another repository of `acme`.

Expected: all desk actions succeed. Each attempt to view or change code, pull requests or other repositories is refused.

### S7. Forwarded colleague joins the thread (US3 scenarios 2 and 3)

1. Forward the acknowledgement to a second address and have it reply.
2. Send a message to the plain desk address whose `References` contain a desk reference, and another with no reference.

Expected: the first two are added to the original request, and the second address becomes a CC participant (receives the next public reply). The third creates a new request.

### S8. Escalation (US4, SC-005)

1. As an agent, escalate the request to a repository of `acme` the agent cannot see, with a summary.
2. As an engineer, comment on the escalated issue and then close it.
3. Try to escalate to a repository that does not exist.

Expected: an issue appears in the target with the title, summary, labels and back-link. The request shows the escalated issue reference, title and state. The engineer's comment and the close appear on the request as internal notes within a minute, labelled with the engineer's display name, and are not sent to the reporter. The non-existent target is refused with a message and no issue is created.

### S9. Portal sign-in (US5, SC-006)

1. As the reporter, open the portal and enter the address.
2. Open the sign-in link from the mail.
3. Open the same link a second time, and then one older than 7 days (use a test clock or a fixture).

Expected: after the first use, the session lists every request where the address is reporter or CC, across both desks, with public replies only. The reused and expired links are refused with an offer to get a new link. A reply uploaded from the portal appears on the request as a public comment.

### S10. Web form (US6)

1. With the form disabled, open `/acme/helpdesk/desk/new`. Expected: "not available".
2. Enable it, submit with a failing captcha. Expected: no request, the form is shown with input kept.
3. Submit with valid input and one attachment. Expected: a request equal to what the same email would create (title, body, reporter, CC handling, attachment).

### S11. Images in HTML email (US8, SC-007)

1. Send an HTML email with one inline image, one working remote image and one remote URL that returns an error.

Expected: the two working images are stored as request attachments and the body points to them. The failing one is a placeholder attachment recording the URL, status and start of the response. With "Download images referenced in emails" off, remote images are not downloaded and the original links remain.

### S12. Automatic replies are dropped (US1 scenario 5)

1. Send a message with `Auto-Submitted: auto-replied` to the desk address, and one out-of-office message to a reply address.

Expected: no request and no comment are created.

## Done when

- Every scenario above passes.
- The automated checks pass.
- `make lint-go` and `make lint-templates` pass for the changed files.
- The desk-related rows of the audit log show enable, disable, agent-team and web-form changes (FR-037).
