# Community Links validation guide

Run after implementation in two isolated development installations A and B with separate databases, Redis namespaces, upload stores, stable HTTPS addresses, synchronized clocks, encryption keys and running Sidekiq workers. Use the repository Ruby and pnpm versions, PostgreSQL and Redis. In each checkout run

```bash
bundle install
pnpm install --frozen-lockfile
bin/rails db:prepare
bin/rails admin:create
bin/dev
```

In a separate shell run the automated checks with test services available.

```bash
RAILS_ENV=test bin/rails db:prepare
LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec
bin/qunit plugins/discourse-community-links/test/javascripts
bin/lint --fix plugins/discourse-community-links
```

Use the [contract](contracts/community-links.md) for expected responses and [model](data-model.md) for reconciliation. Use frozen time and stubbed peer responses in automated tests for long waits and boundary cases.

1. Verify disabled defaults and prerequisite prompt. Enable category group moderation and Community links. Exchange a code privately, preview, confirm and verify both active. Test retry after preview failure, self, incompatible, reused, seven-day expired and over-limit invitations. Verify manifest refresh after one day.
2. Create managers and ordinary members, 35 eligible topics including closed and nested topics, plus excluded posts. Propose A send-only, verify B receive-only. Check ordinary member denial and no transfer before acceptance. Expect exactly the latest 30 eligible topics with complete eligible threads. Repeat with independent roots for reverse and two-way, including zero backfill. Reject overlap.
3. Start a new child discussion. Reply from a matching active account and an unmatched partner. Verify provenance, reply links, one notification, local cooking and shared ordering after concurrent replies. Change primary email and moderator status, verify rematching and grant withdrawal. Move outside, edit, reply and return. Confirm unrelated topics stay local and restricted content stays absent from unauthorized lists, search, digests, notifications and direct views.
4. Attach and replace protected media. Disconnect the source and check authorized access and anonymous denial. Simulate oversize, timeout, fourth redirect and undeclared host. Expect original reference and recorded failure. Verify approved private hosts work only for that link.
5. Race opposing flag outcomes and verify a single decision. Exercise close, pin, unlist, archive, move, delete and reversals. Replay duplicates, wrong-direction and unrelated IDs. Expect no extra effects. Delay parent delivery through retry exhaustion and inspect failure.
6. Pause one bridge, keep another active, resume and verify ordered catch-up once. Advance beyond seven days and verify expiry reporting. Disable and verify suspension. Rotate and test previous key immediately before and at 24 hours. Remove one bridge without grace. Unlink with outstanding commitments, verify outgoing cancellation, dated banners, revoked access, acceptance once at 71 hours and rejection at 72 hours or for post-cutoff work.
7. Compare staff history and Activity with a known attempt ledger including failures and retries. Check median latency, daily directional totals, attribution and 30-day cleanup. Drive 20 live text changes/s/site for ten minutes using authenticated test clients. Correlate source commit with authorized reader visibility, require p95 ≤5 seconds and compare ordered IDs after drain across all directions. Count missing events as failures.
8. For 8 February 2027 beta, have Northwind, OpenGrid and Castell managers independently connect categories, converse, identify provenance and resolve a flag. At 90 days after planned 22 March GA compare aggregate active sites (≥150), Northwind opposite-site reply fraction (≥30%) and cross-post tickets against preceding 90 days (≥50% reduction). Use opt-in site aggregates and support records, report missing coverage separately.
