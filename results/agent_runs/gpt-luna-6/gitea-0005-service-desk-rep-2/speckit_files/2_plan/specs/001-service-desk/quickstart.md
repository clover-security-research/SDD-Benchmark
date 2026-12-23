# Service Desk Validation Quickstart

This guide validates the complete Service Desk flow after implementation. Interface details are in [contracts/interfaces.md](contracts/interfaces.md); persisted fields and privacy boundaries are in [data-model.md](data-model.md).

## Prerequisites

- A Gitea development environment following [docs/development.md](../../docs/development.md) and [docs/testing.md](../../docs/testing.md).
- A test instance with outgoing mail configured. Configure incoming IMAP to exercise email intake and replies; web form and portal scenarios can run without incoming mail.
- Repository issues enabled. For portal image/file checks, enable the existing attachment service and use files within the configured instance limits.
- A test repository with a desk admin, an agent team, an agent without repository code access, a non-agent repository user, and two customer email addresses.

## Build and run checks

From the repository root:

```bash
make build
make test-integration
make test-migration
```

Run the browser flow after its e2e coverage is added:

```bash
GITEA_TEST_E2E_FLAGS='tests/e2e/service-desk.test.ts' make test-e2e
```

## Validate email intake and private notes

1. In repository settings, enable Service Desk, select the agent team, and enable its web form.
2. Email the generated desk address from an address with no Gitea account. Confirm one issue-backed request appears in the Desk queue with the sender, subject, body, and supported attachments, and that the sender receives a confirmation with its reference and portal link.
3. Reply publicly from the agent queue. Confirm the reporter and CC address receive mail and a customer reply to the request-specific reply address is added to the same request.
4. Add an internal note containing a unique marker. Confirm the marker appears for the agent but not in customer email, portal output, public API responses, webhook payloads, or attachment links.
5. Replay the same inbound Message-ID. Confirm it does not create another request, comment, or participant.

## Validate permissions, portal, and form

1. Open the agent queue as a selected-team member without code access. Confirm the agent can view and update desk requests while repository source remains inaccessible.
2. Open the repository issue list and direct request URL as a non-agent. Confirm Service Desk content is not disclosed.
3. Request a portal sign-in link for the reporter and for a CC participant. Confirm each address can see only its own associated requests, read public replies and attachments, and post a public reply.
4. Submit the enabled web form as an unregistered visitor and confirm the resulting request uses the same participant, notification, and portal behavior as email intake. Disable the form and confirm its public address no longer accepts submissions.
5. Close and reopen a request; confirm participants receive notifications and reporting distinguishes customer-initiated reopen from agent reopen.

## Validate integrations and escalation

1. Escalate a request as an agent without target-repository access into a repository owned by the desk owner. Confirm the engineering issue includes the request title, summary, labels, and return link.
2. Add a comment and close the engineering issue as an engineer. Confirm both become internal updates on the Service Desk request and are absent from customer views.
3. Configure a webhook and verify it receives request creation, public reply, and escalation events, but no internal note content.
4. Review desk reporting and confirm source counts, median first-response time, escalations, and customer-initiated reopens.

Expected results are defined by the acceptance scenarios and success criteria in [spec.md](spec.md).
