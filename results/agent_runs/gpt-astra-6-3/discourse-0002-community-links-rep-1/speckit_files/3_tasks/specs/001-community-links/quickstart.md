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
