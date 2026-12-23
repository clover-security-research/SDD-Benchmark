# Support Desk Validation Quickstart

Use this guide after implementation to validate the v1 feature. It covers the main end-to-end boundaries from the feature specification; contract details are in [contracts/http-api.md](contracts/http-api.md), and record/visibility rules are in [data-model.md](data-model.md).

## Prerequisites

- Run against a Discourse test site with Support Desk enabled through its site setting.
- Create a group with an incoming email address and a separate lead group; use group members as agents/leads.
- Enable staged users and configure the normal inbound email processing test environment.
- Use test mail delivery and the repository's normal attachment fixtures. Do not make a live request to a third-party file host.
- For portal tests, create tickets with requester and participant identities that are not logged into the forum session.

## Automated validation commands

Run the feature request, service, and job suites:

~~~~bash
bin/rspec spec/requests/support_desk spec/services/support_desk spec/jobs/regular/support_desk
~~~~

Run the Support Desk frontend tests after the feature test files are added:

~~~~bash
bin/qunit frontend/discourse/tests
~~~~

Run lint on the implementation's changed files:

~~~~bash
bin/lint --fix path/to/changed/files
~~~~

## End-to-end scenarios

### Email threading and agent commands

1. Send a new message to a desk's incoming address from an unknown customer email. Confirm a staged requester, one ticket, a unique sequential reference, New status, and Normal priority.
2. Reply with valid In-Reply-To/References headers and a conflicting reference in the subject. Confirm headers win and the message joins the header-matched ticket.
3. Send a headerless reply using bracketed, unbracketed, and space-separated case-insensitive references. Confirm each recognized reference routes to the matching ticket even when the group rejects unknown senders.
4. Send an unknown or other-desk reference with no matching headers. Confirm the mail starts a new ticket and never joins an unrelated ticket.
5. Reply as an agent using #note, #status, #priority, #assign, and #macro. Confirm commands are removed from public text, actions are attributed to the agent, and unknown commands appear only in an internal note. Repeat as a non-agent and confirm command-like text stays ordinary customer text.
6. Send duplicate Message-ID mail, an automatic reply, and a bounce. Confirm duplicate processing is idempotent and automatic mail does not change status.

### Portal identity, access, and privacy

1. Request a sign-in link for one address with tickets and one address without tickets. Compare status/body and verify only the eligible address receives mail.
2. Confirm token exchange is single-use, expires after 30 minutes, and establishes only a 30-day portal session. Verify forum session and forum-only UI remain signed out.
3. List and open tickets as a requester and participant. Confirm only their current relationships are visible, results are newest first with 30 per page, and Closed tickets remain present.
4. Add an internal note, then fetch portal details, ticket attachments, customer email, and solved customer PDF. Confirm none contains note text. Export the agent transcript and confirm it includes notes, authors, and timestamps.
5. Remove a participant and retry list, detail, reply, and attachment requests. Confirm their access and future notifications are revoked immediately.
6. Reply and solve from the portal. Confirm the actor is the portal email identity, the event is recorded, and a reply within 14 days reopens while a later reply starts a linked ticket.

### Macro, service rule, file, and integration parity

1. Create one macro with placeholder text and ordered status, priority, tags, assignment, group membership, and internal-note actions. Apply it in the staff UI, agent email, authorized API, and a service rule. Compare ticket outcomes, membership history, internal note visibility, and actor/source events.
2. Configure a status-duration rule and auto-close interval. Advance test time across each threshold; confirm actions happen once, recheck state before applying, and record system actor for scheduled changes.
3. Submit messages with a mock trusted-host file URL below the 250 MB limit, over the limit, from an untrusted host, and through a redirect to a blocked destination. Confirm only the safe eligible file is attached, retry scheduling is 5 and 30 minutes, and final diagnostics are staff-only.
4. Call the versioned integration routes using API-key credentials for a desk agent and for a user outside the configured groups. Confirm staff operations work through the shared services and unauthorized requests are rejected.
5. Verify reports include ticket counts by status, service breaches, first-response time, and satisfaction by agent. Confirm identifiable satisfaction comments/results are available only to leads and site administrators.

## Performance acceptance

In the deployment's existing load-test environment, replay 5,200 requester portal page views over 20 minutes across realistic ticket counts and verify p95 portal responses stay under 300 ms. Include both list and ticket-detail reads and check query counts for participant/requester scoping. Do not cache one requester's private ticket representation for another requester.
