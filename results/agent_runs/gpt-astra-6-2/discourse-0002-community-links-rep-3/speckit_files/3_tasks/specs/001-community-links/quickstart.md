# Validate Community Links

Run this guide against the implemented plugin on two disposable Discourse installations, A and B. Give each its own database, Redis namespace, upload store, canonical URL, working TLS trust and running Sidekiq workers. Configure mail capture and independent test accounts. Use synchronized clocks for latency measurements and the test clock for expiry specs.

From the repository root on each installation, with PostgreSQL, Redis and the repository toolchain available:

```bash
bundle install
pnpm install --frozen-lockfile
bin/rails db:prepare
bin/ember-cli
```

Start the site's Rails server and Sidekiq worker with its usual development launcher if they are managed separately. After implementation, run the focused suites from the checkout:

```bash
bin/rspec plugins/discourse-community-links/spec
bin/qunit plugins/discourse-community-links/test/javascripts
```

## Two-site exercise

1. Start disabled. Enable Community Links as admin on both sites. Check the missing category moderation prompt, then enable category group moderation. Invite B from A and preview on B. Verify title, logo and base URL before confirming. Both lists become active with zero bridges. Verify a consumed code and a seven-day-old unused code cannot add a link. Rotate the key and exercise old-key requests immediately before and at 24 hours.
2. Create release roots on both sites, one visible only to a designated browsing identity. Compare its directory with anonymous discovery. Have the target root's manager accept a send-only proposal. Check a manager from another category cannot accept. Create children on both sides. Only A's eligible child topic crosses. Try overlapping roots. With backfill set to one, verify the newest eligible topic including a closed one and all its eligible posts. Repeat with zero.
3. Use a separate two-way pair. Seed a unique active primary-email match and an author unknown to B. Exchange topic, threaded replies, concurrent edits, tags and topic states. Check stable URLs, native stream order, local search and notifications, shadow card, matched-account badge and changed-email attribution. Move a tracked topic out and back, reply from both sides, and verify audience permissions locally. Seed a PM, whisper, hidden and small-action post and check neither backfill nor live jobs export them. Test an unrelated local reference in a service policy spec.
4. Flag a mirrored post, submit competing decisions and check both queues settle on one outcome. Grant then withdraw the sending author's category moderation status. Check local group membership, deletion/recovery and authenticated partner closure. Verify an unrelated category grants no authority.
5. Post an image and attachment, wait for local copies and take A offline. Authorized B readers can open both, unauthorized readers cannot open secured files. Test a private VPN/storage endpoint authorized only on that link. Exercise an unapproved redirect, a fourth redirect, timeout and streamed oversize file. Each failure leaves the original reference and records its reason. Bring A back, edit and verify re-hosting.
6. Pause one of two bridges. Confirm neither endpoint sends or applies its pending work while the other bridge continues. Resume and compare order. In job specs race backfill, duplicate delivery and live edits, restart a worker after commit and deliver a reply before its parent. Verify one copy per origin and terminal failure after ten missing-parent retries. Advance time through seven-day retention.
7. Unlink during a backlog. Check local outbound cancellation, both sites' history banners, local replies and withdrawn partner authority. At one second before the 72-hour cutoff deliver work queued one second before unlink. Only eligible inbound work applies. Repeat with queue time equal to removal, a previously paused bridge, and application exactly at cutoff. All are refused. Independently remove one bridge and check its permanent removal receipt stops retries.
8. Generate mixed successes and failures. Compare Activity by UTC day/direction with recorded delivery outcomes, median latency and staff actions. With warmed workers and both sites online, drive ordinary topic/reply writes at 20 deliveries/second/site for five minutes. Measure from local enqueue to visible partner post across all sent live text contributions, counting missing posts as misses. At least 95% must appear within five seconds. Compare active links, weekly original mirrored posts, attribution and first-reply cohorts to known fixture totals.

Record adoption and cross-site reply share at GA + 90 days, and compare support-ticket counts to the preceding 90-day baseline. Those product outcomes require production observations. Protocol boundaries and expected entity lifecycles are in the [interface contract](contracts/community-links.md) and [data model](data-model.md).
