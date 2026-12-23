# Service Desk Validation Quickstart

## Prerequisites

- Build and run a development Gitea instance using the repository's standard setup in [development.md](../../docs/development.md).
- Configure outgoing mail for portal links and customer notifications.
- Configure incoming IMAP mail to validate email intake and replies. Email intake is optional for form and portal scenarios.
- Create a repository with an administrator, an issue-write agent, and a team granted only the Service Desk repository unit.
- Enable the Service Desk; enable its web form for form scenarios. Configure CAPTCHA as required by the instance.

## Build and automated checks

Run from the repository root after implementation:

```bash
make build
make test-integration
make test-migration
GITEA_TEST_E2E_FLAGS='tests/e2e/service-desk.test.ts' make test-e2e
```

The integration suite validates persistence, mail routing, account-email matching, permissions, API behavior, audit/metrics, and migrations. The focused e2e file validates public form, portal, and agent workspace behavior. Migration checks confirm existing Gitea data upgrades without changing current email-reply tokens.

## Scenario 1: Email intake and conversation

1. Send an email from an unregistered address to the enabled desk intake address. Include a CC address and a supported attachment.
2. Confirm one request appears in the Desk workspace with the subject, readable body, reporter, CC participant, and attachment. Confirm the sender receives an acknowledgement and request reply address.
3. Add an internal note and then a public reply as an agent.
4. Reply to the public email as the reporter, then reply as a new colleague.

**Expected**: The reporter and CC receive the acknowledgement and public reply once. Internal note text appears only to desk agents. Both customer replies join the same request; the colleague becomes a unique participant. The public reply enters waiting-on-customer and the customer reply clears it.

## Scenario 2: Web form and portal isolation

1. Submit the enabled form with name, email, subject, description, and an attachment.
2. Request a portal link for that email, follow it once before expiry, and open the request.
3. Reply and upload a supported attachment through the portal. Request a second sign-in link for an address with no requests.

**Expected**: The form creates a request and acknowledgement. The verified portal email sees only requests where it is reporter or participant, including across desks, and sees only public replies. The reply is added to the same request. Reusing the link fails. The no-request address receives the same sign-in response and cannot discover other addresses' requests.

## Scenario 3: Desk-only permissions and request privacy

1. Grant a team only the Service Desk repository unit and sign in as a team member.
2. Open the Desk queue, filter requests, and perform assignment, label, close, and reopen actions.
3. Check the ordinary repository Issues list, issue detail routes, API issue lists, search, project views, references, and attachments as a non-agent.
4. Check code and pull-request access as the desk-only team member.

**Expected**: The team member can work desk requests but gains no code or pull-request access. Non-agents cannot discover desk requests, reporter details, internal notes, or linked attachments through ordinary repository surfaces. A user with issue-write access can also work requests according to the feature policy.

## Scenario 4: Escalation and reporting

1. As a desk-only agent, escalate a request to another repository owned by the same owner; do not grant the agent access to that target repository.
2. Add a target issue comment and close the engineering issue. Inspect the desk request, customer mailbox, agent metrics, audit log, and webhook events.

**Expected**: The target issue contains the request title, agent summary, applicable labels, and backlink. The desk shows its current target title and state; target activity is an internal note. The agent's target-repository permission is unchanged and no internal note reaches customer email or a non-agent integration. Per-desk source counts, median first-response time, escalations, customer reopenings, required audit entries, and request/reply/escalation events are present.

See [the HTTP contract](contracts/http-api.md) for route behavior and [the data model](data-model.md) for entity and state invariants.
