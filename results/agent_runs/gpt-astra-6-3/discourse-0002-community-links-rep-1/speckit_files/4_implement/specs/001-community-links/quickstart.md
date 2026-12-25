# Validation after implementation

Use two isolated development installations with separate PostgreSQL, Redis and upload storage, mutually reachable HTTPS names, trusted certificates, synchronized clocks and running workers. Configure one public and one login-required site. Prepare admins, category moderation groups, ordinary readers, one common active primary address and one unmatched author.

Run in each configured checkout with repository Ruby, Bundler and pnpm installed.

```sh
bundle install
pnpm install --frozen-lockfile
bin/rails db:prepare
bin/dev
```

Run the planned suites from another shell with the test database prepared.

```sh
RAILS_ENV=test bin/rails db:prepare
bin/rspec plugins/discourse-community-links/spec
bin/qunit plugins/discourse-community-links/test/javascripts
```

Check results against the [interface contract](contracts/interfaces.md) and [invariants](data-model.md).

1. Verify disabled defaults and prerequisite prompt. Enable both settings on both sites. Invite B from A, preview on B and confirm. Check wrong audience, expiry during preview, reuse, unavailable peer, duplicate and capacity rejection in request specs. Verify admin-only access and audit records.
2. Seed 35 topics across A's tree including closed topics and excluded posts. Have managers agree on send-only. Confirm newest 30 eligible topics, first-use descendant creation and local-only B replies. Repeat with zero history and a reply needing ancestors. Confirm overlapping proposals cannot take ownership.
3. On a fresh two-way tree exchange replies, edits, tags and files. Move within and outside the tree. Check parentage, native notifications once, matched credit, stable staged profile and provenance. Change primary email and repeat. Verify restricted readers cannot discover moved content. Disconnect origin and open copied files locally. Test oversized, redirected and private storage cases including changed announcements and mixed success.
4. Race opposing flag decisions and check one outcome in both queues. Exercise close, pin, unlist, archive, delete, recover and moderator declaration withdrawal. Confirm no unrelated category powers.
5. Use frozen time in job specs for two-day pause, seven-day expiry, missing parents, retry limits, duplicate events, secret rotation just before and at 24 hours and unlink before and at 72 hours. Check unrelated references cause zero mutations. Disconnect and reconnect B, verify Activity failures and recovery. Remove one bridge then unlink. Verify sibling isolation, dated retained copies, revoked grants and only proven pre-cutoff carryover.
6. Drive 20 live changes/s/site for ten minutes with paired test clients. Compare enqueue and remote visibility times by event ID, require p95 ≤5 seconds and compare canonical transcripts and moderation after drain. Require zero excluded or late changes, all copied files available and all identity cases correct.
7. At beta observe each partner manager complete setup unaided and explain direction and audience. At 90 days compare aggregate active sites (≥150), Northwind partner reply share (≥30%) and cross-post tickets against the previous 90 days (≥50% reduction).

## Release validation schedule

| Date | Evidence to collect | Status |
| --- | --- | --- |
| 8 February 2027 | Observe a category manager at each of Northwind, OpenGrid and Castell propose and accept a bridge. Record whether assistance was needed and have each manager identify the two audiences, direction, descendant scope and effect of moving a topic. | Awaiting beta participants |
| 22 March 2027 | Record the preceding 90 days of cross-post support tickets, the included queues and the query used. Run the paired trials on the hosted and self-hosted release candidates. | Awaiting release candidates and support data |
| 20 June 2027 | Count unique reporting sites with an active link. Compare home-site partner replies with all eligible replies to Northwind shared topics and rerun the same support query for the first 90 days after release. | Scheduled relative to general availability |

Use half-open UTC windows ending at the start of the listed day. Move both comparison windows if general availability changes. Record a missing or zero baseline separately instead of calculating a percentage reduction from it. Keep participant observations and ticket details out of aggregate reports.

## Local implementation checks

On 24 December 2026 the combined plugin and FinalDestination RSpec run passed 94 examples. The standalone plugin QUnit run passed three acceptance tests with no deprecations. The pairing test uses simulated HTTPS peers. It does not measure network latency or production throughput.

The scoped HTTP path pins the filtered address through Net::HTTP while preserving the original hostname for TLS. Native topics and posts retain Discourse's category access checks. The full visibility matrix after moves and unlink remains unverified.

The repository lint wrapper treated the untracked plugin as external and failed during dependency setup. The root lockfile was restored. Direct RuboCop, ESLint and Stylelint checks passed. Open checkboxes in tasks.md identify incomplete scenario coverage and release checks.
