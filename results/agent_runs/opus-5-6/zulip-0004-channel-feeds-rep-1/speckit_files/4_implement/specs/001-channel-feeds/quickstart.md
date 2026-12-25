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

## Results

Recorded during implementation, in a development environment with 192 CPUs. Nothing below was run on a full production-style install; some parts of one were run in containers.

### Load test (T090)

Run against a copy of the development database, with a separate memcached, one `process_channel_feeds` process, and a local server that answers after 0.02–0.3 seconds, except for 10% of the feeds, which never get an answer and time out. All 1,000 feeds belong to one organization. Readers and senders ran in the web application's code, but not through nginx, uWSGI or Tornado.

| Measurement | Result | Target |
|---|---|---|
| Healthy feeds, checks spread over 150 seconds: time from when a check was due to when its items were posted | median 4.5 s, 99% within 15.3 s, at most 15.6 s | SC-002: 99% within 120 s. **Met** |
| Healthy feeds, all 1,000 due at the same moment, three items each | median 98 s, 99% within 165 s, at most 167 s | SC-002: 99% within 120 s. **Not met** in this case |
| 500 readers polling twice while a channel receives messages | 94.6% of requests reused a document; median 25 ms, 99% within 49 ms | SC-008: more than 90%. **Met** |
| 500 readers polling twice, quiet channel | 100% reused | SC-008. **Met** |
| Sending a message to a channel with 500 more subscribers | median 41 ms when idle, 43 ms during checks and reads (99% within 110 ms) | SC-008: no noticeable slowdown. **Met** |

All feeds of an organization are only due at the same moment after the process was stopped for longer than their interval. The next checks are then spread out by the time it took to catch up. The limit is the 8 simultaneous fetches per organization (R2): 100 timeouts of 10 seconds take 125 seconds in 8 threads. The process's main thread was mostly idle, so raising `MAX_IN_FLIGHT_PER_REALM` is the way to shorten this, at the cost of fairness between organizations.

### Before release (T091)

| Check | Result |
|---|---|
| `sig=` is absent from nginx access logs and the uWSGI log | Passed with nginx 1.24 and uWSGI running locally with the log settings from the Puppet templates, not a full install |
| `sig=` is absent from the nginx error log after an upstream error | Passed locally, as above, by stopping uWSGI: requests for `/feed/` were answered with 502 and left no entry in the error log, while other requests did |
| R9, **Verify**: uWSGI `log-format` | Passed locally, as above |
| R4, **Verify**: Smokescreen's refusal header | Passed with the version pinned in `puppet/zulip/manifests/common.pp`, running in a container: `X-Smokescreen-Error`, with status 407 |
| Smokescreen refuses unmarked feeds to internal addresses, and the preview hides its message | Passed with the pinned version in a container, for HTTP and HTTPS; not as part of a full install |
| Marked feed on a site with a private CA and `custom_ca_path` | Passed with a site in a container, by setting `REQUESTS_CA_BUNDLE`, which is what `custom_ca_path` does. Without it, the fetch fails with a TLS error. The setting in `zulip.conf` itself was not exercised |
| Links load in Outlook, Feedly and one other reader (SC-007) | **Not run**; needs a server that is reachable from the internet. The documents are checked by the automated tests |

The checks marked **Not run**, and a full production-style install, are still needed before the feature is released.

### Scenarios

| Scenario | Result |
|---|---|
| 1, 3, 5, 6, 7, 8, 9 | Covered by the automated tests. Adding, previewing, editing, pausing, deleting, importing and exporting feeds, all status descriptions, and copying and resetting feed links were also checked in a browser, in the light and dark themes and at widths from 480 to 1920 pixels |
| 2 | Covered by the automated tests, with the hostile fixture |
| 4 | Passed with two containers on a separate network, through the preview API, in addition to the automated tests. Loopback, metadata, this machine's own addresses and an unapproved address were refused both directly and through redirects, with no response content |
