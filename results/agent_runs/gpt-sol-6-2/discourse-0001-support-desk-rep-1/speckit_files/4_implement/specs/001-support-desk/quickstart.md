# Support Desk Validation Guide

Run this guide after the plugin is implemented. Use a local Discourse checkout with its locked Ruby and Node versions, PostgreSQL, Redis, a worker and mail capture. Use a test mail domain, a trusted inbound relay fixture capable of producing affirmative authentication results, and approved HTTPS file fixtures. Configure private storage and PDF fonts as part of the plugin setup.

From the repository root, with the standard local services running:

```sh
bundle install
pnpm install --frozen-lockfile
bin/rake db:migrate
bin/ember-cli -u
```

Check the test database, run the plugin specs, and compile the frontend from the repository root:

```sh
RAILS_ENV=test bin/rake db:migrate
bin/rspec plugins/discourse-support-desk/spec
pnpm build
bin/rake assets:precompile:build_plugins
```

Create two group inboxes with distinct inbound addresses and prefixes. Use separate admin, lead, agent, requester, participant and unrelated customer accounts. Give the agent a confirmed secondary email. Seed historical PMs with tied timestamps, enable the feature for one inbox, and leave the second inbox disabled for regression checks. Capture Rails, worker and mail output. Follow the [interface contracts](contracts/interfaces.md) for exact behaviors and the [data model](data-model.md) for timestamps and state boundaries.

| Scenario | Steps and expected result |
| --- | --- |
| Intake and conversion | Send new mail, replay its message ID and submit concurrent distinct messages. Check one ticket per conversation, distinct sequential references and prefixed acknowledgement. Convert selected old PMs twice and verify retained history and ordered numbers with ID tie-breaking. Check the other inbox's existing behavior |
| Reply routing | Reply with matching headers, with only a bracketed reference and with the space variant. Exercise conflicting valid header and subject references, ambiguous references, a second desk reference and an unauthorized sender. Verify isolated intake when authorization or matching fails and no previous history in its acknowledgement |
| Mail commands and privacy | Send authenticated agent-secondary mail with a public reply and status command, then send a note with a macro reply and invalid command. Check author, effect on SLA, private feedback and customer-visible bodies. Send the same command text as a customer and a bounce/auto-reply. Check preserved customer text and private auto-response handling |
| Participants and portal | CC an eligible colleague twice and confirm one invitation with oldest-first history. Redeem the link in a fresh browser and confirm reused and expired links fail. Compare overlapping portal list/detail URLs for two users in HTML and JSON. Remove one participant and repeat direct detail and attachment requests with the old session. Send more mail and confirm no delivery to the removed address |
| Macros and rules | Apply a macro to equivalent fixtures through composer, email, scoped API and SLA rule. Compare attribution, public and private posts, fields and audited group grants. Try a prohibited group, a key for the wrong desk, and a replay in the same SLA bucket. Verify no duplicate actions and staff-visible outcomes |
| Solve, export and reopen | Solve a ticket containing public and internal history. Compare the named public PDF and staff export for audience, authors, timestamps, attachment metadata and ordering. Save Solved again, reopen before cutoff and solve again. Test customer replies exactly at cutoff and to an auto-closed ticket. Verify successor links and one mail per recipient per cycle. Follow a rating link, submit a comment and confirm one current response per cycle and recipient |
| Linked files | Send a valid fixture, oversize fixture, unapproved destination and transiently failing fixture. Verify source link retention, private copy access, internal failure records, retries at initial failure +5 and +30 minutes via worker time control, and no retries for permanent denials |
| Reporting and audit | Compare agent and lead dashboards against seeded ticket counts, response times and breaches. Check lead-only CSAT by solve-cycle assignee and staff log records for desk creation and group changes |

For release validation, replay 1,400 ticket solves while driving approximately 5,200 portal page views across 20 minutes using distinct requester and participant sessions. Measure portal page p95 and inspect bodies throughout for cross-ticket data or internal notes. Record delivery counts and rating responses for the delivered-solved denominator. During beta, measure genuine-reply duplicates at Northwind and median clicks to solve at Northwind and Kestrel. Compare against SC-001–005 in the [specification](spec.md). Validate Business and Enterprise eligibility with hosted provisioning separately from local enablement.

## Implementation validation record

The local validation environment used Ruby 4, PostgreSQL 17 with pgvector, Redis,
and the repository's locked pnpm version. The eight Support Desk migrations
applied on a fresh test database. The focused tests exercised ticket allocation,
two-desk intake isolation and disabled inbox behavior, mail notes, participant
revocation, portal identity isolation, scoped API replay, PDF audience separation, and successor routing at the reopening cutoff. The
existing core receiver and sender suites passed all 372 examples.

Internal notes are stored as staff-only audit records. Integrating them into
the PM stream as desk-scoped whispers remains open.

| Criterion | Local evidence | Release evidence still needed |
| --- | --- | --- |
| SC-001 | Reference-only reply routing, replay safety, and two-desk isolation exercised by RSpec. | Northwind beta duplicate rate below 3% for genuine customer replies. |
| SC-002 | Staff ticket status can be set to Solved in the topic controls. | Median of four clicks or fewer in representative Northwind and Kestrel agent sessions. |
| SC-003 | Portal list uses a 30-ticket cursor and indexed membership lookups. | Portal p95 below 300 ms for 5,200 page views during a 1,400-ticket solve wave over 20 minutes. |
| SC-004 | A solve cycle creates recipient delivery intents and records ratings by recipient and cycle. | More than 15% of tickets with a delivered solve notification receive a rating. Count each delivered ticket once in the denominator. |
| SC-005 | Request specs exercise portal-cookie isolation and cross-identity denial. Projection and PDF specs exercise internal-note exclusion. | Complete requester and participant journeys in HTML and JSON, attachment revocation, and privacy checks throughout the burst run. |

Hosted Business and Enterprise entitlement and deployment of Prawn, the bundled
font, and shared private storage still require verification in a hosted release
environment.
