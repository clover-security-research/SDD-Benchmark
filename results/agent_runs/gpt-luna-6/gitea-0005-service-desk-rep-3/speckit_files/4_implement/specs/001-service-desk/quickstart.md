# Quickstart: Validate Gitea Service Desk

## Prerequisites

- A development Gitea instance and database configured as described in `docs/development.md`.
- Instance administrator access to enable Service Desk.
- A test repository with the issue tracker enabled and a repository administrator.
- For email scenarios, configured SMTP and incoming email/IMAP. For web-form scenarios, enable the form; configure instance captcha if the scenario is intended to validate captcha enforcement.
- A test reporter address that can receive mail and a second address to exercise CC participation.

## Build and automated checks

From the repository root, build the changed application:

```bash
make build
```

Run the backend unit and integration suites relevant to the implementation:

```bash
make test-backend
make test-integration
```

Run migration coverage when the Service Desk models add or change persisted schema:

```bash
make test-migration
```

Run the browser suite for public portal and Desk flows:

```bash
GITEA_TEST_E2E_FLAGS='tests/e2e/service-desk.test.ts' make test-e2e
```

The e2e file path is the planned feature test location; use the path chosen by implementation if it differs. Test commands should be narrowed to the relevant cases when focused selectors are available.

## Email request and reply

1. Enable the instance Service Desk switch, enable a repository desk, select agent teams, and copy its unique intake address.
2. Send an email with a subject, HTML-only body, one image and one ordinary attachment. Include a second address in Cc.
3. Confirm one issue appears in the Desk queue with the subject, readable body, reporter and CC participant. Confirm the acknowledgement reaches both addresses and includes the request-specific reply address and portal link.
4. Reply from the reporter, then reply from the previously unknown forwarded participant. Confirm both replies are public comments on the same issue, the second address is added once, and a public agent reply reaches all current participants.
5. Replay the same received message and confirm there is no duplicate request, comment or participant. Send an automated reply and confirm it is ignored.
6. Disable remote-image saving and confirm no remote image is requested by the browser. Re-enable it and confirm successful copies render as local attachments; failed or non-image references are shown with a useful failure item.

## Agent privacy and workflow

1. As an agent, filter the Desk queue by unassigned, assigned to you, waiting on customer and escalated. Assign a request, change its labels, and add an internal note followed by a public reply. Add a standalone `/label <name>` action to an agent comment and confirm it is applied only after the comment is saved and the command line is not sent to participants.
2. Confirm the internal note appears to agents but is absent from the reporter portal, customer email, standard public comment events and non-agent API responses.
3. Close and reopen a request. Confirm participants receive state notifications. Reply as a participant to a closed request and confirm it reopens and increments the customer-reopen metric.
4. Add an agent team with desk-only access. Confirm its members can work in the Desk workspace but cannot read repository source, pull requests or unrelated repositories. As a non-agent, try a direct request URL and issue-list/search/API access in a public desk repository; confirm each denies or omits the request.

## Escalation and portal

1. As an agent without access to a target repository owned by the desk owner, escalate a request with a summary. Confirm the engineering issue has the request title, summary, labels and a back-link.
2. As an engineer, comment on and close the linked issue. Confirm the original request shows the linked issue state and receives internal progress notes only.
3. Request a portal sign-in link for the reporter and a CC participant. Verify each address sees only its own requests across desks, can read public replies/attachments and can post a reply with an attachment.
4. Redeem the same sign-in link twice, use an expired link, and use a link for an unrelated address. Confirm none reveals request information. Confirm the portal session expires after its documented 12-hour lifetime.

## Web-form intake

1. Enable the repository web form and submit a valid request with name, email, subject, description and attachment.
2. Confirm the issue uses the form source, the visitor is the reporter, and normal acknowledgement, participant, attachment and portal behavior applies.
3. Disable the form and retry. Confirm submission is unavailable. When captcha is configured, submit without solving it and confirm the request is rejected.

