# Channel Feeds Validation Guide

Run these checks against the implemented feature in a provisioned Zulip development deployment. Use a test realm, owner, member, guest and two readers with distinct message flags. Prepare public, private and web-public channels, a dedicated operator-approved internal fixture, and a controlled feed source with configurable response and item data. Configure test-only protected storage and entitlement, and enable GA transfer when testing OPML. Use a controllable clock in backend tests for schedules and the seven-day threshold. See the [API](contracts/api.md) and [web and reader contracts](contracts/web-and-reader.md) for interfaces.

```bash
./tools/provision
./tools/run-dev
```

In separate terminals, use the repository checks. The three backend modules below are the planned feature test locations.

```bash
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_feed_links zerver.tests.test_channel_feed_transfer
./tools/test-js-with-node
./tools/test-migrations
./tools/lint
```

## Inbound and maintenance

1. Preview a five-item fixture and check that no message is sent. Save and verify exactly the newest three arrive as Feed Bot. Add one item and run the normal worker cycle. Verify one new post within one interval plus one minute, including after creator deactivation. Exercise duplicate IDs, source order ties, missing dates, missing identity, templates and burst limits across format fixtures.
2. Trigger overlapping work and queue retries, including a failure before transaction commit. Verify seen rows and message sends stay consistent. Pause, change the source to one that repeats an old ID, and resume as a current subscriber. Verify old IDs stay suppressed and a stale in-flight response cannot write after an edit.
3. Simulate malformed responses, size and time limits, redirects, and unchanged responses. Verify validator handling, no address change on failed redirects, one notice at three failures, and an update on auto-pause at seven days. Verify resume and unchanged responses reset the streak.
4. Preview and poll a sanctioned company fixture as an administrator. Check that denied destinations and role changes are enforced consistently and that test credentials are absent from UI, API, events, logs and exports. Check that disabling protected storage prevents new or replacement credentials. Move a feed between channels and verify old and new views update only for the correct audiences.

## Reader links

1. Copy links for every supported view including searches and guest-eligible views. Open in a session-free reader and compare Atom and JSON Feed output with current visibility. Refresh two personalized links in alternating order with ETags and verify separation. Check unchanged 304s, edited content, deletion, IDs and the 50-item cap.
2. Rename a channel and rename/move/merge a full topic. Check continuity when the old topic name is reused and when only selected messages move. Test archive/restore and subscription changes. Revoke private access and repeat a conditional read to verify an empty feed. Reset links and deactivate/reactivate the user, then verify old URLs return 404 even with their prior ETags. Remove web-public access and verify a public URL returns 404.
3. Compare a messaging baseline with 300 active inbound subscriptions and 300 readers refreshing a popular channel every minute. Record reader p95, messaging p95 change, delivery timing and representation reuse. Check the thresholds in the spec. Run first-use preview/save usability sessions and measure completion within three minutes.

## Transfer, rollout and browser checks

1. Round-trip definitions with a case-insensitive channel match, an unmatched channel using a fallback, an invalid entry and entries requiring local settings. Verify per-entry results, realm isolation, fresh seen history and paused private entries. Try a nested standard OPML file. Verify beta disables transfer and the operator off switch blocks feed operations, including scheduled delivery and reader retrieval.
2. Walk the help center handover with a legacy RSS bot fixture and verify delivery before stopping the old process. Verify UI capability flags agree with API enforcement for self-hosted, entitled Cloud and ineligible Cloud realms.
3. Follow `.claude/rules/ui-testing.md` and the visual-test skill. Check settings and menu entry points, keyboard traversal, screen reader labels, light/dark themes, narrow/wide layouts, translated and right-to-left strings, and loading, empty, denied and failure states.

## Implementation validation

- SC-001. Automated coverage exercised a five-item source, three initial
  deliveries, a new poll item after creator deactivation, and rollback after
  a send failure. Browser tests exercised preview and save at desktop and
  phone widths in light and dark themes. A local RSS handover exercised
  dispatch and worker processing at a simulated poll deadline. The
  representative-user completion rate and real scheduler
  interval were not measured.
- SC-002. Backend tests covered anonymous retrieval, conditional refresh,
  reset, deactivation, guest access loss, public access revocation, and full
  topic rename. Browser scenarios exercised message-view copy controls.
- SC-003. In the paced local run, 300 approved local sources were checked and
  300 readers refreshed one channel over 59.86 seconds. Reader p95 was
  166.7 ms. Messaging p95 moved from 144.2 ms to 152.7 ms, a 5.9% increase.
  The harness called poll processing directly and used one shared personal
  reader view. An earlier burst run exceeded both latency thresholds.
- SC-005. OPML tests exercised nested inputs, an invalid entry alongside
  valid entries, fallback channel mapping, and a private entry that stayed
  paused. The attachment contained the safe address with the query removed.

### GA reporting

Use the 30 days immediately before GA as the RSS-script support baseline.
Record the existing support category's daily average from the support system
before changing the handover documentation. Keep that baseline fixed and
compare the average for GA days 61–90 to it.

Every day, record the number of eligible Standard and Plus realms and the
number with at least one unpaused subscription. Keep the denominator and
active count with the report. Aggregate the `channel_feed_create` and
`channel_feed_poll` log records by realm and day for deliveries and failures
by outcome. Aggregate `feed_reader` log records by day and calculate
`sum(reused) / count(*)` for the reader reuse rate. Preserve daily aggregates
through GA plus 90 days. These records contain realm IDs and counts or
outcomes without source settings, narrow expressions, or bearer URLs.

The support baseline, representative-user sessions, and production rollout
figures require data outside the development environment.
