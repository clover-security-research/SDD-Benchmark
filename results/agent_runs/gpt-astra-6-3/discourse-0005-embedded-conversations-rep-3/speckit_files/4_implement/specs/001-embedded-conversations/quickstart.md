# Validation guide

Run after implementation in an isolated Discourse development checkout with Ruby 4, bundled gems, pnpm dependencies, PostgreSQL, Redis, browser driver and working Sidekiq. Use two HTTPS publisher origins, test issuer keys independent of desk keys, a controlled gateway and synthetic users only.

```sh
bundle install
pnpm install --frozen-lockfile
bin/rake db:migrate
RAILS_ENV=test bin/rake db:migrate
bin/rspec spec/requests/embed_controller_spec.rb spec/requests/admin/embeddable_hosts_controller_spec.rb spec/models/embeddable_host_spec.rb spec/system/admin_embeddable_hosts_spec.rb
bin/rspec spec/services/embedded_conversations spec/requests/embedded_conversations spec/system/embedded_conversations_spec.rb
bin/qunit --filter "Embedded Conversations"
bin/ember-cli -u
```

The second RSpec group and QUnit filter target planned suites. Verify nonzero test counts. Run the development server with its worker enabled. Use [interfaces](contracts/interfaces.md) for payloads and [model](data-model.md) for expected counts.

1. Register Culture and News in one category. Snapshot legacy embeds, paths, styling and links. Enable globally, check defaults and reject lifetime 169, interval 4 and trust 5. Assign an ordinary Culture team. As Tom rotate the key, reload and verify no secret. Set a future category and check old topics stay put.
2. Block third-party cookies. Run each publisher example for existing ana_k and concurrent new-reader tabs. Verify one link and account, unchanged identity after email change and fallback after avatar failure. Submit once, edit, delete and test another author. Verify review holds, throttling, watched words, sanctions and expiry with draft retained. Test dialog, login URL and link fallback. Continue in a new tab, verify correct session and topic, ticket reuse denial and conflicting-account protection.
3. With controlled time test future, expired, tampered, incomplete, wrong-article and desk-only assertions. Expect visitor access. Rotate again and compare previous key at 59 and 60 minutes. Existing sessions last to expiry. Alternate subscriber and visitor on 40 restricted replies, revoke then restore membership. Check count-only denial including response bodies. Confirm read-only subscriber can reply only inside eligible embed.
4. Flag both hosts. Resolve, hide, delete, close, pin and unlist within Culture. Confirm history, closed composer and denial on News. Remove Tom while page remains open. Repeat with group deletion and verify independent staff access. Inspect logs for field names and absence of secrets.
5. Serve RSS, Atom and dated sitemap fixtures with duplicate URLs and 101 new articles. Race discovery with visits. Verify first 100 then remainder and one topic each. Revise content while preserving replies. Test approved private images, denied redirect and DNS changes, malformed, empty and oversized feeds. Verify safe status and recovery. Delete a host and disable globally with jobs queued. Confirm no further imports or feature actions and unchanged legacy behavior.
6. Seed two local comments and one elsewhere for one user across date boundaries. Check one CSV row with count two and latest local timestamp, exact header, no private fields. Check zero totals, null rate and header-only empty export. Verify staff audit.
7. In staging drive 40,000 views/minute for five minutes on one hot article with a constant-rate browser harness. Measure navigation to rendered comments and count projection builds across workers. Require p95 below 300 ms and at most one unchanged build per minute. Interleave restricted trials and require zero leaks, unrelated mutations or private export fields. Time healthy feed publication to topic creation across polling phases including intranet, require ≤15 minutes at defaults.
8. Observe all four desks independently completing setup and flag resolution and returning members posting and continuing. Measure 30-day conversion per data model against 8%. Compare tagged embedding support ticket totals in first full post-GA quarter to preceding full pre-launch quarter for ≥50% reduction. Keep historical clicker metrics separate.

## Release verification record — 23 December 2026

Local verification used PostgreSQL, Redis, inline jobs, HTTPS fixtures and Chromium.
The local database substituted a real-array domain for the unrelated halfvec
extension. Repeat on the production database image before rollout.

Steps 7 and 8 remain **unmeasured and blocking**. No staging endpoint, approved
intranet gateway, partner desks or production analytics were supplied. Local
functional tests cannot establish throughput, partner outcomes or support impact.
The following role assignments are proposed for release tracking.

| Owner | Window | Evidence required |
|---|---|---|
| Performance engineering | Before 15 February 2027 beta | Five minutes at 40,000 views/minute, p95 below 300 ms and at most one unchanged projection per minute across workers |
| Security and QA | Before beta and again before GA | Zero disclosures, unrelated mutations or private export fields in mixed-access trials |
| Ingestion team | Before beta and again before GA | Healthy public and approved intranet feeds visible within 15 minutes at defaults |
| Partner success | During beta, before 29 March 2027 GA target | All four desks independently complete setup and moderation, returning readers post and continue |
| Product analytics | After the first complete 30-day cohort | At least 8% conversion using the data model denominator, reported separately from historical clickers |
| Support operations | After the first full post-GA quarter | At least 50% fewer tagged tickets than the last full pre-launch quarter |

Release engineering should keep the feature disabled outside controlled trials
and leave DISCOURSE_EMBED_GA unset until the pre-release checks pass. Record
run dates, environment, measurements and evidence links here before sign-off.
