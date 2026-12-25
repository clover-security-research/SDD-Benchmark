# Validation guide

Run after implementation on a disposable development site with the repository Ruby and pnpm versions, PostgreSQL, Redis, mail capture, background workers and a browser. Use test provider credentials for enabled social login and a browser supporting passkeys.

## Setup

From the project root run the following, then start the normal development worker if jobs are not running inline.

```sh
bundle install
pnpm install --frozen-lockfile
bin/rake db:migrate
RAILS_ENV=test bin/rake db:migrate
bin/rails server
```

Start the frontend in a second terminal with `bin/ember-cli`. Use the local development URL it prints. Create an admin, two moderators, a member and a category with its own moderation group. Enable DSA reporting, configure community rules and an appeal mailbox. Record two actions for the member before activation. Check the email fallback and inaccessible case pages. Enable appeals, set settlement links and wait for historical enrollment.

## Automated checks

The appeals paths below are planned test locations. Run alongside existing DSA regressions.

```sh
bin/rspec spec/models/dsa spec/services/dsa spec/requests/dsa_notices_controller_spec.rb spec/lib/dsa/appeal_instructions_spec.rb
bin/rspec spec/requests/dsa_appeals_controller_spec.rb spec/jobs/dsa_appeal_application_spec.rb spec/system/dsa_appeals_spec.rb
bin/qunit --filter "appeals"
bin/lint --fix --recent
```

Use frozen time, separate database connections for races and controlled job failures for the [record invariants](data-model.md). Compare all responses with the [contract](contracts/appeals.md).

## Walkthroughs

1. **Member.** Follow a suspension email using password, social, passkey and email-code login in separate sessions. Check two distinct decisions, limited navigation, page redirects and denied ordinary API requests. Edit the original post and confirm the original remains visible. Save and resume a draft. Test 49, 50, 20,000 and 20,001 characters and 10 versus 11 mixed items. Confirm invalid drafts survive. File at the exact deadline and reject a new filing just after it on a second decision. Continue an open case past deadline. Check logout, loss of eligibility, expiry and automatic restoration separately.
2. **Visitors.** Submit a notice and close it through No action in the PM. Check the reporter's email points to the reported content. Verify the reporter and an unrelated mailbox in separate browsers. Check roles, failed/reused codes, unrelated case denial, 30-day expiry and renewed access. Submit simultaneously and confirm both entries in one review. Quote relative and absolute local links, a deleted post, a missing opener and an external link. Edit sources and compare snapshots, private file downloads and HTML across browsers.
3. **Review.** Check category and fallback routing, reassignment rights, original admin exclusion and an empty independent pool. Compare staff timeline with party JSON, rendered thread, mail, attachment metadata and HTML. Send several replies within an hour and verify one guest digest. Race two confirmations for every supported outcome on fresh cases. Expect one outcome, one effect and one delivery per recipient. Verify invalid modifications, expired and superseded measures, transient recovery and persistent failure at 24 hours. Check team attribution, audit events and read-only access after resolution.
4. **Reporting.** Cross local New Year with concurrent writes, rerun backfill and check stable references and first number 000001. Include unfiled, open and decided examples in both years. Compare every filtered public row to CSV, independently calculate counts, medians and overturn percentages and inspect blank fields. Check non-admin export denial, register disablement and full feature disablement.
5. **Partner acceptance.** Observe all three filer roles completing unaided and identifying evidence. Require full remedy and two-year reconciliation coverage. Measure median decision duration and share decided within 14 days for mature filing cohorts, counting overdue open cases as misses. Compare partner mailbox totals in the 60 days before and after activation for at least an 80% drop. Report zero-baseline sites separately.

## Implementation evidence and rollout record

On 2026-12-23 the disposable PostgreSQL and Redis test site ran the migrations, captured mail in the test adapter and exercised jobs under test control. The frontend build, type checks and eight appeals QUnit tests passed. The broader Ruby regression run had 710 examples, zero failures and seven pending examples. A subsequent focused run passed 187 examples. Another 41 suspension and passkey regression examples passed. Desktop and mobile browser runs covered restricted navigation, evidence controls and staff history visibility. Live social login and physical passkey walkthroughs still require provider credentials and a device.

| Check | Local evidence | Partner evidence needed |
| --- | --- | --- |
| Privacy and anonymity | Request and browser tests separate staff history from party views. Private file tests check authorized access and the reviewer image derivative. | Have a partner compare independent party sessions, staff views, downloads and mail. Record reviewer, date and findings. |
| Unaided filing | Automated scenarios exercise member, reporter and verified visitor access. | Observe each role finding evidence and filing without prompts. Record successes, attempts and obstacles by role. |
| Remedies | Confirmation and application specs cover uphold, overturn and modification, reviewer exclusion, duplicate confirmation, stale measures and retry handling. | Record each supported measure and outcome against actual state, attribution and delivery count. |
| Two-year reconciliation | Report request tests compare annual rows, CSV and aggregates. A synthetic 730-day plan check used 73,000 decisions and 36,500 filings with a 1.5-day median and 50% overturn rate. Backward index scans returned 101 register rows and 51 queue rows including lookahead. | Reconcile both years against partner records and record discrepancies without copying personal data. |

For the February 2027 beta, keep activation opt-in and record partner privacy approval and walkthrough results here. Before April 2027 GA, repeat the matrix and record open backlog by age, failed applications older than 24 hours and recovery owners. No partner approvals or live observations were available during implementation.

For each site record activation date, observation cutoff, mature filings, decisions within 14 days, overdue open cases and median time to decision. SC-01 requires a median below five days and at least 90% timely decisions among filings aged at least 14 days. Count overdue open cases in the denominator. For SC-02 record mailbox totals for equal 60-day windows immediately before and after activation. Calculate the reduction as (before − after) / before, targeting at least 80%. List zero baselines separately with raw counts and no percentage. Both metrics await mature cohorts.
