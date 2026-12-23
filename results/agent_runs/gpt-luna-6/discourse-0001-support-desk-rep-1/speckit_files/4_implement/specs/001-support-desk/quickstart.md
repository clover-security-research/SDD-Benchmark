# Support Desk Quickstart Validation

This guide is for validating the implementation after the separate Spec Kit implementation step. It defines a local end-to-end setup and the focused test commands expected to exist by then. It does not create or run tests as part of the planning step.

## Prerequisites

- A Discourse development checkout with PostgreSQL, Redis, Ruby, Node.js, and pnpm configured according to the repository developer guide.
- Database migrations applied and the site booting locally.
- A local site admin account and two groups: one with an incoming email address for the desk, and one as its lead group. Add at least one agent to the agent group and one lead to the lead group.
- For the requester portal flow, use an email-only address not registered as a full forum user. For the inbound email flow, use the configured test email receiver or email fixtures; do not send test messages to a production desk.
- For trusted file-link tests, stub outbound responses. Do not fetch a live customer URL. Private on-prem host behavior requires a deployment-approved outbound relay.

## Prepare the local site

1. Apply schema changes using the repository helper:

   ```bash
   bin/rake db:migrate
   ```

2. Sign in as site admin, enable the default-off support desk setting, create the desk from the incoming-email group, and select the lead group. Hosted configurations must return a positive Business/Enterprise entitlement result before creation or activation succeeds.
3. Sign in as lead and set a ticket prefix, 24/7 first-response and resolution targets, portal branding, the default 14-day auto-close interval, and the initial trusted-host list.
4. Sign in as an agent in another browser session and confirm the ticket queue only shows desks where the agent belongs.

## Run focused validation suites

Run the backend suites after their implementation files have been added:

```bash
bin/rspec spec/models/support_desk spec/services/support_desk spec/requests/support_desk spec/requests/support_portal spec/jobs/regular/support_desk
```

Run the frontend acceptance suite:

```bash
bin/qunit --standalone frontend/discourse/tests/acceptance/support-desk frontend/discourse/tests/acceptance/support-portal
```

These suites should cover the scenarios below. The final implementation's test files may be grouped by existing repository conventions while preserving the same behavior coverage.

## End-to-end scenarios and expected outcomes

| Scenario | Validation action | Expected result |
|---|---|---|
| Ticket creation and correlation | Submit a new inbound email fixture, then reply once with matching `In-Reply-To` headers and once with only a valid reference in the subject | Exactly one initial ticket; both replies append to it; response subjects include the stable reference; a different desk's reference does not match |
| Email command authorization | Send an agent reply beginning with status/assignment/macro commands; send a customer reply containing the same command-looking text | Agent actions apply through shared services and command lines are not public; customer text remains ordinary public content; unknown agent commands are logged privately |
| Agent/public privacy | Add an internal note, send a public reply, and inspect agent view, portal detail, outbound message, and customer PDF | Agents see both message types; requester/participant views, notifications, and PDF contain public messages only |
| Portal isolation | Request a link for a contact with tickets and one without; consume a valid link, then retry it; inspect forum identity/session state | Both requests return the same outward result; valid link is single-use and opens a 30-day portal session; no forum login or active-user state is created; invalid/used links reveal no tickets |
| Participant lifecycle | Add a new address by email CC, remove the participant, then request its previous ticket URL and an attachment | One catch-up email contains only the public history; after removal, ticket and attachment access fail and future messages are not sent |
| Macro consistency | Apply one ordered macro in agent UI, by authorized email command, through read/write integration, and from an SLA rule | Reply text and actions are identical and ordered; each event records the correct user or system actor |
| Ticket conversion | Convert multiple group conversations with known creation order, then retry the conversion operation | References follow source creation order; source topics remain; source posts appear once; retry does not duplicate tickets or messages |
| SLA and lifecycle | Trigger an overdue rule, mark a ticket solved, advance the configured auto-close interval, then reply within and after the 14-day reopen window | Due status and one idempotent system action are recorded; auto-close occurs after interval; early reply reopens same ticket; late reply creates a linked ticket |
| Trusted file links | Stub an allowed HTTPS response below 250 MiB, an oversized response, a redirect to an untrusted host, and transient failures | Successful file is attached while original link remains; disallowed/oversized fetches are blocked with agent-only reason; eligible transient failures retry at 5 and 30 minutes |
| Integration permissions | Issue separate read-only and read/write keys to an authorized agent, then try cross-desk and non-agent access | Read key retrieves but cannot mutate; write key performs allowed mutations as its owner; desk policy blocks unauthorized access regardless of scope |
| Search and reporting | Search by reference and review status/SLA/first-response/CSAT reports as lead and agent | Desk search resolves authorized references; leads see per-agent satisfaction; agents do not; requester content is not exposed through global forum search |

## Performance and privacy checks

- Seed the release-day portal validation data set, request paginated ticket lists and ticket details, and verify p95 response time stays below 300 ms. Confirm SQL uses the contact/ticket/status indexes and only loads one page of tickets.
- Inspect serialized portal payloads, notification mail bodies, signed attachment URLs, and customer PDFs for internal-note content. Confirm attachment access rechecks the portal session and active ticket relation.
- Verify rate limits for access-link requests, one-time token consumption under concurrent requests, and idempotency under duplicate inbound message IDs and retrying background jobs.
