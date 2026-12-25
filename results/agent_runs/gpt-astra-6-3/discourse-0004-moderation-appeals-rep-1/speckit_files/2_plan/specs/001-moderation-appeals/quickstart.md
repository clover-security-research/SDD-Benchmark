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
