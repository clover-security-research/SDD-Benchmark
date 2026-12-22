# Moderation Appeals validation

Run after implementation in a local development or disposable staging instance. Prepare the repository's pinned Ruby and Node toolchains, Bundler and pnpm, PostgreSQL, Redis, a worker, browser test dependencies and a test mail inbox. Use nonproduction accounts and storage.

```sh
bundle install
pnpm install
bin/rake db:migrate
bin/ember-cli -u
```

Use the local development URL printed by the launcher and run the Sidekiq worker if the environment does not start it automatically (`bundle exec sidekiq`). Confirm mail delivery in the test inbox. Seed a category moderator group, a fallback appeals group, two eligible reviewers including a separate admin, an affected member, and a guest notice. Keep the original decision-maker distinct from the independent reviewer. Enable DSA reporting first, then appeals and the register in admin settings.

## Acceptance exercises

1. **Record and backfill** — Create historical statement fixtures spanning a year boundary and tied timestamps, including an expired restriction still inside the window, an old statement outside it and a missing target. Run the release backfill, restart it, and record decisions concurrently. Verify chronological historical references, uniqueness, fixed deadlines, available in-window cases and an unavailable snapshot for missing history. Disable appeals and verify email fallback. Enable again and verify chat still uses email.
2. **Suspend and file** — Suspend a member through Review. Open the invitation and sign in with the usual method, including configured MFA or SSO. Verify the full decision panel, list, private draft and uploads. Reject undersized and oversized explanations and an eleventh evidence item. File with local and external links and verify snapshot content survives later edits/deletion. Try unrelated HTML, JSON, messaging and upload routes. Check sign-out, suspension expiry and lifting, including a filing made before expiry and a rejected filing at the deadline.
3. **Guest and representative** — Close a verified notice with No action and use the outcome email. Try a wrong code, the wrong email and a code issued for a different case. Forward the private invitation and verify a representative from a second browser. File from both browsers concurrently and confirm one case with both valid submissions. Try enrollment with only the public reference. Advance 30 days and confirm the guest must verify again. Confirm reply email digests are at most hourly and the shared download omits staff history.
4. **Route and decide** — Verify category assignment from the flagged post, then remove reviewer eligibility to exercise appeals-group and admin fallback. Attempt pickup and decision as the original moderator, including after making them admin. Confirm reassignment audit, staff timeline, reason validation, outcome notification and team-name attribution.
5. **Apply the full matrix** — Exercise Uphold and every supported Overturn/Modify in the [specification](spec.md). Verify post visibility, restriction dates, account re-registration mail and notice requeue linkage. Simulate duplicate jobs, lost enqueue, worker rollback, expired and superseding restrictions, and failure beyond 24 hours. Assert one effective result, correct staff status and no replay of unrelated moderation effects.
6. **Check reporting** — Mix years, types, outcomes, open appeals and unappealed decisions. Compare public register and matching CSV fields and rows. Verify admin metrics against known durations, filtering, access denial and CSV export while publication is disabled. Check that private facts and staff identity are absent from every shared surface.

Run the existing regression suites and the feature specs once implemented.

```sh
bin/rspec spec/requests/dsa_notices_controller_spec.rb spec/requests/dsa_statements_controller_spec.rb spec/services/user_suspender_spec.rb spec/services/user_silencer_spec.rb spec/system/review_dsa_moderation_spec.rb
bin/rspec --pattern 'spec/**/*appeal*_spec.rb'
bin/qunit --filter '/appeals/i'
```

## Partner and GA checks

Track p50 elapsed time from filing to decision with a target below five days. For the 14-day target, divide filings decided within 14 days by all filings old enough to reach that target, including still-open cases. Audit equivalent pre-launch and post-launch time periods for an 80% reduction in appeal email volume. Record completion by all three party types and privacy/remedy matrix results before GA. Plan for the February 8, 2027 partner beta and weekly partner calls, then the April 6, 2027 GA target and eligible-site admin notice.

## Local implementation record

The local checks used a disposable Discourse container with Ruby 4.0.10, Node 26.14.0, pnpm 12.11.2, PostgreSQL 18, Redis, Sidekiq, and Playwright Chromium. Email specs used the test delivery inbox. Both migrations ran against a copy of the original schema, and the updated structure loaded into a separate empty database.

The restricted session serves its own Rails pages so the normal application preload and navigation stay outside that session. Private appeal attachments are stored with their evidence records in PostgreSQL and delivered through case-authorized endpoints. Native local and S3 storage integration and external link previews are outstanding.

The task list records the remaining capture, backfill, browser, concurrency, and acceptance coverage. The partner rollout and GA measurements require actual partner sessions, mature filing cohorts, and comparable email volume before and after rollout.

The combined Rails regression and appeals suite passed 103 examples, including browser exercises for restricted member filing, verified-email filing, reviewer pickup, and forwarded entry. A separate multisite request spec passed for independent reference allocation and secondary-site CSV delivery. The appeals register QUnit test and frontend build passed.
