# Channel Feeds validation guide

Run after implementation in a disposable Zulip development environment.
Use a provisioned checkout, two test realms, an installation key, controlled
HTTP fixtures and a test proxy with a realm-specific approved internal route.
Enable the feature and run the scheduler and dedicated worker with the dev
stack. Use a controllable clock and mocked transport in backend tests.

```sh
./tools/provision
./manage.py migrate
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_feed_links
./tools/test-js-with-node
./tools/lint
./tools/run-dev
```

Check the [contract](contracts/channel-feeds.md)
and [state transitions](data-model.md) against the following scenarios.

1. Create an admin, member, second subscriber, unrelated user and guest.
   Prepare private and web-public channels. Preview five items from each
   supported format. Expect three previews and zero writes. Save in private,
   observe three posts, refresh unchanged, then add one item. Verify exactly
   four total posts. Exercise empty, short, duplicate, missing-ID and malicious
   markup fixtures. Verify UTC formatting, truncation and no notifications
   from embedded mentions.
2. Add 14 unseen items. Race workers and retry after a simulated commit and
   crash. Expect ten individual posts and one summary counting four, with no
   replay. Race queued work against pause, archive, edit, move and delete.
   Restore and resume without backlog duplication. Deactivate the creator
   and verify attribution and continuing delivery. Restrict creation and
   verify subscriber maintenance, denied outsider and old-audience removal.
3. Preview login HTML, timeouts, oversized compressed content, redirect chains
   and blocked destinations. Verify limits, conditional requests, permanent
   versus temporary URL behavior and safe excerpts. Check one notice at
   failure three, an edited notice after seven days and streak reset on 304.
   Test missing key, replacement, explicit removal and changed origin with
   synthetic markers. Inspect logs, events, exports and messages for leaks.
   Only admins can approve the internal fixture. Verify building label,
   denied cross-realm route and renewed approval after address changes.
4. Copy two users' mentions, starred, DM, group DM, guest search and topic
   links. Open without cookies using a reader. Switch suffix and verify the
   newest 50, stable IDs and HTML. Repeat with If-None-Match for 304.
   Edit and delete matches, rename and move a topic, revoke and restore
   visibility and archive then restore. Expect no stale restricted body or
   304 after loss. Reset all links, then test deactivation and reactivation.
   Old links, altered paths and incomplete signatures must return 404.
   Withdraw web-public access and confirm unsigned links immediately fail.
5. Exercise RSS help setup with incomplete configuration. At GA transfer
   OPML across realms with matching, missing and unnamed channels, protected
   sources, internal entries and malformed input. Verify fallback, paused
   repair and denied non-admin access. Disable the server switch with work
   queued and cache warm. Verify no management, delivery or reader access.
6. Test keyboard navigation, screen reader labels, narrow screens, themes
   and translated text. Record unaided add, repair or follow outcomes and
   ease of verification for ten partners. Require at least nine successes.

## Measurement

Replay identical conversation traffic with feeds off and on. Schedule 300
healthy sources together and refresh one popular view from 300 readers each
minute across multiple intervals. Compare conversation-open p95, due-to-post
lag and serialized cache hits divided by reader requests. Include cold and
warm runs. Apply [SC-03–06](spec.md) and investigate
any duplicate, secret leak or visibility mismatch before rollout.

Track per-realm unpaused counts, daily posts, failures by bounded cause,
reader requests and hits without URLs or personal labels. At GA plus 90 days
require at least 25% of Standard and Plus realms active and at least 70%
fewer zulip_rss support tickets in the first 90 GA days versus the prior 90.

## Implementation verification record

The disposable checkout was provisioned and migrated. The local test mix
included isolated public and private channels, a mocked enforcing proxy,
synthetic credentials, a loopback transport fixture and personal readers.
Chromium exercised the settings and add form at 375 and 1000 pixels,
including dark mode, keyboard activation, Escape and accessible control names.
Long simulated RTL labels produced no horizontal overflow at either width.
The help articles use the repository's tracked MDX extension.

Rollout remains blocked. No partners were available for SC-05. The local
replay described in docs/subsystems/channel-feeds.md exceeded the SC-04
conversation threshold in both matched rounds (29.72 ms baseline, 35.89 ms cold and 40.28 ms warm).
Repeat with
production-equivalent workers, controlled routes and concurrent readers.
A browser accessibility tree does not substitute for screen-reader testing.
