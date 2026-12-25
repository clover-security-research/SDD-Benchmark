# Support Desk validation guide

Run after implementation in a disposable Discourse development site with PostgreSQL, Redis, incoming group email, staged users, private uploads, assignment, a mail capture transport and running job workers. Use controlled mail and file fixtures. From the repository root run the following after installing the repository toolchain.

```bash
bundle install
pnpm install --frozen-lockfile
bin/rake db:migrate
RAILS_ENV=test bin/rake db:migrate
bin/rspec plugins/discourse-support-desk/spec
bin/qunit plugins/discourse-support-desk/test/javascripts
bin/dev
```

Use the [web](contracts/web.md) and [mail](contracts/mail.md) contracts for expected payloads and [data model](data-model.md) for persisted outcomes. Use test time travel for deadlines and job retries.

1. Create two incoming groups, separate agent and lead groups, two customers and an unrelated staff account. Verify ordinary behavior while disabled. Enable one desk as admin. Check lead restrictions and reject duplicate inbox or prefix. Send first customer mail and expect one New, Normal, unassigned [SD-1] acknowledgement. Replay identical MIME, then send concurrent distinct mail. Verify one post per message and unique sequential references. Convert older PMs twice and verify order, silence and untouched second inbox.
2. Reply as a secondary address with subject sd 1 and CC the second customer. Inspect one public welcome. Test conflicting headers, ambiguous references, unrelated sender review, unverified staff and bounce suppression. Send #note, #assign me and #priority urgent on separate lines with a file. Check urgent ownership and outstanding response. Confirm no customer or unrelated staff access via search, mail, JSON, direct file links or exports. Forward a public answer and verify both recipients and first-response time. Repeat commands as customer and verify literal text.
3. Compare known and unknown submissions. Race two redemptions and test expiration at 30 minutes and 30 days. Verify no forum login or activity. Give each customer private cases alongside the shared one. Test pagination with 31 tickets and alternate identities in one browser. Solve as participant, compare both emailed PDFs against staff export, rate and comment. Remove participant and retry old URLs and delivery. Reply just before and exactly at closure on separate cases and check reopening versus isolated successor.
4. Apply equivalent personalized macros via toolbar, email, scoped API and timed rule. Check action order, one reply, history, denied grants, revoked access and read-only key rejection. Run two ten-minute scans after five days Pending, then leave and re-enter Pending for another five days. Expect one system execution per period. Verify late replies retain breach and dashboard satisfaction scope follows resolution assignee.
5. Serve 140 MB, exactly 250 MB and one byte over, blocked redirects, unlisted links and transient errors. Confirm private failure notes, original links, retries at +5 and +30 minutes and one attached copy on success. Verify full staff PDF and public-only customer copies across all cases.
6. In isolated staging send 1,400 resolution messages to captured addresses. Replay 2,600 list and 2,600 detail browser navigations over 20 minutes with rotating identities. Measure navigation to visible content separately for each route, require p95 below 300 ms and assert expected customer IDs and file access on every view. Fail on any disclosure.
7. At each beta desk complete the email-only agent and staged requester trial. During the first full beta month compare matched case mixes. Audit Northwind unintended new tickets divided by intended active replies below 3%, median clicks through solve at Northwind and Kestrel at most four, and unique rated invitations over delivered invitations above 15%. Review privacy failures before rollout.


## Local verification record

The implementation groups desk operations in the staff controller and portal operations in the portal controller. Request specs share fixtures in `spec/requests/tickets_spec.rb`. The scheduled job handles both closure and rule scans. Run the plugin suite with `LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec` and the browser tests with `bin/qunit --standalone plugins/discourse-support-desk/test/javascripts`.

On 2026-12-25 development and test migrations succeeded. Two independent database connections on an isolated test database checked single-use grant consumption, sequential numbering for simultaneous intake, one rule occurrence for racing workers, and one isolated successor when the scanner and customer reply raced past closure. Each check passed.

The complete plugin suite passed 40 Ruby examples, including two Chromium system tests, and five QUnit tests. The browser specs use a local HTTP test server with Secure cookies enabled for localhost. The portal uses the normal Secure cookie policy in production. The combined lint wrapper failed while loading the local Ruby AST library and installing JavaScript dependencies. After restoring dependencies from the unchanged lockfile, direct checks passed for RuboCop, ESLint, Stylelint and Prettier. No core model serializer fields changed.

The combined receiver and Guardian rerun passed 594 of 595 examples. Both large HTML email cases intermittently exceeded their 10-second conversion timeout. All 300 Guardian examples passed. Ten upload creator image-processing examples failed in the broader run. The temporary ImageMagick install was outside the process sandbox's permitted paths. The sandbox was left enabled.

## Local replay record

On 2026-12-25 the isolated database used four staged customers with separate cases and private files. A test transport captured 1,400 resolution messages with named PDFs by repeatedly solving these cases. Two Chromium contexts rotated identities in place. Every navigation checked the expected reference and customer text, absence of other customer markers, contents of the authorized download and a 404 for a different customer's file. Timing ran from navigation start until the main content was visible and readable, before the file checks.

| Run | List views | Detail views | List p95 | Detail p95 | Disclosures |
| --- | ---: | ---: | ---: | ---: | ---: |
| One Rails worker, concurrent test workloads | 2,600 | 2,600 | 313 ms | 326 ms | 0 |
| Two Rails workers, isolated replay | 2,600 | 2,600 | 213 ms | 178 ms | 0 |

The second run lasted 1,199.79 seconds. It reused the captured dataset and replaced each tab every 50 pairs while retaining browser context. Both routes passed the 300 ms target. The runs differed in worker count, background load and tab lifetime, so the difference cannot be attributed to worker count alone. The local fixture used test mail and locally stored files with secure access controls. It does not measure hosted storage latency or partner case diversity.

## Beta rollout evidence

Business and Enterprise provisioning is external to the plugin. Keep activation off by default. Before expansion, obtain confirmation from hosting operations for both plans and record the responsible person, activation date and desk identifiers. Record results separately for Northwind and Kestrel, excluding customer content, email addresses, file URLs and credentials.

| Measure | Collection and acceptance | Evidence |
| --- | --- | --- |
| SC-001 | Northwind, first full beta month. Divide unintended new cases by replies intended for active cases, under 3%. | Awaiting partner data |
| SC-002 | Both desks, comparable cases over the same month. Record sample sizes and median clicks through solve, at most four for each desk. | Awaiting partner data |
| SC-003 | Record list and detail p95 separately and count unauthorized views and downloads during step 6. | See local replay record |
| SC-004 | Count distinct rated invitations divided by delivered invitations in the first month, above 15%. Exclude undelivered attempts and repeated votes. | Awaiting partner data |
| SC-005 | At each desk observe one agent assigning, annotating, answering and solving by email, and one staged requester reading and replying without registration. Record date and pass or failure for each role. | Awaiting partner trials |
| SC-006 | Compare each public transcript and authorized file list against the complete staff export. Record sample size, private disclosures and incomplete exports. Both failure counts must be zero. | Awaiting partner acceptance |

Pause expansion on any disclosure and retain only anonymized case identifiers for follow-up. No hosted entitlements or partner outcomes are inferred from local testing.
