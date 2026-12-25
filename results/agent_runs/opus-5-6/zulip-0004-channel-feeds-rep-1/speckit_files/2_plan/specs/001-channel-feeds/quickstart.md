# Quickstart: Validating Channel Feeds

Details of each interface are in [contracts/](contracts/); state rules are in [data-model.md](data-model.md).

## Setup

```bash
./tools/provision          # creates channel_feeds_encryption_key in dev-secrets.conf
./manage.py migrate
./tools/run-dev            # also starts process_channel_feeds
```

Serve a test feed that you can edit:

```bash
mkdir -p /tmp/feedtest && cp zerver/tests/fixtures/channel_feeds/rss20.xml /tmp/feedtest/feed.xml
python3 -m http.server 8099 --directory /tmp/feedtest
```

Development does not use Smokescreen, so an unmarked feed can reach `localhost`. A **marked** feed cannot, by design; scenario 4 needs another machine or container on an approved network.

## Automated checks

```bash
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_channel_feeds_fetch \
  zerver.tests.test_channel_feeds_opml zerver.tests.test_feed_links
./tools/test-backend zerver.tests.test_message_fetch zerver.tests.test_event_system \
  zerver.tests.test_events zerver.tests.test_openapi zerver.tests.test_import_export
./tools/test-js-with-node
./tools/lint
```

## Scenarios

1. **Add (US1)**. As Iago, channel menu → Add feed → `http://localhost:8099/feed.xml` → Preview. Three items appear; the channel is unchanged. Save: three messages within about 10 seconds. Add an item to the file and set the feed's `next_check_at` to now in `./manage.py shell`: one new message.
2. **Hostile content (US1)**. Use `zerver/tests/fixtures/channel_feeds/hostile.xml` (mentions split by tags, `/poll`, `javascript:` links, fences, 5,000-character title). No notifications, no widgets, and formatting outside the item is intact.
3. **Maintain (US2)**. Deactivate the creator; the feed still runs. As another subscriber, pause, change the address to a copy with new `guid`s, resume: nothing is reposted. With Basic authentication set, change the host: a warning appears before saving, and the new server's log shows no `Authorization` header.
4. **Company network (US4)**. Set `CHANNEL_FEEDS_APPROVED_NETWORKS` to the test network and restart. As an administrator, tick the option: preview works. Then try `127.0.0.1`, `169.254.169.254`, this machine's own address, an unapproved address, and an approved server that redirects to each. All fail with "address not allowed" and no response content. As a member, the option is refused through the API too.
5. **Failure (US5)**. Stop the test server and force three checks: one notice. Set `failing_since` back 7 days and check again: the feed is paused and the same notice is edited.
6. **Feed links (US3)**. For each kind of view, copy the link and compare with the view:

   ```bash
   curl -si "$LINK" | head -20
   curl -s -o /dev/null -w '%{http_code}\n' -H "If-None-Match: $ETAG" "$LINK"   # 304
   ```

   Remove the user from a private channel: the *same conditional request* now returns 200 and an empty feed, not 304. Add them back: messages return. Rename and move the topic: the link follows. Change one character of `sig`, and reset links: identical 404s.
7. **Public link (US6)**. Copy the public link for a web-public channel and load it with `curl`. Make the channel private: the next request is 404, identical to that for a channel ID that does not exist.
8. **Move (US7)**. Export feeds, search the file for the test password, token and private path (no matches), and import into a second organization. Feeds needing secrets arrive paused.
9. **Secrets (SC-005)**. After the scenarios, search `var/log`, the audit log's `extra_data`, an organization export and captured events for the test secrets and for `sig=`. Expect nothing.

## Before release, on a production-style install

These cannot be verified in development:

- `sig=` is absent from nginx access and error logs and from the uWSGI log, including after stopping uWSGI to force an upstream error.
- Unmarked feeds to internal addresses are refused by Smokescreen, and the preview does not show its message.
- A marked feed on a site using a private CA works with `custom_ca_path`.
- Links load in Outlook, Feedly and one other reader (SC-007).
- Load test: 1,000 feeds with 10% timing out, and 500 readers of one channel (SC-002, SC-008).
