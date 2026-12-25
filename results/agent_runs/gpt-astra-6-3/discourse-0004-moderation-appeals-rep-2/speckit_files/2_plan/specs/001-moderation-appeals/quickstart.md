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
