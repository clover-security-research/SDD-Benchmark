# Validate Embedded Conversations

Run these scenarios after implementation in a disposable development and test site with PostgreSQL, Redis, the repository Ruby/pnpm dependencies, a job worker, a forum HTTPS origin and two distinct HTTPS publisher origins. Use real cross-site origins for cookie tests. Use synthetic users and operator-owned fixture servers for network tests.

## Start the site and run focused regression checks

From the repository root, use the normal development environment:

```sh
bundle install
pnpm install --frozen-lockfile
bin/rails db:prepare
bin/rails db:prepare RAILS_ENV=test
bin/rspec spec/requests/embed_controller_spec.rb spec/requests/admin/embeddable_hosts_controller_spec.rb spec/models/topic_embed_spec.rb spec/system/topic_embed_spec.rb
bin/qunit frontend/discourse/tests/unit/services/embed-auth-flow-test.js
bin/dev
```

Run the new reader, feed, team, report and browser suites alongside these existing regressions. Verify scheduled jobs are processing. Keep the master switch off initially. In Admin → Embedding create Culture and Members, with different hostnames; place an unrelated forum topic and one article from the other host alongside a Culture article. Create an ordinary desk group, an owner, member, outsider, existing linked reader, new verified reader and subscriber. Use a separate read-restricted category for the Members teaser test. Assign only Culture to the desk. Configure each publisher with its forum host ID and server-side key as described in [the interface contract](contracts/interfaces.md).

| Scenario | Procedure and expected result |
| --- | --- |
| Activation and identity | Verify both legacy embeds are read-only, switch on the feature, then enable commenting for the test hosts. With third-party cookies blocked, load each language example. Open an already linked reader, a visitor, and two simultaneous first joins. Expect the correct username/avatar/badges, publisher sign-in action, and exactly one new account/link. A matching existing email prompts for independent proof. Change the linked publisher email and verify the account is unchanged. Change avatar, then simulate a failed download and verify prior avatar persists. |
| Credential and continuation lifecycle | Try expired, future-issued, wrong-article/host, overlong and malformed sample assertions. Expect only the visitor result. Rotate the secret against a controlled clock: immediately accept the new key, accept a still-valid old assertion until the one-hour cutoff and retain an already-issued session until its original expiry. Open full discussion with approved consent and verify the first-party account and exact topic. A reused handoff fails. |
| Posting | In a read-only-for-members category grant read access but deny ordinary category replies and creation. Submit valid Markdown in the enabled embed. Check accepted content appears immediately in post order, and edit/delete it as author. Check the normal forum rules, low trust, watched word, rate-limit, closure, host deactivation, another author's comment and another topic. Denied submissions create no post. Content sent for review does not appear publicly. |
| Restricted content | Seed 40 visible replies plus hidden/deleted replies. Alternate subscriber, nonmember and visitor sessions on the same article, then revoke the subscriber's membership with their frame still open. Inspect raw body, headers, HTML and JSON as well as the screen. Unauthorized views return only the 40-comment teaser. A stale submission fails. Repeat after moving a warm public topic to the restricted category. |
| Team and moderation | As member open Embedding from the user menu and directly. Rotate key, configure sign-in/feed, change to an eligible category and verify only the next article lands there. Try an ineligible category, second host, admin-only assignment and direct review actions. Put a flag on each colocated topic. Only the Culture flag and permitted actions are available; exercise hide/delete, close/pin/unlist. Remove the member, then verify immediate denial; separately verify independent staff authority. Inspect staff logs and review history for actor, host, time and action, with no key or private field in desk responses. |
| Intranet feed | Set a five-minute poll interval for repeated tests and check the default separately at 15 minutes. Approve the fixture host/origins as operator and enable the host as editor. Exercise RSS, Atom and sitemap fixtures including 101 new entries, repeated polls, a 304 with pending work, an updated opener and a concurrent first visit. Expect at most 100 new imports per check, eventual drain, one topic per article and approved images. Check the newest eligible article appears within a default cycle with no backlog. |
| Failure and recovery | Serve an oversized feed, malformed XML, an HTTP error, an unavailable host and an unapproved redirect/image. Verify safe status, parsed count when available and bounded redacted text. Existing opener survives, and later success imports once. Repeat a private destination as a reader avatar and on a public host; neither receives intranet access. |
| Reporting | Have one reader comment twice on Culture and once elsewhere. Use a UTC period containing those replies; download CSV as editor. Expect one row, Culture count two and the later Culture time. Repeat across date boundaries and with hidden posts. Compare dashboard distinct readers and continuation percentage to known events, inspect exact CSV columns, and check the staff download record. |

## Performance and rollout evidence

Use staging with production-like DB/cache/workers and an HTTP load generator that exercises the iframe list/view, including the permission check. Mix public, restricted, linked and visitor traffic, and include simultaneous cold misses on one popular article. Sustain 40,000 views/minute, record p95 end-to-end render latency and count fragment builds per article, locale and variant. Hold presentation constant for the unchanged public article and require at most one full list render/minute across workers. Require p95 below 300 ms and zero restricted bodies or private member fields in unauthorized payloads.

At beta, have all four partners demonstrate posting, cookie-blocked continuation and independent desk moderation. In the first full 30 days measure distinct eligible signed-in readers who posted divided by distinct eligible signed-in viewers (target ≥8%). Report the historical 3.1% link-following cohort separately. Compare embedding ticket counts for the same sites against the preceding 30 days (target ≥50% reduction). On a GA test site verify the admin notice links to team assignment only when hosts exist.

## Local validation on 23 December 2026

The fixture used two articles with 40 replies, a subscriber, a nonmember, a dedicated PostgreSQL database and Redis instance, and eight Rails workers. The HTTP generator scheduled one view every 1.5 ms for 60 seconds. It used 128 clients with a bounded queue. The distribution was 60% public visitor, 10% public linked reader, 10% restricted visitor, 10% restricted nonmember and 10% restricted subscriber. For each unauthorized response it checked the exact top-level keys, the count of 40 and the presence of a teaser. The counter incremented inside the public fragment builder across workers. The browser suite separately measured functional rendering and first-party continuation with third-party cookies blocked.

The local environment did not sustain the target offered load. Successful-response p95 includes time from the scheduled arrival to the completed HTTP body. Requests exceeding generator capacity are recorded separately. End-to-end browser p95 at sustained target throughput still requires staging.

The final isolated run completed in 62.30 seconds. Of 40,000 scheduled arrivals, 9,384 returned HTTP 200, two had transport failures, and 30,614 exceeded the generator's bounded queue. Successful responses had a p95 of 3,119 ms from scheduled arrival. The two public fragment builds across all eight workers occurred 60.05 seconds apart. All 1,897 successful unauthorized views returned exactly the expected count and teaser. Across all successful responses the generator found zero payload mismatches. SC-03 remains unmet locally, and staging verification is outstanding.
