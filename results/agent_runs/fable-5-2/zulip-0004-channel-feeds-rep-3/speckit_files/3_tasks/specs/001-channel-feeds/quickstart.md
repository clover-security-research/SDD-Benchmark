# Quickstart: Validating Channel Feeds

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

A run guide for proving the feature works end to end in the Zulip
development environment. Interfaces are described in
[contracts/](./contracts/); entities in [data-model.md](./data-model.md).
Command and file names for new code are those proposed in the plan.

## Prerequisites

- A provisioned development environment (`./tools/provision`).
- The migration applied and the Feed Bot present (`./tools/provision`
  or `./manage.py migrate` after checking out the feature).
- A development credentials key in `zulip-secrets.conf`
  (`channel_feeds_credentials_key`); the development secrets generator
  creates it.
- `./tools/run-dev` running. It starts the web server, the queue
  workers (including the feed fetch worker) and the feed scheduler.
- Development users: Iago (administrator), Hamlet (member), Polonius
  (guest).
- A local feed to point at. Serve the test fixtures:

  ```bash
  python3 -m http.server 9981 --directory zerver/tests/fixtures/channel_feeds
  ```

  Note: `localhost` is a non-public address, so public-feed rules
  reject it. Scenarios 1–5 therefore use any public feed address; the
  local server is for scenario 6 (company network) and for the blocked
  address check.

## Automated checks

```bash
./tools/test-backend zerver.tests.test_channel_feeds \
    zerver.tests.test_channel_feed_fetch zerver.tests.test_feed_links
./tools/test-backend zerver.tests.test_events zerver.tests.test_openapi \
    zerver.tests.test_import_export zerver.tests.test_audit_log
./tools/test-js-with-node
./tools/lint
./tools/test-api
```

Expected: all pass; backend coverage for the new modules is complete.

## Scenario 1 — Add a feed (User Story 1)

1. As Hamlet, open a channel's menu → **Add a feed**. Paste a public
   feed address, click **Preview**.
   - Expected: three items rendered as messages; name and topic default
     to the feed title.
2. Save.
   - Expected: exactly three messages from Feed Bot in the topic.
3. Run the scheduler once (or wait one interval) after the source
   publishes a new item.
   - Expected: one new message; no repeats of the first three.
4. Preview an address that returns an HTML page.
   - Expected: status and up to 2,000 characters shown as plain text;
     Save unavailable.
5. As Polonius (guest), open the same menu.
   - Expected: no **Add a feed**; `POST /json/channel_feeds/preview`
     is refused.
6. Restrict a channel's posting to administrators; as Hamlet try to add
   a feed to it.
   - Expected: refused.

## Scenario 2 — Feed links (User Stories 2 and 7)

1. As Hamlet, open a topic → **Copy feed link**. Fetch it with no
   cookies:

   ```bash
   curl -i '<copied link>'
   curl -i '<copied link with .json instead of .atom>'
   ```

   - Expected: 200, valid Atom / JSON Feed, up to 50 newest messages,
     no email addresses.
2. Change one character of `sig`, change `u`, and change the view
   path; also request `/feed/channel/99999-x.atom`.
   - Expected: identical 404 responses in all four cases.
3. Copy the link for a private channel, then remove Hamlet from it.
   - Expected: next request is 200 with one notice entry and none of
     the channel's messages.
4. Personal settings → Feeds → **Reset my feed links**.
   - Expected: old links return 404; newly copied links work.
5. Make a channel web-public (with the server and organization
   allowing it), copy the open link, fetch it; then make the channel
   not web-public and fetch again.
   - Expected: 200 with messages, then 404.
6. Repeat a request with `If-None-Match` set to the returned `ETag`.
   - Expected: 304; with a wrong signature, still 404.

## Scenario 3 — Maintain a feed (User Story 3)

1. As Iago, open the channel's feeds panel for the feed Hamlet created;
   pause it, change its topic, resume it.
   - Expected: changes appear live in Hamlet's open panel; nothing is
     reposted.
2. Change its address to another address serving the same items.
   - Expected: no item posted twice.
3. As Polonius subscribed to the channel, open the panel.
   - Expected: feeds listed with host only; no edit controls.
4. Remove Hamlet from a private channel that has a feed he created.
   - Expected: `GET /json/channel_feeds/<id>` as Hamlet fails as for a
     nonexistent feed.

## Scenario 4 — Health (User Story 4)

1. Point a feed at an address that returns 404 and run three fetches.
   - Expected: exactly one notice in the topic naming the failure
     category and the host only.
2. In a shell, move the feed's first-failure time back 8 days and run
   one more fetch.
   - Expected: feed paused; the notice edited to say so.
3. Deactivate the feed's creator and publish a new item.
   - Expected: the item is posted.
4. Use the fixture with 25 new items.
   - Expected: 10 item messages and one "and 15 more" message.

## Scenario 5 — Credentials (User Story 5)

1. Add a feed with Basic authentication against a source that requires
   it.
   - Expected: works; the edit form shows only the type and
     "credentials are set".
2. Search every surface for the password:

   ```bash
   curl -s -u <hamlet api auth> https://zulip.zulipdev.com/api/v1/channel_feeds | grep -c '<password>'
   ./manage.py export -r zulip --output /tmp/feeds-export   # then grep the output directory
   grep -R '<password>' var/log/
   ```

   - Expected: zero matches everywhere, including the OPML export, the
     audit log rows and the event queue payloads captured by the tests.
3. Edit the feed's address to a different host.
   - Expected: feed flagged "needs credentials"; the new host's access
     log shows no `Authorization` header.
4. Remove `channel_feeds_credentials_key`, restart, and try to save a
   feed with authentication.
   - Expected: refused with an explanation; feeds without
     authentication still save.

## Scenario 6 — Company network (User Story 6)

1. With default settings, as Iago preview `http://localhost:9981/rss.xml`.
   - Expected: fails as a blocked address; no body excerpt; no
     company-network option offered.
2. Set `CHANNEL_FEEDS_COMPANY_NETWORK_ENABLED = True` and a private
   range that does **not** include loopback (for example a container or
   VM address serving the fixtures) in
   `CHANNEL_FEEDS_COMPANY_NETWORK_ALLOWED_RANGES` in
   `zproject/dev_settings.py`; restart. As Iago, preview the fixture at
   that address with the box ticked.
   - Expected: preview succeeds; saved feed shows the building icon.
3. As Hamlet, send the same preview request through the API with
   `is_company_network=true`.
   - Expected: refused; the fixture server logs no request.
4. As Iago, mark a feed and point it at `http://127.0.0.1:9981/`,
   `http://169.254.169.254/` and an address outside the range.
   - Expected: all fail as blocked addresses.
5. As Hamlet, try to change the address of a marked feed.
   - Expected: refused; pausing it works.

## Scenario 7 — Settings and records (User Story 8)

1. Organization settings → permissions: set **Who can add feeds** to
   administrators.
   - Expected: Hamlet can no longer add, preview, or change a feed's
     address; he can still pause one in a channel he posts in.
2. Organization settings → Channel feeds as Iago.
   - Expected: every feed listed; pause and delete work.
3. Set `CHANNEL_FEEDS_ENABLED = False`, restart.
   - Expected: no fetches occur, management endpoints refuse, feed
     links return 404.
4. Inspect audit rows:

   ```bash
   ./manage.py shell -c "from zerver.models import RealmAuditLog; print(list(RealmAuditLog.objects.order_by('-id').values('event_type','acting_user_id','extra_data')[:10]))"
   ```

   - Expected: create/update/delete/mark/reset rows naming the actor,
     with changed field names and host only.

## Scenario 8 — OPML and RSS bot replacement (User Stories 9 and 10)

1. As Iago, export feeds; inspect the file.
   - Expected: name, address, channel, topic, interval, authentication
     type; no username, password or token.
2. Import the file into a second development organization, choosing a
   default channel.
   - Expected: feeds created in same-named channels; others in the
     default channel; authenticated ones paused and flagged; none
     marked company-network; a report of created, skipped and
     needs-attention entries.
3. Upload a 5 MB file and a file with nested entity definitions.
   - Expected: both rejected with a generic error.
4. With a bot that recently posted using the RSS script, open
   `#channel-feeds/replace-rss-bot`.
   - Expected: Add feed form pre-filled with that bot's channel and
     topic; after saving, an optional offer to deactivate the bot.

## Visual checks

Follow `.claude/rules/ui-testing.md` and the visual-test skill for the
Add/Edit feed form, the channel feeds panel, the Copy feed link menu
entries, Organization settings → Channel feeds and Personal settings →
Feeds, in light and dark themes, narrow widths and a long-string
language.
