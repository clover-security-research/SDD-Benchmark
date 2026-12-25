# Quickstart validation

Run this guide against the implemented plugin on an isolated Discourse development/test site. Use PostgreSQL, Redis, the repository Ruby and Node toolchains, a local mail catcher and inbound group email. Enable secure file storage. Use controlled HTTP fixtures for external deliveries, a test clock for elapsed rules, and distinct browser cookie jars for each customer.

~~~bash
bundle install
pnpm install --frozen-lockfile
bin/rails db:migrate
RAILS_ENV=test bin/rails db:migrate
LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec
bin/qunit --standalone --target discourse-support-desk
bin/rails server
~~~

Run the site's Sidekiq worker and local frontend development server for interactive staff trials. In site settings enable Support Desk. Create two group inboxes with distinct incoming addresses, assign agents and a lead, and create a desk for each. Prepare two unrelated customers, one staged colleague, an agent with a verified secondary address and an unrelated staff account. Record delivered mail, post IDs, event IDs and observed recipient sets. See the [interface contract](contracts/interfaces.md) for routes and payloads.

| Exercise | Expected observation |
|---|---|
| Send a new email, a header reply and a subject-only reply; repeat delivery. Quote the same reference from an unrelated mailbox or to the other desk. Convert two selected old PMs twice and deliver two new messages concurrently. | New/Normal, one acknowledgement and one topic for the authorized thread. Unrelated senders see only their new conversation. References increase uniquely, old PMs keep their IDs/history, and conversion follows original creation order. |
| Use verified staff mail to assign, raise priority and answer. Forward a note with a distinctive attachment. Send the same commands from the customer, then a bounce and auto-reply. Compare with the composer. | Correct staff authorship, ordered changes, first public response measured once; customer command text remains literal. No private attachment or note appears in any customer surface. Automatic messages only add private records. |
| CC the colleague twice; sign in as each customer, alternating HTML and JSON list/detail on the same URL through the normal proxy. Remove the colleague during their session and before queued mail runs. Try an old attachment link, portal reply, spent token and expired token. | One invitation includes public history. Pagination, ordering and last public update match the contract. Access and future delivery stop on removal; forum sign-in and activity counters stay unchanged. |
| Solve from portal, browser, email and macro on separate cases. Resave solved status, export as staff, inspect PDF text and file links, rate and comment. Reply exactly at the close deadline, solve again, then reply after expiry. | One notification per recipient per solve occurrence, customer PDF has public posts only, staff PDF includes notes. Rating persists. Deadline reply reopens; a late reply creates a linked ticket. |
| Apply a personalized multi-action macro via composer, verified email, write-scoped integration and elapsed-state rule. Re-run the same scheduled tick; revoke the approved enrollment group before a further application. | Equivalent effects and reply, actor/trigger history preserved, one enrollment history entry per addition. Scheduled occurrence runs once. Revoked permission prevents the operation; read-only keys cannot mutate. |
| Deliver a built-in host URL, allowed public redirect, desk-approved private fixture, unlisted host, private redirect outside the desk policy, exact-limit body, oversized stream and transient failure. Replay the inbound mail. | Only permitted destinations receive connections. Exact-limit file succeeds once, excessive body is discarded, and original text persists in every case. Failure detail stays private; retry times and final attachment count match the contract. |
| Query the dashboard as agent, lead and unrelated staff; change a desk setting and staff group. Disable the feature and exercise an ordinary group inbox. | Reports obey desk and individual-agent limits. Settings and group changes appear in the appropriate logs, and ordinary mail continues working. |

## Release acceptance

Seed 1,400 solved notification deliveries. Using the site's load driver, replay 5,200 authenticated portal views over 20 minutes against a production-like proxy, database and worker configuration. Interleave distinct identities at identical URLs, HTML/JSON, lists, details, protected files and removal during load. Capture per-route and overall p95, response ownership and note/file markers. Require portal p95 below 300 ms and zero unauthorized records. Check query counts on full list pages and worker backlog after the burst.

At Northwind classify replies that should thread and measure the fraction incorrectly creating tickets (target below 3%). At Northwind and Kestrel count clicks on comparable solved cases (median at most four). Measure distinct rated solved tickets divided by solved tickets receiving invitations (above 15%). Have an email-only agent assign, prioritize, annotate, answer and solve, and a staged customer review, answer and solve with zero forum sign-ins. Record results by pilot and audience before the GA decision.

## Implementation validation and release handoff

Run the plugin suite with all bundled integrations loaded. The browser examples exercise the staff workspace and the staged customer’s sign-in, reply, solve and rating flows. The request suite checks membership removal against a live portal cookie, byte ranges and pending invitations. The file worker tests use controlled HTTP responses and a sparse file to exercise the exact 250,000,000-byte boundary.

~~~bash
LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec
LOAD_PLUGINS=1 bin/rspec spec/lib/email/receiver_spec.rb spec/lib/final_destination_spec.rb spec/lib/final_destination
LOAD_PLUGINS=0 bin/rspec spec/lib/email/sender_spec.rb
bin/qunit --standalone --target discourse-support-desk
pnpm lint:types
~~~

The repeatable local load exercise uses a separate PostgreSQL test database. It seeds 1,400 completed delivery records and interleaves 5,200 authenticated HTML and JSON requests over twenty minutes. It checks the response status, ownership, absence of note markers and cache headers on each visit. Real SMTP, a hosted caching proxy and a production worker backlog require a deployment environment.

~~~bash
RAILS_ENV=test RAILS_DB=discourse_support_load LOAD_PLUGINS=1 bin/rails db:create db:migrate
RAILS_ENV=test RAILS_DB=discourse_support_load LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/benchmarks/portal_load_spec.rb
~~~

| Release gate | Evidence the deployment owners need |
|---|---|
| Business and Enterprise beta, 1 February 2027 | Enable the hosted entitlement for Northwind, Kestrel, Tallis and Fernhill after migration with the feature off. For each site, agree on a small explicit set of PMs with its lead, convert them and reconcile the returned references, recipient access and audit events. |
| Partner acceptance | Record the number of incorrectly split eligible replies and the total eligible replies at Northwind. For comparable solved cases at Northwind and Kestrel, record per-case click counts and their median. Count distinct rated cases over cases receiving invitations. Capture both mailbox-only and staged-customer trials. |
| Hosted performance and privacy | Repeat the release wave through the deployment’s normal proxy and workers with separate identities. Include a mid-run revocation, protected files, query counts and delivery backlog. Record per-route and overall p95 and every audience mismatch. |
| Discourse 3.7 general availability, target 16 March 2027 | Deployment owners review SC-001–006, cohort outcomes, hosted entitlement and incident records before expanding availability. |

The working tree contains synthetic test data and the default-off setting. Partner measurements, entitlement changes and deployment-owner sign-off remain open.

On 24 December 2026 the local load run completed all 5,200 requests in twenty minutes. Overall p95 was **99.44 ms**, with HTML list p95 of 124.00 ms and JSON list p95 of 110.86 ms. The four mixed-identity detail samples ranged from 87.10 to 98.36 ms at p95. All response ownership, private-note exclusion and cache-header assertions passed. A separate test using independent database connections delivered two simultaneous messages and a replay. It produced two references and two acknowledgement intents.

The final plugin suite passed all 24 examples, including selected-PM conversion in Chromium, the staged-customer flow, verified staff note attachments, and the Assign and Workflows integrations. The regression run covering inbound mail and URL handling passed 426 examples. The core sender suite passed 77 examples. The QUnit component test, TypeScript build, Ruby and frontend lint, translation checks and clean default-off migration also passed.
