# Validation guide

Run after implementation from repository root on a disposable development site with Ruby, Bundler, Node, pnpm, PostgreSQL, Redis, a browser, local mail capture and test social provider configured. Use a secure local origin for passkeys. Start workers with the development stack.

```bash
bundle install
pnpm install --frozen-lockfile
bin/rails db:prepare
RAILS_ENV=test bin/rails db:prepare
bin/dev
```

In another terminal run the planned focused suites.

```bash
bin/rspec spec/services/dsa/appeals spec/requests/appeals_spec.rb spec/jobs/appeals_spec.rb spec/system/appeals_spec.rb
bin/qunit frontend/discourse/tests/acceptance/appeals-test.js
```

Use [contracts](contracts/http.md) for paths and [data model](data-model.md) for expected transitions. Use frozen time and parallel database connections in automated checks.

1. Configure DSA reporting, community rules, notice group and mailbox. Create two statements for one member before activation. Confirm mailbox fallback and ordinary suspension denial. Enable appeals as admin, verify defaults, historical references and independent windows. Repeat backfill and race year rollover with live recording. Expect unique stable references. Check chat fallback and GA prompt with frozen date.
2. Suspend the member and test password, social, passkey and email code in separate sessions. Open the email link and My appeals. Verify isolation on unrelated HTML, JSON, uploads and realtime subscriptions. Edit source before filing. Quote original, attach screenshot, resume draft and submit. Check 49/50 and 20,000/20,001 characters, ten/eleven mixed items, deadline and one second later. Expect invalid edits retained. Race two filings and verify one thread. Leave other decision untouched.
3. Close a notice from its PM with No action. Use three browsers for reporter, invited representative and unrelated address. Verify invalid, reused and expired codes fail, reference alone fails, invited filing succeeds and access requires verification again at day 30. Test cross-case file denial. Compare cards after source edits and deletion, restricted links, failed external previews and unavailable originals. Check guest locale, hourly digest, member notification and HTML before and after resolution for private data and staff attribution.
4. Exercise category routing, disabled routing, fallback and empty teams. Try original admin and independent reviewer, change group membership, reassign and ask a question. Verify private notes and audit history. Race decisions, reject blank reasons and invalid dates. Run every remedy matrix cell and uphold. Simulate worker crash, retries, expired and replaced sanctions and 24-hour failure. Verify single effects, honest status, admin alerts, session restoration or renewed denial and logout.
5. Seed multiple years with unappealed, pending and decided cases. In one type include one overturn in two days and one uphold in four days plus one pending. Expect three filings, 50% overturned and three-day median. Compare every filtered CSV row with public fields and dashboard totals. Disable publication and verify public denial and retained admin access.
6. For partner acceptance compare mailbox counts 60 days before and after activation (target ≥80% drop). Follow each filing at least 14 days, count overdue open misses, require ≥90% timely and median decided duration under five days. Observe at least nine successful unaided journeys per ten across roles. Require independent decisions, exactly one intended effect, zero staff leaks and complete export reconciliation.

## Deployment and operations

Deploy the additive migration and capture code with appeals disabled. Keep the reporting mailbox staffed. On each site run the backfill job and wait for both the missing statement count and reserved count to reach zero. Compare yearly statement counts to the register and inspect gaps before activation. Repeat reconciliation after imports. Never fill historical gaps with current content or assume the classifier made the decision.

Use these counts in the Rails console for the selected site. Collect counts and ages only. Exclude addresses, tokens, references, evidence, notes and message bodies from telemetry.

```ruby
Dsa::Appeals::ReserveReferences.missing.count
AppealDecision.where(kind: "reserved").count
AppealDecision.group(:gap_reason).count
Appeal.where(status: %w[open under_review]).minimum(:filed_at)
AppealApplication.group(:status, :last_error).count
AppealApplication.where(status: "pending").minimum(:next_attempt_at)
AppealDelivery.where(sent_at: nil).minimum(:due_at)
```

Check workers and mail transport if due work remains across two five-minute reconciliation cycles. Investigate failed relief immediately. Compare the recorded version with the original action and any later action before intervention. Never force a stale remedy or replay a completed application. Escalate unassigned cases to independent administrators and review unresolved cases before day 14. To roll back intake, disable appeals, verify mailbox instructions and keep the schema, capture and workers running until confirmed remedies and deliveries drain.

## Implementation and validation record

The application route map owns the entry points. Case pages use a separate Rails shell so restricted sessions need no general application bootstrap. Tests use local mail capture and job execution. The frontend build, focused QUnit checks, Chromium filing journey, focused Rails tests and changed-file lint passed. A broader regression run had one SSO failure because the local Ruby CGI library lacks CGI.parse. Live identity providers, physical passkeys, full keyboard and theme coverage, and partner traffic remain deployment checks.

## Partner measurement log

At beta on 8 February 2027 record each site's activation time in UTC, baseline mailbox volume and cohort size. Before the 6 April prompt review readiness separately from completed cohort results. A full 60-day observation for a site activated on beta day ends on 9 April. Allow another 14 days for the last filings. Do not pool partial sites or treat missing observations as zero.

| Measure | Calculation per site | Observed |
| --- | --- | --- |
| Mailbox diversion | One minus post/pre counts for equal 60-day windows. Flag zero baseline as undefined. | Awaiting partner windows |
| Timeliness | Resolved within 14 days divided by all mature filings including overdue open cases. Median elapsed days across resolved filings. | Awaiting follow-up |
| Usability | Unaided completions divided by attempts, broken down by role | Awaiting observed sessions |
| Integrity | Count original-actor decisions, incorrect or duplicate effects and identity disclosures separately | Awaiting cohort audit |
| Reporting | Count mismatched public fields and missing or extra CSV rows against the same frozen register | Awaiting cohort export |

Apply step 6 thresholds to the completed log. Hold expansion for independence, privacy, remedy or reconciliation failures.
