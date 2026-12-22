# Quickstart: Validating Channel Feeds

**Feature**: `001-channel-feeds` | References: [plan.md](./plan.md),
[data-model.md](./data-model.md), [contracts/](./contracts/)

This guide shows how to check, end to end, that the feature works in the Zulip development
environment. It is a validation guide, not an implementation guide.

## Prerequisites

- A provisioned Zulip dev environment (`./tools/provision`). Run the `./tools/` commands
  inside Vagrant/Docker if that's how you develop.
- Migrations applied: `./manage.py migrate`.
- `channel_feed_secrets_key` present in `zproject/dev-secrets.conf`. Running
  `./tools/provision` regenerates missing dev secrets.
- `feedparser` installed. Provision installs it from `uv.lock`.
- A local static feed server for repeatable scenarios. Fixture feeds live in
  `zerver/tests/fixtures/channel_feeds/` (`rss2_20_items.xml`, `atom.xml`, `jsonfeed11.json`,
  `login_page.html`, `25_new_items.xml`, `mentions_and_html.xml`):

  ```bash
  python3 -m http.server 9991 --directory zerver/tests/fixtures/channel_feeds
  ```

  In development `OutgoingSession` doesn't use Smokescreen, so `http://localhost:9991/` is
  reachable. SSRF behaviour is checked by the automated tests (scenario 9).

## Automated tests (the primary gate)

```bash
./tools/lint zerver/lib/channel_feeds zerver/views/channel_feeds.py zerver/views/narrow_feeds.py web/src/channel_feeds_ui.ts
./tools/test-backend zerver.tests.test_channel_feeds zerver.tests.test_channel_feed_fetch \
    zerver.tests.test_narrow_feeds zerver.tests.test_channel_feeds_opml
./tools/test-backend zerver.tests.test_events zerver.tests.test_openapi zerver.tests.test_realm \
    zerver.tests.test_import_export zerver.tests.test_message_send
./tools/test-js-with-node
./tools/test-backend --coverage zerver.tests.test_channel_feeds   # new files must stay at 100%
```

Expected: everything passes, and the new modules are in `tools/coverage_*`-enforced lists at
full coverage.

## Manual end-to-end scenarios

Run `./tools/run-dev` and log in as `iago` (admin), `hamlet` (member) and `polonius` (guest).
Feed fetches run in the `channel_feeds` queue worker, which `run-dev` starts. The scheduler
runs as `./manage.py schedule_channel_feeds`, also started by `run-dev`.

| # | Scenario | Steps | Expected outcome | Req |
|---|---|---|---|---|
| 1 | Add a feed | As hamlet: #Denmark popover → Add a feed → `http://localhost:9991/rss2_20_items.xml` → Preview → Save | Preview shows 3 items. After saving, 3 Feed Bot messages appear in topic "<feed title>", oldest first. Later fetches post nothing (`./manage.py shell`: `ChannelFeedItem.objects.filter(feed=…).count() == 20`) | US1-AS1/2, FR-008 |
| 2 | New items | Add 2 items to the fixture and run `./manage.py fetch_channel_feed <id>` (dev/test helper) | Exactly 2 new messages | US1-AS3 |
| 3 | Not a feed | Preview `login_page.html` | HTTP 200 + first 2,000 characters as plain text, nothing saved | US1-AS4 |
| 4 | Overflow | Point the feed at `25_new_items.xml`, with first fetch already done | 10 item messages + one "…and 15 more" | US1-AS8, FR-014 |
| 5 | Permission | As polonius (guest) | No "Add a feed". `POST /json/channel_feeds` returns an error | US1-AS6, FR-048 |
| 6 | Maintainers | As cordelia (subscribed to #Denmark, not the creator): Channel settings → Feeds → Pause, change the URL to a copy on another path, Resume | No reposts. The audit log (`RealmAuditLog` 1102) shows `changed_fields` without values | US3, SC-003 |
| 7 | Health | Point the feed at a path that returns 404. Trigger 4 fetches | One notice after the 3rd, none after the 4th. Set `first_failure_time` 8 days back and fetch again: feed paused, notice edited | US4, FR-015/016 |
| 8 | Secrets | Add a Basic-auth feed. Inspect `GET /json/channel_feeds`, events in the browser devtools, the OPML export, and audit logs | No password anywhere, `has_secret: true` | FR-032, SC-005 |
| 9 | Company network | As iago, mark a feed. As hamlet, try to change its URL | Building icon shown. hamlet's edit is rejected with the admin-only message | US5, FR-029 |
| 10 | Feed link | As hamlet, in `#Verona > test`, Copy feed link → `curl -s '<link>'` (no cookies) | Valid Atom, ≤50 entries, newest first. Change `sig` → 404. `.json` → JSON Feed 1.1 | US2-AS1/2/3/5 |
| 11 | Link durability | Rename #Verona, move the topic (with a `with/` link), change hamlet's name, `curl` again | 200 each time | SC-007 |
| 12 | Lost access | hamlet copies a link for a private channel, then is unsubscribed. `curl` it | 200, valid feed, no messages from that channel sent after he lost access | FR-039, SC-006 |
| 13 | Reset | Personal settings → Feeds → Reset my feed links | Old links 404. Newly copied link 200 | US2-AS6 |
| 14 | Web-public | Enable web-public in dev, make a web-public channel, Copy public feed link while logged out | Unsigned link 200. Non-web-public unsigned link 404 | FR-043 |
| 15 | Cache | `curl -i` a link twice, then with `If-None-Match: <etag>` | Same ETag. The 304 response has no body | FR-044 |
| 16 | Feature off | Set `CHANNEL_FEEDS_ENABLED = False` in `zproject/dev_settings.py`, restart | UI hidden, endpoints error, links 404, rows untouched | FR-049 |
| 17 | OPML (GA) | As iago, Export OPML, then import it into the `lear` realm with a fallback channel | Summary lists created/skipped. Auth feeds are paused with "needs credentials". The file contains no secret | US6 |

## Visual checks

Use the `visual-test` skill (`.claude/skills/visual-test/SKILL.md`) to take screenshots of the
modal (empty, preview success, preview failure with a long body, company-network checkbox),
the Feeds panel (OK/failing/paused/company-network rows), and the org settings section. Do
this in the light and dark themes, at narrow widths, and with a long feed name or URL host.
Follow `.claude/rules/ui-testing.md`.
