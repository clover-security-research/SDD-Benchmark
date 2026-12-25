# Validation guide

Run after implementation on a disposable development site with repository Ruby and bundle, pnpm dependencies, PostgreSQL, Redis, a working job worker, captured outgoing mail and test social and passkey providers. Use separate browser profiles and synthetic evidence. From the checkout root run the following, starting the development server in a separate terminal.

```sh
bin/rails db:migrate
RAILS_ENV=test bin/rails db:migrate
bin/rspec spec/services/dsa spec/requests/appeals_spec.rb spec/system/appeals_spec.rb spec/lib/dsa/appeal_instructions_spec.rb
bin/qunit --filter Appeals
bin/dev
```

The appeals request and system files and QUnit module are planned coverage. Use frozen time in automated scenarios. Compare responses with [HTTP contracts](contracts/http.md) and persisted transitions with the [model](data-model.md).

1. Create an administrator, two category moderators, a member and two external mailboxes. Configure DSA rules, notice group and fallback email. Verify default off, reporting dependency, non-admin denial, minimum window and chat fallback. Import two years of statements including missing historical content. Repeat import and verify stable references, year reset and original deadlines.
2. Hide a flagged post and suspend its author separately. Edit the post. Follow the suspension link through each login method and verify both cases, historical text, restricted navigation, logout and denial of ordinary API, notification, draft and upload access. Lift suspension and verify immediate normal access.
3. Close linked notices from the PM with No action. Check each reporter delivery. Test wrong code, matching mailbox, forwarded reference with unrelated mailbox, another case and expiry at day 30. Confirm party roles, shared replies, hourly digest limit and immediate outcome mail.
4. Save and reload a quoted draft. Submit 49, 50, 20,000 and 20,001 characters with ten and eleven items. Verify rejected drafts survive. Include an upload, topic, relative post, deleted post and external URL. Correct an unavailable item. Edit or delete sources and compare cards and HTML downloads across roles. Check for staff names, metadata and private notes. Confirm no search or topic listing entry.
5. Race two first filings just before deadline and verify one case with both messages. Test first filing exactly at expiry separately. Continue pending replies after expiry while suspended. Decide and verify access ends only when both eligibility conditions lapse. Test an expired sanction with a live filing window.
6. Use the original actor as admin and verify claim and decision denial. Remove independent category reviewers then fallback reviewers. Verify rerouting, unassigned state and authorized reassignment. Check queue filters, full timeline and profile links. Exercise every cell of the [outcome matrix](spec.md#independent-review-and-remedies), invalid dates, blank reason and missing confirmation. Race decisions and replay jobs. Expect one effect, one outcome delivery per party, staff logs and read-only history. Simulate supersession, departed actor and transient failure through 24 hours. Verify conflict protection, recovery and admin escalation.
7. In one decision year create four cases with one unfiled, one pending, one overturned after two days and one upheld after six days across New Year. Expect four rows, three filings, 50% overturned and four-day median. Add another year and reconcile filters, type subtotals and CSV fields. Disable publication and verify private admin access and public denial.
8. Record unaided walkthroughs for all four personas and reviewer evidence checks. For monthly filing cohorts observed at least 14 days measure median decided duration below five days and at least 90% decided within 14 days including overdue misses. Compare same-site mailbox counts for the full 60 days before and after enablement for at least 80% reduction. Report zero baseline separately.

## Cutover and rollback

Keep built-in appeals off during migration. Finish deploying the new statement writer and drain old web and job processes before starting the historical import. Run `bin/rails runner 'Dsa::ImportAppealDecisions.call'` for each site. Restart after interruptions using the same command. Check `Dsa::AppealAvailability.reconciled?` and compare statement totals against decision totals, including unclassified and chat rows. Check for missing or duplicate year ordinals before enabling access. Retain the configured email for chat and rollback. To roll back, switch off built-in appeals, keep workers running for committed applications and deliveries, and preserve the decision, reservation and counter tables.

## Operations and partner measurements

Inspect `Dsa::AppealMetrics.backlog` from a site console. Monitor the oldest unassigned filing, missing original actors, pending deliveries and application counts. Investigate conflicts and failures from the admin review queue against staff history. Do not log submissions, addresses or case details. Confirm transient failures retry and stop within 24 hours. Check worker health if pending delivery or application counts continue to grow.

For SC-01 use `Dsa::AppealMetrics.monthly` for completed UTC filing months aged at least 14 days. Divide within-target decisions by all filings including outstanding cases. Compare median seconds with 432000 and the fraction with 0.90. For SC-02 compute (before minus after) divided by before from the paired 60-day counts in step 8. A zero baseline has no defined percentage, so report both counts separately. For SC-03 record independent completion and assistance needed per persona and reviewer. For SC-04 record counts of reviewer conflicts, disclosed identities and missing effects from step 6. For SC-05 compare exact ordered CSV and register values and reconcile annual counts by type using step 7. Record future partner observations separately from local automated test results.

## Local validation on 2026-12-23

Development and test migrations passed on PostgreSQL 16. The structure check found an up-to-date dump and no unexpected rows. The focused Ruby run passed 409 examples, including the suspended-member browser scenario and existing moderation regression specs. The frontend build, all 8 Appeals QUnit tests, TypeScript checks, implementation lint and whitespace checks passed. QUnit used a local test server with Chromium and system fonts installed.

These results do not measure partner outcomes. Hosted deployments opt into the February 8, 2027 preview by returning true from the `dsa_appeals_hosted_partner` modifier. From April 6, 2027 the release gate opens for all deployments. Both stages still require DSA reporting and built-in appeals to be enabled.
