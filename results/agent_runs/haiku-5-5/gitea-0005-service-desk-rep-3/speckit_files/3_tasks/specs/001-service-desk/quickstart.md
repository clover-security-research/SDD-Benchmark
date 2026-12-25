# Quickstart: Service Desk

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/)

A validation guide for a finished implementation. It covers setup and the scenarios that prove each user story. It does not contain implementation code.

## Prerequisites

- Go and the frontend toolchain as in `docs/development.md`, with `make build` working.
- Git LFS for integration tests (`docs/testing.md`).
- For the mail scenarios, a test mail server that supports IMAP and SMTP, or the integration test helpers that feed messages directly. A local Mailpit or similar works for manual runs.

## Setup

1. Build: `make build`.
2. In `app.ini`, enable the feature and mail intake:

   ```ini
   [service_desk]
   ENABLED = true

   [email.incoming]
   ENABLED = true
   REPLY_TO_ADDRESS = reply-%{token}@mail.example.com
   DESK_ADDRESS = desk-%{desk}@mail.example.com
   ```

   The mail server delivers both address forms to the IMAP mailbox in `[email.incoming] MAILBOX`. See [configuration.md](contracts/configuration.md).

3. Start Gitea and create a repository `support/desk` with an agent user `agent` and a team `support` that contains `agent`.
4. As a repository admin, enable the Service Desk unit, grant the `support` team write access to it, and enable the web form.

## Validation scenarios

Each scenario maps to a user story in [spec.md](spec.md). Expected outcomes are the acceptance scenarios.

### S1: Email intake from an unknown sender (User Story 1)

1. Send an email from `customer@example.org` to the desk address, with subject "Login fails", a text body, one attachment and `Cc: colleague@example.org`.
2. **Expect**: one request in `support/desk` titled "Login fails", with the text as body and the attachment stored. `customer@example.org` is the reporter, with no account. `colleague@example.org` is a `cc` participant. Both receive the auto-reply with the request number and the portal link.
3. Send an out-of-office reply (with `Auto-Submitted: auto-replied`) to the desk address. **Expect**: no new request.

### S2: Agent works the queue (User Story 2)

1. Log in as `agent`, open `support/desk`. **Expect**: the request with reporter, last activity, assignee and labels. Filters `unassigned`, `mine`, `waiting`, `escalated` work.
2. Assign the request to `agent`, add an internal note, then a public reply.
3. **Expect**: the note is visible to `agent` in the web UI and API, and in no email. The public reply reaches the reporter and participants, and the email's `Reply-To` is the request reply address.
4. As a repository reader who is not an agent, open the repository's Issues list and the Desk URL. **Expect**: the request is not listed; the Desk URL returns 404; the internal note is not in the comment API response.

### S3: Replies stay in the thread (User Story 3)

1. Reply to the public reply email from the customer's address. **Expect**: a comment on the same request, no new request.
2. Reply from `colleague@example.org` (a participant) and then from `stranger@example.org` who was forwarded the thread, with the original `References` header. **Expect**: both are appended to the same request, and `stranger@example.org` becomes a participant and gets the next public reply.
3. Send a message to the request's reply address with a wrong secret. **Expect**: rejected; no comment; no participant added.
4. Re-deliver the same message. **Expect**: no second comment.

### S4: Escalation (User Story 4)

1. Create repository `engineering/core` owned by the same owner. Make sure `agent` has no access to it.
2. As `agent`, escalate the request to `engineering/core` with a summary. **Expect**: an issue in `engineering/core` with the request title, the summary, the labels (created in the target if missing) and a link back. The request shows "Escalated to engineering/core#N — open".
3. Comment on the escalated issue as an engineer. **Expect**: an internal note on the request prefixed with the engineer's display name, not sent to the reporter or participants.
4. Close the escalated issue. **Expect**: an internal note records the close; the request shows "closed".
5. Send an email reply from the agent's address containing `/escalate other/repo` on its own line, for a second repository. **Expect**: refused, because a request has one escalation (R-011). The refusal is visible on the request.

### S5: Portal (User Story 5)

1. Open `/desk/portal` and enter `customer@example.org`. **Expect**: the same page as for an unknown address; a sign-in email arrives within a minute.
2. Open the link. **Expect**: signed in; the list shows every request for that address across desks, with public replies and attachments, and no internal notes.
3. Post a reply and upload a file. **Expect**: a public comment, emailed to the other participants.
4. Open the same link a second time, and an expired link. **Expect**: refused in both cases, with a way to request a new link.

### S6: Web form (User Story 6)

1. Open `support/desk/desk/new` with the form enabled. Submit with a valid captcha. **Expect**: one request with the entered details and attachments, and the visitor receives the auto-reply.
2. Disable the web form, open the URL. **Expect**: the "not available" page.
3. Submit with a failed captcha. **Expect**: no request.

### S7: Configuration and audit (User Story 7)

1. Disable the desk, then re-enable it, and change the agent teams. **Expect**: one audit event per change, naming the actor (`repo:service_desk:*` actions).
2. Turn off "Download images referenced in emails", then send an HTML email with a remote image. **Expect**: no remote fetch; the body keeps the original link.

### S8: Registered customer (User Story 8)

1. Activate a secondary email `alt@example.org` on a user account `customer`. Send a request from that address. **Expect**: the request appears under **My requests** for `customer`, and the reporter is that account.
2. Reply by email from that address. **Expect**: the comment is posted as `customer`.

### S9: Remote images (FR-007 to FR-009)

1. Send an HTML email with 25 remote image links, one over 5 MB, one returning 404, one pointing at `http://127.0.0.1/`.
2. **Expect**: at most 20 images fetched; the oversized and private-address images replaced by the placeholder; the 404 produces an `image-unavailable` attachment containing the URL, status and the first 2 KB of the response.

## Automated checks

Run after each change, per `AGENTS.md`:

```bash
make fmt                       # after .go edits
make lint-go                   # lint changed Go code
make test-backend              # unit tests; single test: go test -run '^TestName$' ./services/desk/
make test-integration          # intake, threading, permissions
GITEA_TEST_E2E_FLAGS='desk' make test-e2e   # one e2e flow for the Desk view
make generate-swagger          # only if an API response type changes
```

Unit tests cover: token encode and decode for version 2, the reply-secret check, quick-action parsing, HTML-to-Markdown output, image limit and placeholder rules, and the portal link redemption rule. Integration tests cover intake, the threading and deduplication paths, desk visibility for non-agents, and escalation mirroring. The e2e test covers the agent's Desk view.

## Done when

- S1 to S9 pass.
- The security review items in [research.md](research.md#security-review-items) have a recorded decision.
