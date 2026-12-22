# Quickstart: Validating Channel Feeds

This guide shows that the feature works end to end in the Zulip development environment. It
doesn't contain implementation code. API shapes are in [contracts/](./contracts/), and fields are
in [data-model.md](./data-model.md).

## Prerequisites

- A provisioned dev environment (`./tools/provision`). If you use Vagrant or Docker, run every
  command inside it.
- Backend dependencies installed after `feedparser` is added (`./tools/provision` picks up
  `uv.lock`).
- The dev server running: `./tools/run-dev` (in the background). The scheduler daemon
  `run_channel_feeds` and the `channel_feeds` queue worker are started by `run-dev` in the same
  way as other workers.
- A local fixture feed server. Run this from a **separate scratch directory** containing the
  fixture files from `zerver/tests/fixtures/channel_feeds/`:
  `python3 -I -m http.server 9991`.
  In development, `OutgoingSession` doesn't use Smokescreen, so `localhost` is reachable. The
  protections are checked by the automated tests instead.
- In `zproject/dev_settings.py` (or `zproject/custom_dev_settings.py`):
  `CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK = True`, which is needed only for scenario 6.
- `channel_feeds_credentials_key` present in `zproject/dev-secrets.conf`. `./tools/provision`
  runs `generate_secrets.py --development`.

## Automated checks

```bash
./tools/lint zerver/lib/channel_feeds zerver/actions/channel_feeds.py zerver/views/channel_feeds.py \
    zerver/views/channel_feed_links.py zerver/worker/channel_feeds.py web/src/channel_feed*.ts
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_channel_feed_fetch \
    zerver.tests.test_channel_feed_links zerver.tests.test_channel_feeds_opml
./tools/test-backend zerver.tests.test_events zerver.tests.test_realm zerver.tests.test_openapi \
    zerver.tests.test_import_export zerver.tests.test_queue_worker
./tools/test-js-with-node
./tools/test-migrations
```

Expected: everything passes, with 100% coverage of the new backend files
(`./tools/test-backend --coverage …` reports no new missing lines).

## End-to-end scenarios (dev server, http://localhost:9991 → realm `zulip`)

| # | Story | Steps | Expected outcome |
|---|---|---|---|
| 1 | US1 | Log in as `iago` (admin) or `hamlet` (member). Open `#Verona` → ⋮ → **Add a feed**. Enter `http://localhost:9991/rss_25_items.xml` and click **Preview**. | Three rendered items. Name and topic are prefilled with the feed title. |
| 1a | US1 | Click **Save**. | Exactly three Feed Bot messages appear in the topic. Running `./manage.py shell -c "from zerver.models import ChannelFeedSeenItem as S; print(S.objects.count())"` shows 25. |
| 1b | US1 | Add 25 new items to the fixture, then run `./manage.py run_channel_feeds --once --force <feed_id>`. | 10 item messages and one "…and 15 more" message. |
| 1c | US1 | Preview `http://localhost:9991/login.html`. | HTTP status plus the first 2,000 characters shown as plain text. Nothing is saved. |
| 1d | US1/FR-011 | Use the fixture `rss_mentions.xml`, whose summary contains `@**all**` and `@*hamletcharacters*`. | Text appears literally, and nobody gets a mention or unread-mention flag. |
| 2 | US2 | As `hamlet`, open **Mentions** → ⋮ → **Copy feed link**. Then run `curl -si '<link>'`. | `200`, `application/atom+xml`, up to 50 entries. Run it again with `-H 'If-None-Match: <etag>'` and you get `304`. |
| 2a | US2 | Replace `.atom` with `.json`. | A JSON Feed 1.1 document with the same items. |
| 2b | US2 | Change `sig`, `u`, or the path. | `404` in every case. |
| 2c | US2 | Copy a topic link, then move the topic to another channel as `iago`. Request the link again. | Same messages, at the new location. |
| 2d | US2 | Remove `hamlet` from a private channel, then request his link for that channel. | `200`, with only the "You no longer have access" entry. |
| 2e | US2/US7 | **Personal settings → Feeds → Reset my feed links**, then request an old link. | `404`. A newly copied link works. |
| 3 | US3 | As `othello` (a subscriber, not the creator), open **Channel settings → Feeds** for the feed in scenario 1. Pause it, change the URL to `http://127.0.0.1:9991/rss_25_items.xml`, and resume it. | Succeeds. **Organization settings → Audit log** (or `RealmAuditLog`) shows `CHANNEL_FEED_UPDATED` with `changed_fields`. No reposts. |
| 3a | US3/FR-023 | For a Basic-auth feed, change the host without entering credentials. | Credentials are cleared, and the feed shows **Needs credentials**. |
| 4 | US4 | Point a feed at `http://localhost:9991/does-not-exist` and force 3 fetches. | One notice from Feed Bot with `404` and the body excerpt in a code block. A 4th failure doesn't post a new notice. |
| 4a | US4 | Use `./manage.py shell` to set `first_failure_at` 7 days in the past, then force a fetch. | The feed is paused with "failing", the notice is edited, and there's a `CHANNEL_FEED_AUTO_PAUSED` audit entry. |
| 5 | US5 | As `iago`, preview a URL that's blocked in the test harness. The tick **This feed is on our company network** appears; tick it. As `hamlet`, the option never appears, and `curl` with `is_company_network=true` fails. | Matches US5-AS1/AS2. A company-network URL that resolves to `127.0.0.1` with the mark set is refused (`blocked_address`). Verify through the unit test, because the dev fixture is on loopback. |
| 6 | US6 | Enable web-public channels for `zulip`, make `#Verona` web-public, and copy its feed link. | The link has no `u`/`sig`, and `curl` without cookies returns 200. After making the channel non-web-public, it returns 404. |
| 7 | US7 | Set **Who can add feeds** to Administrators. As `hamlet`, call `POST /api/v1/channel_feeds/preview`. | Error "Insufficient permission". Turning **Feed links** off makes every link return 404 and hides **Copy feed link**. |
| 8 | US8 (GA) | As `iago`, use **Export OPML**, then import the file into realm `lear` with a fallback channel. | The file has no credentials. Matched and fallback channels are listed. Credentialed feeds are paused with **Needs credentials**. |

## Visual verification

Per `.claude/rules/ui-testing.md` and the `visual-test` skill, take screenshots of the following
in light and dark themes, at narrow and wide widths, and in one RTL language: the header ⋮ menu,
the Add or edit feed modal (successful preview, failed preview, company-network tick), the
**Channel settings → Feeds** tab (including the building icon and the failure status), and
**Personal settings → Feeds**.
