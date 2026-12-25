# Quickstart: Validating Channel Feeds

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/)

This guide shows how to run the feature end to end in a development environment and what each step should show. It
covers the spec's user stories in the order of their priority. It does not restate implementation details; see
[data-model.md](data-model.md) and the contracts for those.

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`). If the tool reports that provision is outdated,
  run it again; do not skip the check.
- A development server (`./tools/run-dev`), with the feature switch on: `CHANNEL_FEEDS_ENABLED = True` in the
  development settings (FR-045).
- The development encryption key for feed credentials in `zproject/dev-secrets.conf`:
  `channel_feeds_encryption_key` (32 random bytes, base64). Without it, feeds with authentication cannot be saved,
  which is itself a case to check (FR-029).
- Test feed sources. The test suite serves them locally; for manual runs, use:
  - a public RSS 2.0 file with at least five items;
  - an Atom 1.0 file and a JSON Feed 1.1 file with the same items;
  - an address that returns HTTP 500;
  - an address that returns a login page (HTML, 200);
  - an address reachable only from inside the development host's network (for US3).
- Two accounts in the test organization: an administrator, and a member who is subscribed to a test channel but is
  not the creator.

## Setup commands

```bash
./tools/provision
./tools/run-dev
```

Start the feed poller in a second terminal, the same loop used in production:

```bash
./manage.py deliver_channel_feeds
```

## Validation scenarios

### 1. Add a public feed (User Story 1, FR-001 to FR-007)

1. Sign in as the member. Open the channel menu for a test channel. **Expect**: "Add a feed" is offered (FR-007).
2. Enter the RSS 2.0 address. Choose a topic. Click **Preview**. **Expect**: the three newest items, rendered as the
   message body will look (FR-003).
3. Click **Save**. **Expect**: exactly three messages appear in the chosen topic, sent by "Feed Bot", and no more
   (FR-006, FR-013).
4. Publish a new item on the test source. Run one poll cycle. **Expect**: exactly one new message, with no repeats
   (SC-003).
5. Enter the HTTP 500 address and click **Preview**. **Expect**: the status and the first 2,000 characters of the
   body are shown, and the feed is not saved (FR-004, spec US1 scenario 3).
6. Log in as a guest, or open the channel menu as a user who is excluded from the setting. **Expect**: "Add a feed"
   is not offered (FR-007, US1 scenario 5).

### 2. Feed formats (FR-001, FR-010, FR-012)

- Preview the Atom and JSON Feed files. **Expect**: the same message format as the RSS items (US1 scenario 4).
- Use a feed whose items lack `guid`/`id`. **Expect**: items are identified by link, and items lacking both are
  identified by title and date. Saving and fetching again posts nothing new.
- Use a feed with an item summary containing `<script>` and a hidden element. **Expect**: the posted message has no
  script or hidden markup (FR-017).

### 3. Copy a feed link (User Story 2, FR-031 to FR-041)

1. Open the **@-mentions** view. Open the view menu and choose **Copy feed link**. **Expect**: a link of the form
   `https://<org>/feed/is/mentioned.atom?u=<id>&sig=<signature>` (FR-032).
2. Fetch the link with `curl` and no cookies. **Expect**: HTTP 200, an Atom feed with at most 50 entries, newest
   first (FR-037).
3. Change one character of `sig`. Fetch again. **Expect**: 404 with no message content (US2 scenario 4).
4. Open the same view with `.json` in place of `.atom`. **Expect**: a JSON Feed 1.1 document with the same items
   (FR-032).
5. Send the request again with `If-None-Match` set to the ETag from step 2. **Expect**: 304 (FR-041).
6. Open a channel view and a topic view and copy the links. Rename the channel, move the topic, and fetch the links
   again. **Expect**: the same links return the same messages (US2 scenarios 2 and 5).
7. Unsubscribe from the private test channel, then fetch its link. **Expect**: 200 with no messages from that
   channel (US2 scenario 3, FR-040).
8. In personal settings, click **Reset my feed links**. Fetch an earlier link. **Expect**: 404. Copy a new link:
   **Expect** 200 (US2 scenario 5).
9. Deactivate the test account and fetch one of its links. **Expect**: 404 (US2 scenario 6, FR-034).
10. Open a web-public channel and copy its link. **Expect**: the link has no `u` or `sig`, and it returns the
    messages without any cookie (FR-039, US2 scenario 7).
11. Edit a message in the test channel, then delete another. Fetch the feed. **Expect**: the edited text appears and
    the deleted message is gone (FR-038).
12. Fetch a link with an unknown extension, such as `.rss2`, or a narrow that is not a view. **Expect**: 404
    (FR-034, edge cases).

### 4. Company-network feeds (User Story 3, FR-023 to FR-026) — gated by REVIEW-1

Do not run this scenario on a shared server until the security review for REVIEW-1 is complete.

1. As a member, open the add-feed form. **Expect**: the company-network option is not shown (US3 scenario 3).
2. As an administrator, preview the intranet address **without** the option. **Expect**: the preview fails and the
   option "This feed is on our company network" is offered (US3 scenario 1).
3. Tick the option, preview, and save. **Expect**: the preview succeeds, and after one poll the items are posted
   (US3 scenario 2).
4. Check the feed list. **Expect**: a building icon beside the feed (US3 scenario 4, FR-026).

### 5. Maintain a feed as a channel member (User Story 4, FR-018 to FR-022)

1. As the member who did not create the feed, open **Channel settings → Feeds**. **Expect**: name, address host,
   topic, last fetch status and creator (FR-021).
2. Pause the feed. Run a poll cycle. **Expect**: nothing is fetched or posted (US4 scenario 2).
3. Change the address to a second test source. Resume. **Expect**: no item already posted is posted again; only new
   items from the new source appear (US4 scenario 3, SC-003).
4. Deactivate the creator. Run a poll cycle. **Expect**: the feed keeps posting and the creator is still shown
   (FR-016).
5. As a non-subscriber who is not the creator, try to pause the feed through the API. **Expect**: refused
   (US4 scenario 5).

### 6. Failure notices (User Story 5, FR-014, FR-015)

1. Save a feed for the HTTP 500 address. Run three poll cycles. **Expect**: one notice in the feed's topic showing
   the status and the first 500 characters of the body (FR-014, SC-008).
2. Run more cycles. **Expect**: no second notice for the same failure run (US5 scenario 2).
3. Simulate seven days of failures by moving the failure start time back in the development database. Run a cycle.
   **Expect**: the feed is paused with reason `failures` and the notice says so (FR-015).
4. Point the feed at a working source and resume. **Expect**: the failure count resets and items post normally
   (US5 scenario 4).

### 7. Export and import (User Story 6, FR-042 to FR-044)

1. As an owner, export the organization's feeds. **Expect**: valid OPML 2.0 with name, address, channel, topic,
   interval and authentication type for each entry (US6 scenario 1).
2. Search the export for each secret used in the test feeds. **Expect**: none is found (US6 scenario 2, SC-006).
3. Import the file into a second test organization that has one of the channel names, with a fallback channel.
   **Expect**: matched entries go to the named channel and the others to the fallback (US6 scenario 3).
4. Import an entry with basic authentication. **Expect**: it is created paused, with no secret, and listed in the
   summary (US6 scenario 4, FR-044).

### 8. Operator switch and analytics (FR-045, FR-050)

1. Set `CHANNEL_FEEDS_ENABLED = False` and restart. **Expect**: feed controls are hidden, the poller does nothing,
   and existing feed links return 404 (FR-045).
2. Turn the switch on. Open the operator analytics page. **Expect**: counts for feeds, items posted per day, fetch
   failures by cause, feed-link requests per day and cache hit rate.

## Automated checks

Run the lint and test commands for each commit, as listed in plan.md:

```bash
./tools/lint zerver/lib/channel_feeds zerver/views/channel_feeds.py zerver/views/feed_links.py
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_channel_feeds_fetch \
  zerver.tests.test_channel_feeds_parse_render zerver.tests.test_channel_feeds_credentials \
  zerver.tests.test_channel_feed_links zerver.tests.test_channel_feeds_opml
./tools/test-js-with-node
```

For the web app, use the `visual-test` skill for the add-feed dialog, the Feeds settings section, and the
"Copy feed link" menu item, at desktop and narrow widths, in light and dark themes (`.claude/rules/ui-testing.md`).

## Expected outcome

All scenarios in sections 1 to 8 pass, except section 4 which stays blocked until REVIEW-1 is resolved. Any failing
step is a defect in the feature, not in this guide, and should be recorded with the request and response.
