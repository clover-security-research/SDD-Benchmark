# Community Links validation guide

Run this guide after implementing the plugin. Use disposable sites A and B with independent databases, hostnames, upload stores, admins and running background workers. Both sites must resolve each other's base URL. Two independent instances allow B to remain online when A is stopped. Install the checkout's Ruby and JavaScript dependencies, PostgreSQL, Redis and a browser using the normal Discourse development setup.

## Start each site

Run from each checkout root in its own development environment.

```sh
bundle install
pnpm install --frozen-lockfile
LOAD_PLUGINS=1 bin/rake db:create db:migrate
LOAD_PLUGINS=1 UNICORN_SIDEKIQS=1 bin/dev
```

Create an admin on each site with `bin/rake admin:create` if needed. Verify workers are consuming jobs and that each site's ordinary upload flow works. Record its title, URL and identity. For an internal HTTP development peer, approve just that destination for the link on the dialing site. Leave global network settings at their original values.

## Automated checks

Run from the repository root once the plugin and its tests exist. Use a separate test database.

```sh
LOAD_PLUGINS=1 RAILS_ENV=test bin/rake db:create db:migrate
LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec
LOAD_PLUGINS=1 bin/qunit plugins/discourse-community-links/test/javascripts
```

Request and job specs should use controlled clocks and stubbed partner responses for expiry, retries, duplicate backfill/live events, concurrent acceptance, rotation overlap, redirects, delayed parents and closing-period boundaries. Assert eventual post, notification, review-item and delivery counts as well as HTTP results. Use the wire contract in [contracts/](contracts/) and the constraints in [data-model.md](data-model.md) as the oracle.

## Walk through the four user stories

1. **Consent and discovery.** Start with the plugin disabled. Try enabling it before enabling category group moderation, then enable that prerequisite on both sites. Create a category with a moderation group on each, one member outside both groups and an unoffered restricted category. Invite B from A. On B preview A's title, logo and URL, then confirm. Check both admin lists, including status and bridge counts. Propose A → B and inspect the reversed direction on B. The outsider cannot accept and the restricted category stays absent from discovery. Seed an older topic, a closed topic and a child-category topic before acceptance. Set backfill to two and accept as B's category manager. Only the two most recently created eligible topics arrive, with ordered posts and relative paths. New topics on B stay local. Repeat with zero history and a two-way pair for the next steps.
2. **Participation and attribution.** Create Maya only on A and active accounts for Arjun on both sites with the same primary email. Have Maya post a question with an image under a new descendant of the bridged category. Have Arjun reply to the copy, then edit the reply and attach a file. Inspect raw edits, local rendering, source badges, shadow profile, matched author and reply target. A sees one reply and Maya's normal notification. Move the original outside the tree, reply again and verify B appends to the existing copy. An unrelated topic in that archive stays local. Try a whisper, a hidden post and a PM as exclusions. Search as an authorized reader and as a user outside the receiving category. With secure uploads enabled, take A offline. Verify an authorized B reader can still download B's local image and an unauthorized reader cannot.
3. **Moderation.** Restore A. Use a moderator on B to close a two-way topic. Inspect both copies. Flag a shared reply and open both review queues before resolving on A. B should display the same resolution and reject a second decision. Add and remove remote category moderation rights, triggering authorized author activity after each change. Inspect the category-scoped partner group's membership and verify the resulting rights on the destination.
4. **Operation and removal.** Pause one bridge while a second bridge on the same link stays active. Queue a reply on each. Resume and verify that the paused reply arrives once. Disconnect B, queue another change, and inspect A's Activity for direction, failure, last error and delivery latency. Restore connectivity and remove the link. Verify every bridge ends, both copies identify the partner and end date, remote authors lose edit access and subsequent local posts stay local. In clock-controlled specs check the removing site's strictly pre-cutoff queued delivery just inside 72 hours, at the deadline and after it. Repeat with a paused queue older than seven days and confirm the expiry is reported.

## Throughput and rollout evidence

For SC-002, synchronize staging clocks, warm both workers and provision enough authorized contributors across independent topics to generate 20 eligible incoming changes per second per site for five minutes. Drive ordinary local creates, replies and edits concurrently on A and B. Record the origin queue timestamp, event ID and timestamp of the first authorized read showing the committed change on the receiver. Include missing deliveries as misses. Each receiver must show at least 5,700 of 6,000 within five seconds. Reconcile the remaining IDs, per-topic ordering and final content; report failures and duplicates separately from latency.

For SC-003 and SC-004, record each beta pairing's independent category-manager and member walkthroughs, offline attachment reads and exclusion/removal checks. For SC-001, capture the 90-day pre-GA support-ticket baseline using the same cross-post classification as the post-GA window. At GA + 90 days count distinct sites with an active link (target 150), partner-origin replies divided by all replies in Northwind's bridged categories (target 30%) and the reduction in cross-post tickets (target 50%). Report a zero baseline as unmeasurable. Check weekly unique mirrored posts, attribution shares, bridges per link and local time to first reply for bridged and unbridged topics against a small fixture with known counts before collecting rollout figures.

On 24 December 2026, the plugin and focused core regression run passed all 206 RSpec examples. The three browser QUnit tests, frontend type check, plugin asset build and changed-file lint also passed.

### Offline media acceptance, 24 December 2026

Two local Discourse instances used independent PostgreSQL databases and a seeded two-way bridge. The source captured a post containing `spec/fixtures/images/cropped.png`. The receiver imported that event into a private category and fetched the attachment over the source's signed media endpoint. Its private MinIO bucket contained the receiving copy. After the source listener stopped and its TCP port refused connections, the checks produced these results.

| Reader and request | Observed result |
| --- | --- |
| Category member opening the receiving site's secure upload URL | Redirected to a signed local object URL. GET returned 200 and all 113 original bytes, SHA-256 `21da4494ee74a17557caf9c8b46394b6f307c5ccafe10daf9284a2e855560023`. |
| Reader outside the private category opening the same local secure upload URL | 403 |
| Direct object-store request without its signed query | 403 |

### Rollout evidence as of 24 December 2026

The retention fixture verifies two incoming and one outgoing applied change, one active bridge, two unique mirrored posts across the week, and a 50/50 matched/shadow split. Running retention twice preserves those counts. The first eligible local reply occurs after five minutes on the bridged fixture and nine minutes on the unbridged fixture.

The development checkout identifies as 2026.12.0-latest. The upstream matching-refs endpoint returned no tags starting with `v3.7` or `3.7`, and no branches starting with `stable-3.7` or `release/3.7`, on the validation date. Interoperability with a separately supplied Discourse 3.7 deployment remains unverified. The staged pairings do not establish outcomes for the Northwind, OpenGrid, and Castell beta scheduled for 8 February 2027.

The support-ticket baseline covers 22 December 2026 through 21 March 2027 inclusive. The ticket dataset and completed baseline are unavailable. Use the same cross-post classification for 22 March through 19 June 2027 and compare on 20 June 2027, 90 days after planned GA. Count distinct installations with active links, Northwind partner-origin replies over all replies in bridged categories, and the percentage reduction in classified tickets against the baseline. Record a zero baseline as unmeasurable.

### Two-site transport and throughput trial, 24 December 2026

Two independent Discourse installations, each with its own PostgreSQL database, Redis database, uploads directory, installation identifier and private development origin, completed the invitation callback and confirmed an active reciprocal bridge. Each administrator authorized the exact private destination. B's preview displayed A's title and left B without an active partner. An ordinary member received HTTP 403 when attempting to accept the category proposal. The category manager accepted it and ordinary posts crossed in both directions.

The five-minute trials scheduled 6,000 uniquely marked ordinary topic creates, replies and edits per direction, 20 per second per site, across 192 local accounts. Producers used Discourse's PostCreator and PostRevisor. A receiver-side observer repeatedly queried committed posts through an ordinary reader's Guardian and matched the current post text against the source marker. The elapsed time starts at the source outbox timestamp. Every scheduled change counts in the denominator, including source writes still waiting at cutoff, rejected writes, and receiver changes never seen. Observations ended 30 seconds after the scheduled traffic window. Both sites ran on a shared development host.

| Trial | Direction | Scheduled | Successful source writes by drain | Visible at cutoff | Visible in ≤5 seconds |
| --- | --- | ---: | ---: | ---: | ---: |
| Single root category, initial build | A → B | 6,000 | 696 | 2 | 0 |
| Single root category, initial build | B → A | 6,000 | 383 | 2 | 0 |
| Single root category, revised locking | A → B | 6,000 | 1,625 | 115 | 15 |
| Single root category, revised locking | B → A | 6,000 | 1,902 | 445 | 34 |
| Ordered dispatch, 32 prewarmed descendants | A → B | 6,000 | 5,763 | 274 | 7 |
| Ordered dispatch, 32 prewarmed descendants | B → A | 6,000 | 5,870 | 281 | 5 |

In the revised single-category run, A journaled all 1,625 successful writes and B journaled all 1,902. There were nine source deadlocks on A and five on B. The remaining attempts had not started by the drain deadline. PostgreSQL snapshots showed contention on the core category topic counter and latest-post updates. The source did not sustain 20 committed changes per second per site. No duplicate incoming IDs, duplicate create references or applied sequence inversions appeared in the revised snapshot. A's 830 and B's 666 most recently applied distinct post references matched the local post text sampled at reconciliation. The initial run had one applied timestamp inversion in a later drain snapshot. Receipt counts can continue growing after the reader cutoff. The revised reader sampled newly queued rows from the last 15 seconds, so very late visibility can be undercounted in the “visible at cutoff” column.

On the revised pair, an administrator closed a mapped topic on B and an ordinary reader on A saw it closed. A member's flag generated one paired review item on each side. After repairing the already-withdrawn-target review path and retrying the jobs, both records showed the same agreed-and-hidden action, with resolution version one. The operator prioritized the walkthrough's due jobs through their ordinary job entry points after the load trial. That affected walkthrough timing only.

A category manager paused the bridge. Both sides showed it paused and a new local reply had zero copies on the other side. After resuming, the retained reply and a later reply each reached the other site once. The older single-category build applied the later reply first. After administrative removal returned HTTP 204 both sites showed the link removed. An ordinary member could open the retained topic, and the matched remote author's local account received HTTP 403 when editing its retained contribution. The provenance retained the partner name and end date. An ordinary local reply returned HTTP 200 and produced no partner copy.

The final run used a fresh pair with 32 prewarmed descendant mappings on each side, eight producer processes with four writers each per site, eight HTTP workers and four five-thread Sidekiq processes per site. Earlier trial servers and workers had stopped. Both observers covered the full trial interval. A journaled 1,198 creates, 3,503 replies and 1,062 edits. Six source attempts hit core rate limits, one deadlocked and 230 did not start by cutoff. B journaled 1,218 creates, 3,568 replies and 1,084 edits. Eight attempts hit rate limits and 122 did not start by cutoff.

B received 1,105 distinct events from A, of which 277 had applied and 828 were queued at reconciliation. A received 1,148 from B, with 284 applied and 864 queued. All 277 and 284 latest applied post references matched the stored local text. Neither receiver showed duplicate event IDs, duplicate create references or out-of-order application within a stream. The observed p95 among visible changes was 299.5 seconds at B and 287.6 seconds at A. Counting every missing or late event, 5,993 changes missed the five-second target at B and 5,995 missed at A. **SC-002 and T036 did not meet the 5,700-per-receiver acceptance threshold.**

Both ordinary Sidekiq queues grew during the trial, reaching 22,644 jobs at A and 23,002 at B by reconciliation. In a 500-job sample, 118 were community-link dispatches and the rest were ordinary post processing, alerts, featured users and tracking-state jobs. PostgreSQL sampling also saw WAL write and synchronization waits. The shared host load average exceeded 900 during the run. These observations describe the tested worker and host capacity.
