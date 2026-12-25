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
