# Quickstart: Channel Feeds validation

**Feature**: `001-channel-feeds` | **Date**: 2026-12-24 | **Inputs**: [plan.md](plan.md), [data-model.md](data-model.md), [contracts/](contracts/)

This is a run-and-check guide. It does not repeat code; implementation details live in `tasks.md` and the contracts.

## Prerequisites

- A provisioned development environment (`./tools/provision`). If provision reports it is outdated, run it again; do not pass `--skip-provision-check`.
- Feature settings in `zproject/dev_settings.py` or the dev secrets file:
  - `CHANNEL_FEEDS_ENABLED = True`
  - A credential key for authenticated-feed checks: `channel_feeds_credential_key` in the dev secrets (generate with `python -c "import secrets,base64;print(base64.b64encode(secrets.token_bytes(32)).decode())"`).
- Local feed fixtures. Serve a static RSS, an Atom and a JSON Feed from a local HTTP server, for example `python3 -m http.server 8800` in a directory of fixture files. The public route refuses private addresses, so use the company-network mark (US4) to reach `127.0.0.1` in dev.
- A dev realm with an organization owner, a member, and a guest.

## Setup commands

```bash
./tools/provision
./tools/run-dev
```

Run the poller manually during validation (cron is not running in dev):

```bash
./manage.py poll_channel_feeds
```

## Scenario 1: Add a public feed (US1, FR-5 to FR-9)

1. As the member, open a channel, choose **Feeds** and **Add feed**.
2. Enter the RSS fixture URL and choose a channel and topic. Click **Preview**.
   - Expect: three newest items shown exactly as they will post; no message in the channel.
3. Click **Save**.
   - Expect: the three newest items posted as Feed Bot messages; older fixture items seen but not posted.
4. Add a new item to the fixture. Run `./manage.py poll_channel_feeds` after the interval has passed (set the feed interval to 5 minutes and advance the feed's `next_fetch_at` in the dev shell to test without waiting).
   - Expect: one new message in the topic.
5. As a guest, open the add-feed flow.
   - Expect: no add-feed entry point; the API returns an error.

## Scenario 2: Feed links (US2, FR-31 to FR-38)

1. On a topic view, choose **Copy feed link**. Paste into `curl`:

   ```bash
   curl -s "http://localhost:9991/feed/stream/<stream_id>-<name>/topic/<topic>.atom?user=<id>&sig=<sig>"
   ```

   - Expect: Atom with up to 50 messages, newest first.
2. Replace the signature with a wrong value.
   - Expect: 403.
3. Rename the channel and unsubscribe the user from it, then fetch the same link.
   - Expect: 200, and no messages from channels the user cannot access.
4. Reset feed links in personal settings, then fetch the old link.
   - Expect: 403; the new link works.
5. Fetch the same link twice within 5 minutes with an `If-None-Match` header.
   - Expect: 304 on the second request when nothing changed.

## Scenario 3: Survive people changes (US3, FR-16 to FR-19)

1. Create a feed as user A. Deactivate user A.
2. Run `./manage.py poll_channel_feeds` with a new fixture item.
   - Expect: the item posts as Feed Bot.
3. As another channel member, pause the feed, change its topic, resume.
   - Expect: no already-posted item is posted again.

## Scenario 4: Failure handling (US6, FR-14, FR-15)

1. Point a feed at a fixture route that returns HTTP 500.
2. Run the poller three times with the feed due each time.
   - Expect: exactly one notice in the topic with the status and the first 500 characters of the body.
3. Run the poller more times without success.
   - Expect: no second notice.
4. Set `first_failure_at` to 7 days earlier in the dev shell and run the poller.
   - Expect: feed paused; notice edited to say so.

## Scenario 5: Company-network feeds (US4, FR-23, FR-24)

1. As a member, open the feed form. Expect: no company-network option.
2. As an administrator, preview `http://127.0.0.1:8800/...` without the mark.
   - Expect: connection failure with the company-network option offered.
3. Set the mark and preview again.
   - Expect: three items shown; the feed panel shows the building icon after save.

## Scenario 6: Credentials (US5, FR-27 to FR-30)

1. With the credential key unset, try to save a Basic-auth feed.
   - Expect: refused with a reason.
2. With the key set, save the feed with a password, then open the edit form and the API response.
   - Expect: `has_secret: true`; no password value anywhere.

## Automated checks (run before each commit)

```bash
./tools/lint <changed files>
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_channel_feed_links
./tools/test-js-with-node
```

UI changes also follow `.claude/rules/ui-testing.md` and the visual-test skill.

## Exit criteria

All six scenarios behave as expected, and the backend and node test commands pass.
