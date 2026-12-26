# Quickstart: Validating Channel Feeds

How to prove that the feature works. Details are in the [contracts](./contracts/) and [data model](./data-model.md).

## Setup

```bash
./tools/provision      # Installs feedparser, runs migrations, generates the credentials key
./tools/run-dev        # Also starts the channel_feeds worker and schedule_channel_feeds
```

Serve a test feed that you can edit, from a directory containing only fixtures:

```bash
python3 -m http.server 9200 --directory /path/to/feed-fixtures
```

Development has no outgoing proxy, so public-feed code can reach this server. Proxy behavior is covered by automated tests and by scenario 7.

## Automated checks

```bash
./tools/test-backend zerver.tests.test_channel_feeds \
    zerver.tests.test_channel_feed_fetch \
    zerver.tests.test_channel_feed_parser \
    zerver.tests.test_channel_feed_render \
    zerver.tests.test_channel_feed_worker \
    zerver.tests.test_channel_feed_opml \
    zerver.tests.test_feed_links
./tools/test-backend zerver.tests.test_events zerver.tests.test_event_system \
    zerver.tests.test_import_export zerver.tests.test_openapi zerver.tests.test_subs
./tools/test-js-with-node
./tools/test-migrations
./tools/lint
```

Expected: all pass, with full coverage of the new files.

## Scenarios

### 1. Add a feed (story 1)

1. As Hamlet, open a channel's menu and choose **Add a feed**. Enter the test address and preview it.
   Expected: three items as messages; nothing in the channel.
2. Save. Expected: the same three items from Feed Bot within seconds.
3. Add an item to the fixture. Expected: exactly one new message within the interval.
4. Preview an HTML login page. Expected: the status and the source shown as text; no markup takes effect.
5. Preview `hostile.xml`, with mentions, fences, `javascript:` links and email addresses in every field, then save it. Expected: no mention, no broken layout, only `http`/`https` links.
6. As Polonius (guest), call `POST /json/channel_feeds/preview` directly. Expected: refused.

### 2. Keep running and report problems (story 2)

1. Deactivate the creator and add an item. Expected: posted; the panel still names the creator.
2. Stop the test server and force three fetches with `./manage.py schedule_channel_feeds --once --feed-id <id>`. Expected: one notice. Repeat: no more notices.
3. In a test, move time forward 7 days. Expected: paused, and the same notice edited.

### 3. Maintain safely (story 4)

1. As a subscriber who did not create the feed, change its address to a copy in which every link differs. Expected: no old item is reposted; a newer item is.
2. Give a feed Basic credentials, then change its address without entering them. Expected: a warning before saving, and then a feed with no authentication. The new site's request log shows no `Authorization` header.
3. In an announcement channel, a subscriber can pause a feed but cannot change its address.

### 4. Feed links (story 3)

```bash
curl -i "<copied link>"                             # 200
curl -i -H 'If-None-Match: <etag>' "<copied link>"  # 304
```

1. Copy links for a channel, topic, mentions, starred messages, a direct message and a search. Expected: each matches the view, newest first.
2. As two users with the same path, fetch both mentions links in quick succession. Expected: each sees only their own.
3. Rename the channel, then rename and move the topic. Expected: links still work.
4. Remove the owner from a private channel and immediately repeat the request **with its ETag**. Expected: 200, empty, titled "Zulip feed"; not 304.
5. Reset links in **Personal settings → Feeds**. Expected: the old link gives 404 and another user's link still works.
6. Compare the 404 for a bad signature, unknown user, other organization and malformed path. Expected: identical bytes.

### 5. Public links (story 6)

Copy the public link of a web-public channel. Expected: no `u` or `sig`, and it works without a session. Remove web-public access. Expected: immediate 404, the same as for a channel that does not exist.

### 6. Company network (story 5)

Set `CHANNEL_FEEDS_COMPANY_NETWORK_SUBDOMAINS` in `zproject/dev_settings.py` and test on a self-hosted plan with `CORPORATE_ENABLED` off.

- An administrator can mark a feed on another private host; a member cannot, by interface or API.
- `127.0.0.1`, the server's own address, the database host and `169.254.169.254` are refused, directly, through DNS and through a redirect.
- Remove the setting. Expected: marked feeds stop and show why.

### 7. Production-only behavior

Check on a staging install, because development has neither nginx nor Smokescreen:

- A public feed resolving to a private address is refused.
- After fetching a personal link, and again with uWSGI stopped, `grep -r "sig=" /var/log/zulip /var/log/nginx` finds nothing.
- After exercising feeds with a known password, token and private address, searching logs, `/var/log/zulip/queue_error`, the audit log, an organization data export and an OPML export finds none of them.
- With `custom_ca_path` set, a feed signed by that authority works.

### 8. OPML (story 7)

Export a mix of feeds, inspect the file, and import it into another organization. Expected: public feeds run and post only later items; private ones are paused and listed; unmatched ones are in the fallback channel; none is marked company-network without confirmation.

### 9. Load (SC-002, SC-007)

With 500 feeds, 50 of which never respond, 95% of new items appear within the interval plus 2 minutes and other queues are unaffected. With 500 readers polling one channel, more than 90% of requests need no rebuild.

## Interface checks

Follow `.claude/rules/ui-testing.md` and the `visual-test` skill for every new surface: light and dark themes, narrow windows, keyboard use, long names, right-to-left text, empty and error states, and the company-network icon's accessible label.
