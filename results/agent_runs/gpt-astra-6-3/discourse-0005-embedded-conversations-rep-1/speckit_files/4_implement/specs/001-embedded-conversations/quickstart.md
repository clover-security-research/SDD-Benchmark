# Validation guide

Run after implementation in a development checkout with repository Ruby, Bundler, Node, pnpm, PostgreSQL and Redis. Use disposable data, two separate trusted HTTPS origins for publisher and forum, a test mail inbox and a browser blocking third-party cookies. Start web and worker processes.

```sh
bundle install
pnpm install --frozen-lockfile
bin/rake db:migrate
RAILS_ENV=test bin/rake db:migrate
bin/ember-cli -u
```

In another terminal run the proposed focused suites and existing regression coverage.

```sh
bin/rspec spec/models/topic_embed_spec.rb spec/requests/embedded_conversations_spec.rb spec/services/embedded_conversations spec/jobs/regular/embedded_conversations_spec.rb spec/system/embedded_conversations_spec.rb
bin/qunit --filter "/Embedding|Embedded Conversations/i"
```

## Acceptance run

1. Configure two publisher paths in one category plus an unrelated topic. Verify legacy embeds with the switch off. Enable as admin, try 169 hours, 4 minutes and trust 5, and expect rejection. Assign one ordinary team to Culture. As Tom use [editor controls](contracts/editor.md) to set sign-in, generate a key and enable comments. Verify one-time display and audit entries.
2. Implement the [publisher handshake](contracts/publisher.md) on the test page. Use a linked Ana, a new verified reader and a visitor. Check immediate Markdown, edit/delete limits, pending review, dialog and fallback. Race two first visits and check one account. Change avatar and email and verify stable mapping. Confirm existing email ownership separately. Test new-tab continuation with empty, matching and conflicting forum sessions.
3. Alternate visitor and subscriber on a restricted 40-reply article. Grant read without reply. Verify embed-only posting, then revoke while composing. Expect denial and count-only refresh. Restore access, close topic and retest. Exercise expired, future, malformed, wrong signature and mismatched article assertions. Rotate twice and advance one hour. Only newest key works for new sessions, established sessions retain original expiry.
4. Resolve a Culture flag, hide/delete a reply and exercise close, pin and unlist. Verify both histories and unchanged independent staff access. Attempt the other desk and unrelated topic. Change destination, confirm only new articles move, remove Tom and retry direct requests. Repeat with shared group, reassignment and detached article.
5. Serve each supported feed with approved internal images. Check denial before operator approval and for an unapproved redirect. With approval verify creation within 15 minutes without visits and revised opener with replies preserved. Try 101 new entries then remove the overflow from the source and verify it imports next check. Check duplicate, malformed, oversized and transient responses against [feed rules](contracts/editor.md).
6. Seed three in-range Culture replies by one user, one elsewhere, hidden/deleted replies and boundary dates. Verify one public CSV row with count three and correct latest time, dashboard unique counts and empty-host results against [data model](data-model.md). Inspect diagnostics, logs and team responses for private fields. Disable globally and delete a test host. Verify legacy behavior and revoked access.

## Release evidence

Replay equivalent forum traffic with and without 40,000 mixed embed views/minute. Measure browser request-to-render p95 below 300 ms and forum p95 regression ≤5%. Include cold loads and permission changes. Check query counts and worker backlog. Require zero cross-viewer disclosures and all established blocked-cookie journeys passing.

Have each of four partners complete setup, moderation and reporting independently. Over 30 days divide distinct eligible signed-in viewers who published by distinct eligible signed-in viewers, targeting ≥8%. Track historic click-through users separately. Compare embedding support ticket totals in the two full quarters before and after GA, targeting ≥50% reduction.

### Discovery operator setup

Set `DISCOURSE_EMBED_NETWORKS` on web and worker processes to a JSON object keyed by multisite database, host record ID, and exact lowercase DNS name plus port. For example, `{"default":{"42":{"news.internal:443":["10.8.0.0/24"]}}}` authorizes only that endpoint and subnet for host 42 when intranet mode is enabled. Add each required feed, redirect, article and image destination separately. Keep TLS verification enabled and install the issuing CA on workers. Site IP block rules still take precedence. With no configuration only public destinations on standard ports are eligible.

## Implementation verification — 23 December 2026

The local run used Ruby 4.0.1, PostgreSQL 16, Redis 7, Chromium and Rails test mail delivery. The primary and multisite test databases were prepared locally. Jobs ran in test workers or inline. A temporary certificate trusted only by the smoke-test client covered two local HTTPS listeners for the publisher script and forum comments API. The browser test uses an intercepted HTTPS publisher and the Rails loopback test server with Chromium third-party cookies restricted. The initial iframe needs the forum CSP nonce. The browser exercises the publisher callback, posting and first-party continuation.

Before enabling the feature, the existing comment route resolves URL variants and aliases, renders the embed layout with the publisher class and caches successful output for one minute. Legacy status has a two-second shared cache. The feature uses a separate private response and preserves the legacy renderer for unconfigured hosts. Regression coverage includes configured paths, aliases, styles, retrieval and image processing.

A clean migration and schema comparison passed with the repository's disposable Postgres tasks adapted to the local binary location and C.UTF-8 locale. The publisher examples were executed with a common synthetic identity and key. All three yielded equivalent claims, 900-second lifetimes and verified HS256 signatures. The public list query regression compares one and five replies, allowing at most one extra statement. No shared personalized response cache is used.

### Release tracking

The following entries require partner or production observations. Local tests are recorded separately and do not count as partner sign-off. Use aggregate counts only.

| Phase | Criterion | Evidence to record | Status |
| --- | --- | --- | --- |
| Beta | SC-004, SC-005, SC-006, SC-007 | Partner 1 independent setup, moderation, export, feed delay, privacy and blocked-cookie continuation | Awaiting partner |
| Beta | SC-004, SC-005, SC-006, SC-007 | Partner 2, same journey | Awaiting partner |
| Beta | SC-004, SC-005, SC-006, SC-007 | Partner 3, same journey | Awaiting partner |
| Beta | SC-004, SC-005, SC-006, SC-007 | Partner 4, same journey | Awaiting partner |
| GA | SC-003, SC-005 | Representative traffic mix, matched forum baseline, render p95, disclosure checks | Requires release environment |
| GA + 30 days | SC-001 | Eligible distinct viewers who published divided by all eligible distinct viewers, with historical click-through reported separately | Window has not elapsed |
| Two full quarters after GA | SC-002 | Compare embedding support totals with the two preceding full quarters | Window has not elapsed |

The one-time announcement uses the planned GA date of 29 March 2027 UTC. If release timing changes, review the scheduled announcement before deployment.

### Local load evidence, 23 December 2026

**Performance gate failed.** On a disposable Rails test site with PostgreSQL and Redis, the driver scheduled 40,000 comments API reads over 60 seconds, split equally between visitor and linked sessions on public and restricted articles with one reply each. Each run scheduled 600 requests to `/latest.json` over 60 seconds before load and repeated that schedule under load. Timings include client queueing. Chromium separately measured public frame navigation through the first visible comment. API requests represent offered load, not completed browser views.

| Local run | Time to complete 40,000 reads | API p95 | Forum p95 before / during | Visible comment p95 |
| --- | --- | --- | --- | --- |
| 14 workers, one thread each | 270.9 s | 196,329 ms | 1,091 / 196,006 ms | 10,903 ms (60 samples) |
| 36 workers, two threads each | 469.5 s | 392,478 ms | 39.8 / 7,923 ms | 8,720 ms (32 completed samples) |

The first run shared a 120-connection client pool and overlapped other local work, making its baseline unreliable. The second used 480 warmup reads and separate pools of 60 embed and six forum connections. Its browser series stopped after a seven-second visibility timeout, so the reported percentile excludes that timeout and is incomplete. Neither run sustained the requested rate, met the 300 ms display target or stayed within 5% forum regression.

Both runs recorded zero HTTP or transport errors and zero observed disclosure mismatches. Checks covered the private reply marker, visitor username absence and the count-only teaser response shape. After the second run drained, changing the public reply's hidden flag and reading the API took 35 ms to hide and 29 ms to restore, including the database write. This single idle check leaves the 60-second public lag target under load unverified. Repeat on representative infrastructure before GA with continuous moderation probes and full browser sampling.
