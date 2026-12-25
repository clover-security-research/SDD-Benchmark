# Quickstart: Validating Channel Feeds

How to show that the feature works from end to end. Interfaces are in [contracts/](./contracts/), fields in [data-model.md](./data-model.md).

## Setup

```bash
./tools/provision          # creates channel_feed_credentials_key in zproject/dev-secrets.conf
./tools/run-dev            # also runs fetch_channel_feeds
```

Serve a feed you can edit. In another terminal, in an empty directory containing `feed.xml` with five items:

```bash
python3 -m http.server 8099 --bind 0.0.0.0
```

The development server sends ordinary requests without Smokescreen, so `http://localhost:8099/feed.xml` works for an ordinary feed there. **Blocking of internal addresses for ordinary feeds therefore has to be checked on a production-style install** (scenario 4b).

## Automated checks

```bash
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_channel_feed_fetch \
    zerver.tests.test_channel_feed_opml zerver.tests.test_feed_links
./tools/test-backend zerver.tests.test_events zerver.tests.test_home zerver.tests.test_openapi \
    zerver.tests.test_import_export zerver.tests.test_audit_log zerver.tests.test_message_edit \
    zerver.tests.test_subs analytics
./tools/test-js-with-node
./tools/test-api
./tools/lint
```

Expected: all pass, with full line coverage for the new modules.

## Scenarios

Users are from the development database: Iago (administrator), Hamlet and Cordelia (members), Polonius (guest).

### 1. Add a feed (Story 1)

1. As Hamlet, open a channel's menu → **Add a feed**, enter the address, **Preview**. Three items are shown; the channel has no new messages.
2. **Save**. Within a few seconds, exactly three messages from Feed Bot appear, oldest first.
3. Add an item to `feed.xml`, and make the feed due: `ChannelFeed.objects.update(next_fetch_at=timezone_now())` in `./manage.py shell`. One message appears. Repeat without a change: none appears.
4. Add an item with the title `@**all** #**general** @*hamletcharacters*`. The text is visible, nobody is notified, and nothing is a link or mention.
5. Deactivate Hamlet, add an item. It is still posted, and Hamlet is shown as creator.
6. As Polonius, **Add a feed** is absent, and `POST /json/channel_feeds/preview` is refused.

### 2. Maintain a feed (Story 2)

1. As Cordelia, subscribed but not the creator, open **Channel settings → Feeds**, pause the feed, copy `feed.xml` to `new.xml` with different `guid`s and one newer item, change the address, and resume. Only the newer item is posted.
2. Repeat with a feed that has Basic authentication. The login is gone and must be entered again.
3. Limit posting in the channel to administrators. Cordelia sees the feed but can't change it.

### 3. Feed links (Story 3)

```bash
curl -si "<copied link>"                                   # 200, newest first
curl -si -H 'If-None-Match: "<etag>"' "<copied link>"      # 304
curl -si "<copied link, one character of sig changed>"     # 404
curl -si "http://zulip.zulipdev.com:9991/feed/channel/999999.atom?u=1&sig=x"   # identical 404
```

1. Rename the topic, move it to another readable channel, archive the channel. The link keeps showing the conversation.
2. Move the topic to a private channel the user isn't in. The next request, without waiting, has only the notice entry.
3. Compare two users' links for `is/mentioned`. Each shows only their own mentions.
4. Subscribe a user to a private channel with protected history. Their link has nothing from before they joined.
5. **Reset my feed links**. The old link gives the same 404.
6. Validate the output with an Atom validator, and open it in at least Outlook, Thunderbird and one hosted reader.

### 4. Company network (Story 4)

**4a. Development.** Set `CHANNEL_FEEDS_INTERNAL_DESTINATIONS = ["<another host's LAN range>"]` and `CHANNEL_FEEDS_INTERNAL_REALMS = ["zulip"]`.

- Iago can mark and preview a feed on that host; Hamlet is told to ask an administrator.
- With the server's own LAN address inside the permitted range, a marked feed pointing at it fails with "destination not permitted", and `tcpdump` shows no connection.
- Remove the range and make a marked feed due. It fails without connecting.

**4b. Production-style install.** An ordinary feed at a private address, at `127.0.0.1` and at `169.254.169.254` is refused, directly and through a redirect.

### 5. Failures (Story 5)

1. Remove `feed.xml` and make the feed due three times. One notice appears, with the status and no response text. A fourth failure adds nothing.
2. Set `failing_since` to eight days ago and make it due. The feed is paused and the same notice is updated.
3. Restore the file, resume, then break it again. A new notice appears after three failures.

### 6. Open links (Story 6)

Make a channel web-public, choose **Open link**, and fetch it with `curl`. Make the channel private. The next request gives 404. An open link to `is/starred` gives the same 404.

### 7. Export and import (Story 7)

Export feeds of each kind and search the file for the test passwords and private addresses: none are present. Import it into another realm. Feeds without secrets run, the others are listed as needing setup. Import it again: every feed is reported as skipped, with the reason `duplicate`.

## Checking for leaked secrets (SC-009)

Use distinctive values, such as `feedsecret-7c1e`, for the password and a private address token. Run scenarios 1–7, including failures, then expect no match from:

```bash
grep -r "feedsecret-7c1e" var/log/
./manage.py export --output /tmp/feed-export -r zulip && grep -r "feedsecret-7c1e" /tmp/feed-export
```

On a production-style install, repeat with `/var/log/zulip/` and `/var/log/nginx/`, including `smokescreen.log`, and search the nginx logs for a known `sig` value.

## Load (SC-013, SC-014)

With 500 feeds served by a local script, a tenth of which never respond, and 500 users polling one channel link every five minutes:

- the 95th percentile times for sending and loading messages change by less than 5% compared with the feature off;
- 99% of new items appear within the interval plus 2 minutes;
- `feed_link_requests:result:day` shows at least 90% `stored` or `not_modified`.

### Results on a development server (2026-12-25)

Measured with scripts kept outside the repository, on `tools/run-dev` in a 192-core container. This is not a production-style install, so SC-013 and SC-014 still need to be measured on one.

- **Setup**: 500 feeds on 500 different hosts, 50 of which never respond. All of them became due within 30 seconds instead of their 5-minute interval, so the load was ten times that of the scenario.
- **New items (SC-005)**: 441 of the 450 answering feeds were fetched within 71 seconds of becoming due (median 41 seconds). The other 9 were still waiting when the measurement ended after 101 seconds, behind the feeds that never respond: each of those occupies one of the 5 threads that one organization can use for 10 seconds.
- **Sending messages (SC-013)**: 95th percentile 40 ms with fetching idle, 37 ms while fetching.
- **Loading messages (SC-013)**: 95th percentile 83 ms with fetching idle, 77 ms while fetching.
- **Feed links (SC-014)**: 500 requests by 9 users for one channel, 4 at a time: 496 `stored` and 4 `generated` (99% stored), 95th percentile 140 ms. The scenario's 500 different users weren't simulated.

## What couldn't be checked (2026-12-25)

Scenarios 1, 2, 3, 4a, 5, 6 and 7 passed on a development server. These remain:

- **Scenario 4b, and the log search on a production-style install**: they need a Zulip server installed with `scripts/setup/install`. The nginx, supervisor and logrotate templates were only reviewed and linted.
- **SC-013 and SC-014 at full scale**: see the load results above.
- **Real feed readers** (Outlook, Thunderbird, a hosted reader): the documents were only checked with `feedparser` and a feed validator.
- **SC-001 to SC-004**: they need real users.
- **T001**: `tools/provision` wasn't run again, because the environment was already provisioned. The existing tests weren't run on the unmodified code first.
- **The [human gates](./tasks.md#human-gates)**: none has been passed.
