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

## Local implementation checks, 25 December 2026

The current checkout was exercised with Ruby 4.0.1, Rails 8.1, PostgreSQL 15.18 with vector, Redis 7.0.15, Node 22.22 and Chromium 156. Use the frozen workspace install at repository root. For a newly created test database, load the repository structure, prepare plugin migrations with LOAD_PLUGINS=1 and seed the automatic groups before running specs. The test database must be isolated. The local browser runner used `bin/qunit --standalone plugins/discourse-community-links/test/javascripts`. A temporary Git index and tree verified bundled discovery because the repository script reads HEAD. No commit is needed for this check.

### Retention experiment

A separate local PostgreSQL 19 instance held 51,840,000 synthetic delivery rows at the equivalent of 20 events per second for 30 days. The unlogged test relation used bigint IDs, UUID event, generation and topic references, a 64-byte digest, timestamps, null completed payloads, ten changes per topic and 1,000 due live rows. It included the primary key, event and stream uniqueness, partial lane/due index and queue and application time indexes. Total relation size was 24,710,217,728 bytes (23.0 GiB). Allow additional capacity for attempts, inbox/outbox duplication, commitments, stream heads, pending encrypted payloads, the pending bridge index, WAL, backups and bloat.

Single-client EXPLAIN ANALYZE observations after ANALYZE follow. Times are execution times from one local run.

| Operation | Plan | Milliseconds |
| --- | --- | ---: |
| First 1,000 due live rows ordered by due time | Limit over partial lane and due time index scan | 0.916 |
| Claim one delivery by ID for update | LockRows over primary key index scan | 0.126 |
| Stream head for update among 5,184,000 streams | LockRows over unique link, flow and key index scan | 0.178 |
| Delete oldest 1,000 applied rows | Application time index scan with limit, hash aggregate, nested loop primary key deletes | 4.397 |

The synthetic prune cutoff was 29 days to leave a nonempty batch in the 30-day sample. The application uses 30 days. These observations exclude lock contention, actual network traffic, application work and reader visibility. They do not establish the latency target.

### Release evidence still needed

| Environment | Result | Gate |
| --- | --- | --- |
| Local checkout | Migrations, browser and automated checks run locally | Repeat the two-installation matrix above with real HTTPS and workers |
| Hosted 3.7 | Unverified, no hosted staging installation supplied | Verify plugin packaging, secrets, queues, restricted media and rollback |
| Self-hosted 3.7 | Unverified on the release branch | Check engine and frontend API compatibility, upgrade and disable rollback |
| End-to-end load | No reader p95 measured | Match 12,000 source event IDs per site to visible IDs, report gaps and order mismatches separately |

For the 8 February partner trial, give each manager a separate clean pair of categories and record consent, first reply, correct source identification and a single confirmed flag outcome. Record pending and failed steps and elapsed times without codes, fingerprints or message bodies. No partner session was run here. At the 90-day checkpoint compare consenting site aggregates and the two support-ticket windows described in step 8. Keep missing site-weeks and unavailable ticket data separate from zero counts. The beta, adoption and ticket targets remain future measurements.
