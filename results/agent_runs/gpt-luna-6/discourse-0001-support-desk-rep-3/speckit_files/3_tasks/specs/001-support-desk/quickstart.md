# Support Desk Quickstart Validation

This guide is for implementation validation once the feature is available. It describes end-to-end scenarios and expected outcomes; detailed interface fields are in [the API contract](contracts/support-desk-api.md), and persisted entities are in [the data model](data-model.md).

## Prerequisites

- A local Discourse development environment using the repository's supported Ruby, Node, PostgreSQL, and Redis setup.
- The feature enabled using its site setting.
- A test incoming email address attached to a group, plus distinct agent and lead groups.
- A mail-capture/test mailbox for inbound and outbound messages.
- For linked-file scenarios, a controllable HTTPS host added to the desk trusted-host allowlist.

## Setup

1. Create a desk as a site administrator and select its incoming, agent, and lead groups and a reference prefix.
2. Verify the desk is disabled or unavailable when the feature setting is off, then enable it for the scenarios below.
3. Add a lead and agent to their groups. Prepare one existing group conversation for explicit conversion.
4. Run the focused implementation tests with `bin/rspec spec/requests/support_desk spec/models/support_desk spec/services/support_desk spec/jobs/support_desk` and the related frontend tests with `bin/qunit test/javascripts` (narrow the paths to the created test files as appropriate).

## Scenario A: Inbound email and stable references

1. Send a new email to the desk inbox from both a known user and an unknown email address.
2. Confirm each message creates one ticket, assigns the next desk reference, starts at New/Normal, and stores unknown senders as staged users.
3. Reply once with matching `In-Reply-To`/`References`, and once without threading headers but with the reference in a supported subject format.
4. Confirm both replies append to the intended ticket, the header match wins when headers and subject identify different tickets, and unrelated/invalid/foreign-desk references create no cross-ticket association.
5. Convert the prepared group conversation and verify references follow Topic creation order and existing non-converted conversations remain unchanged.

**Expected**: No duplicate tickets for valid thread/reference replies; message-ID replays are idempotent; global group inbox behavior remains unchanged.

## Scenario B: Staff work, notes, and integrations

1. As an agent, send a public reply and add an internal note from the desk UI.
2. Confirm the requester receives only the public reply and cannot view the note in the portal.
3. Send an agent reply containing a supported leading email command; repeat with a customer using identical command-like text.
4. Confirm the agent action is applied and attributed to the agent, while customer command-like text is preserved as ordinary content.
5. Use a scoped user API key belonging to an agent to retrieve/update a ticket and apply a macro; repeat as a user outside the desk groups.

**Expected**: UI, agent email, and integration call the same authorization and action behavior; unauthorized API operations fail; event records identify the actor and action.

## Scenario C: Portal access and privacy

1. Request portal sign-in for an address with tickets and for an address without tickets.
2. Compare responses and redeem an eligible link through its GET page followed by explicit POST.
3. Confirm the portal session does not create a forum login session and the user can see only requester/participant tickets, newest first, 30 per page.
4. Remove a participant while their portal session remains active, then retry ticket detail and reply requests.
5. Attempt access as an unrelated email using a known ticket reference.

**Expected**: Sign-in responses are indistinguishable; links expire after 30 minutes and can be consumed once; removed and unrelated customers receive non-disclosing not-found responses; no internal note appears in portal JSON, page content, or customer email.

## Scenario D: Macros, SLAs, file retrieval, and transcript

1. Create a macro with a response template and multiple ordered actions; apply it in the UI and by agent email command.
2. Configure a 24/7 SLA target and a rule that applies a macro; evaluate a matching ticket more than once.
3. Email a trusted file URL that redirects to another trusted host, a URL that redirects to an untrusted host, and an oversized file.
4. Solve a ticket with public replies and internal notes; download the customer transcript and the staff transcript; submit Good and Bad satisfaction outcomes on separate solved tickets.

**Expected**: Macro actions match across channels and remain attributed; SLA execution is idempotent; only trusted redirect chains are downloaded, the 250 MB cap is enforced, and failures retry after 5 and 30 minutes without rejecting email. Customer transcript contains public replies only; staff PDF includes public replies and internal notes with authors and timestamps.

## Performance validation

Seed enough requester/participant tickets and posts to exercise indexed listing and ticket detail paths. Use the project's normal performance tooling to simulate 5,200 portal page views over 20 minutes and measure p95 server response time. Verify the portal list stays paginated and query counts do not grow linearly with each ticket's requester, participants, Posts, or attachments.
