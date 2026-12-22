# Support Desk Validation Guide

Run this guide after implementation in a disposable Discourse development or staging site with PostgreSQL, Redis, Sidekiq, the bundled Support Desk and Assign plugins, and a local mail capture service. Configure Reply by Email and incoming group mail through the site's supported inbound delivery method. Configure the trusted inbound mail policy and send through the trusted fixture or relay for agent commands and replies from existing customer mailboxes. Enable secure uploads before running attachment and linked-file checks. Use a separate authorized public HTTPS fixture for file retrieval and test accounts for all roles.

From the repository root, use the checkout's usual development environment. After installing any plugin dependencies, migrate and start it:

```bash
bin/rake db:migrate
bin/dev
```

Run the implementation's plugin RSpec and frontend tests from the repository root:

```bash
bin/rspec plugins/discourse-support-desk/spec
bin/qunit plugins/discourse-support-desk/test/javascripts
```

## Setup

1. Create two groups with distinct inbound addresses. Enable Support Desk, provision one group as a desk, and set a lead group. Leave the second group unconfigured to serve as a compatibility control. Assign a distinct prefix to any additional test desk.
2. Create an agent with a secondary email, a lead, an unrelated staff member, and two customer mailboxes. Configure first-response targets, an SLA rule, a macro, and an allowed download host.
3. Capture outgoing mail and retain access to the job queue, application logs, and test clock. Prepare a public post attachment and a whisper attachment. Use separate browser profiles for both customers and an agent.

## End-to-end checks

| Scenario | Run and expected result |
|---|---|
| Intake and conversion | Send new mail, then concurrently redeliver its Message-ID. Verify one private topic, one New/Normal ticket and one acknowledgement with bracketed reference. Reply using each subject variant without threading headers and with unknown-sender replies disabled. Send a valid header with a conflicting subject and separately send ambiguous headers. Verify precedence and staff review. Verify unrelated group inbox behavior. Convert seeded historical conversations twice, checking time order, stable references and preserved history. |
| Agent channels and mail safety | Reply in the composer and from the verified secondary email. Verify author, audience and first-response timestamp. Send commands covering assignment, triage, macro and note, plus an invalid command. Verify visibility and diagnostics. Repeat with a customer and with unverified agent mail. Verify no privileged effects. Send matching auto-reply and bounce fixtures and check delivery activity without queue/SLA changes. |
| Participant and portal | Invite by CC twice and confirm one welcome with oldest-first public history. Request sign-in for eligible and random addresses and compare visible responses. Redeem once, then attempt reuse and expired redemption. Check page size, order, branding, replies, solves, and no forum login. Request the same detail, JSON and attachment URLs from both customer profiles. Remove a participant and repeat those requests and a write with their existing cookie. Verify denial and exclusion from later notifications. |
| Solution and rating | Solve with both public replies and private notes present. Compare the reference-named customer PDF against the staff PDF. Verify public and private attachment metadata appears only in the corresponding audience. Rate and edit as the recipient, reject another identity, repeat a solved save, then reopen and solve again. Verify one notification per cycle and recipient. Use the clock to test both sides of the 14-day boundary, including early auto-close. |
| Macros, scopes and Workflows | Run the same macro on equivalent tickets through composer, email, API and a due SLA rule. Verify order, actor, substitutions and equal state effects. Check that a scheduled run survives author departure. Revoke a group grant and verify the operation fails with a diagnostic. Replay a trigger. Test read-only, write-only and stale-membership credentials, and verify committed, attributed workflow events. |
| Files and desk policy | Send an eligible link, an oversized file, a blocked redirect and a transient failure. Verify original links remain, only eligible bytes become authorized uploads, diagnostics stay staff-only and retries occur 5 and 30 minutes after initial failure. Change the policy before retry and verify it is enforced. |
| Settings and metrics | Update branding and policy as a lead, verify attributed audit events and run a due SLA rule twice in one status interval. Confirm one execution, correct status counts, breaches and first-response time. Verify CSAT visibility by role. |

Use the [customer contract](contracts/customer-and-email.md), [staff contract](contracts/staff-and-integrations.md) and [data model](data-model.md) for expected fields and state transitions.

## Release validation

- Replay 1,400 solves over one hour while issuing 5,200 authenticated portal page views over 20 minutes, including accompanying JSON traffic. Record list and detail p95 by format and verify each stays below 300 ms. Alternate identities on identical URLs, including attachments, through the staging cache path and assert zero cross-customer responses.
- Compare Northwind duplicate-ticket rate against the 23% baseline over comparable periods, targeting under 3%. Measure median clicks per solved ticket at Northwind and Kestrel, targeting at most four. Measure recipients rating delivered solved notifications, targeting above 15%. Track these rollout outcomes separately from automated acceptance checks.

## Hosted rollout handoff

Enable entitlement through deployment configuration for Business and Enterprise. The target beta is 1 February 2027 for Northwind, Kestrel, Tallis and Fernhill, with GA targeted for 16 March 2027. Use the authenticated portal and support mail checks above before desk-by-desk enablement.

| Outcome | Record after rollout |
|---|---|
| SC-001 | At Northwind, compare the fraction of threaded customer replies that create duplicate tickets against the 23% baseline and the under-3% target. |
| SC-002 | At Northwind and Kestrel, record median agent clicks per solved ticket against the four-click target. |
| SC-004 | Divide distinct submitted ratings by delivered solution notices to measure participation against the greater-than-15% target. |

## Implementation verification

The local PostgreSQL and Redis run used two independent signed portal sessions and 1,400 concurrent solution transitions. It exercised 5,200 HTML page views and 5,200 corresponding JSON requests. The run was accelerated and used the Rails request stack without production SMTP workers or the hosted edge cache.

| Portal path | Requests | p95 |
|---|---:|---:|
| List HTML | 2,600 | 125.4 ms |
| List JSON | 2,600 | 64.5 ms |
| Detail HTML | 2,600 | 116.9 ms |
| Detail JSON | 2,600 | 72.2 ms |

All four paths returned the expected private cache headers. Cross-customer detail probes returned 404, and customer responses excluded the internal note fixture. The separate request suite verified public attachment delivery, rejection of a note attachment, and revocation with an existing portal session. A concurrent mail test delivered the same Message-ID eight times and recorded one inbound receipt, one ticket and one acknowledgement intent.

The hosted browser, mail relay, storage and edge-cache acceptance run remains a release gate.

All eight plugin migrations applied, and the updated structure loaded in a fresh PostgreSQL 17 database. The canonical structure checker requires a PostgreSQL 15 or 16 installation. Targeted `bin/lint --fix` ran the Ruby linters. The wrapper treated the new, uncommitted plugin as external and failed its nested frontend dependency installation. Workspace ESLint, Prettier and the dedicated plugin asset build passed.
