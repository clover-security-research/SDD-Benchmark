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
