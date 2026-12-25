# Quickstart: validating Channel Feeds

A run guide for proving the feature works end to end. Interfaces are in
[contracts/](./contracts/); entities in [data-model.md](./data-model.md).

## Prerequisites

- Provisioned Zulip development environment (`./tools/provision`).
- Migrations applied; the Feed Bot exists (`./manage.py migrate`).
- `channel_feeds_credentials_key` present in `zproject/dev-secrets.conf`
  (written by `./scripts/setup/generate_secrets.py --development`).
- A test feed. Automated tests use the `responses` library and never touch
  the network. For manual checks use a fixture feed you can edit that is
  served from **another machine or container** (for example
  `python3 -m http.server 9990` in a scratch directory containing
  `feed.xml`), referred to below as "the fixture server".

Note: the development server itself is never a valid feed host. Loopback
addresses and the server's own addresses are refused in every mode, including
for company-network feeds, and there is deliberately no development-only
bypass. A fixture server on a private address needs
`CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK = True` in `zproject/dev_settings.py`
and an administrator marking the feed (scenario 4); a fixture on a public
address needs neither.

## Automated checks

```bash
./tools/lint zerver/lib/channel_feeds zerver/actions/channel_feeds.py \
    zerver/views/channel_feeds.py zerver/views/feed_links.py web/src/channel_feeds.ts
./tools/test-backend zerver.tests.test_channel_feeds \
    zerver.tests.test_channel_feed_fetch zerver.tests.test_channel_feed_parse \
    zerver.tests.test_feed_links zerver.tests.test_channel_feeds_opml
./tools/test-backend zerver.tests.test_events zerver.tests.test_openapi \
    zerver.tests.test_import_export zerver.tests.test_outgoing_http
./tools/test-js-with-node
./tools/test-api
```

Expected: all pass; new files have full backend coverage.

## Manual scenarios

Run `./tools/run-dev` and log in as Iago (administrator), Hamlet (member),
Polonius (guest).

1. **Add a feed (Story 1)** — As Hamlet: channel **⋮ → Add a feed**, paste
   the fixture address, **Preview** shows three items, **Save**.
   Expect: three Feed Bot messages; adding an item to `feed.xml` produces
   exactly one message after `./manage.py fetch_channel_feeds` runs a cycle;
   re-running produces none. A non-feed address shows status and excerpt as
   plain text (try a page containing `<script>` and `@**all**`).
2. **Feed link (Story 2)** — As Hamlet, copy the feed link for a private
   channel topic and for @-mentions; `curl -i '<link>'` without cookies
   returns 50 or fewer entries. Then:
   - unsubscribe Hamlet from the private channel → same link: `200`, zero
     entries, generic title;
   - change one character of `sig`, change `u` to Iago's ID, or request the
     path of Iago's DMs with Hamlet's `u`/`sig` → identical `404`s
     (`diff` the bodies and headers);
   - **Reset my feed links** → old link `404`, a newly copied link works;
   - `curl` with `If-None-Match` → `304`;
   - a web-public channel offers a link without `u`/`sig`; after making the
     channel not web-public that link is `404` on the next request.
3. **Maintain (Story 3)** — As Cordelia (subscribed, not creator): pause,
   rename, change topic and interval, resume. Change the address of a feed
   with Basic credentials to another host without entering credentials →
   response reports `credentials_removed`, and the fixture server on the new
   host logs no `Authorization` header. Stop the fixture server → after three
   cycles one notice appears showing only the host.
4. **Company network (Story 4)** — With the server switch off, Iago sees no
   option and the API refuses `is_company_network`. With it on: Iago can
   mark, Hamlet cannot; a marked feed pointing at `127.0.0.1`,
   `169.254.169.254` or the Zulip host is refused; a redirect from an allowed
   host to those is refused; Hamlet changing a marked feed's address clears
   the mark.
5. **OPML (Story 5)** — As Iago export, inspect the file (no secrets), import
   it into another realm; feeds with authentication arrive paused. A file
   with a DOCTYPE, a 2 MB file and a 501-entry file each create nothing.

## Load check (SC-002, SC-008)

Run once before release on a staging server that has the production worker
layout (`zulip_fetch_channel_feeds` and the `channel_feeds` queue worker
running under supervisor) and a fixture server on another host. The numbers
go into the PR description.

**500 incoming feeds in one organization (SC-002, SC-008)**

1. On the fixture server, serve 500 feed files `feed-000.xml` to
   `feed-499.xml`, each with a few items.
2. As an administrator, write an OPML file with one `outline` per file
   (`zulip:intervalMinutes="5"`, `zulip:channel` set to one test channel) and
   import it with **Organization settings → Channel feeds → Import OPML**.
   An import creates every feed without fetching, so all 500 become due at
   once, which is the worst case for the scheduler.
3. Wait for the first cycle, then append one new item to every file at a
   noted time `T`.
4. Measure, for each feed, the delay between `T` and the `date_sent` of the
   message with that item:

   ```sql
   SELECT max(m.date_sent), percentile_cont(0.99) WITHIN GROUP (ORDER BY m.date_sent)
   FROM zerver_channelfeeditem i JOIN zerver_message m ON m.id = i.message_id
   WHERE i.first_seen > '<T>';
   ```

   **Pass**: the 99th percentile is at most `T` + 5 minutes (interval) + 2
   minutes, `channel_feed_failures:cause:day` did not grow, and the
   `channel_feeds` queue returned to empty between cycles
   (`./scripts/lib/check_rabbitmq_queue.py`). While the cycle runs, loading
   the web app and sending a message as another user should feel unchanged
   (compare the request times in `/var/log/zulip/server.log` with a quiet
   period).

**500 readers of one channel feed link (SC-008)**

1. Create 500 member accounts subscribed to one public channel with at least
   50 messages, and for each of them obtain a feed link for the channel with
   `POST /api/v1/feed_links`.
2. Note the values of `feed_link_requests:reuse:day` (subgroups `built` and
   `reused`) for the organization in `analytics_realmcount`.
3. Request all 500 links concurrently, twice, a minute apart (for example
   `xargs -P 50 -n 1 curl -s -o /dev/null -w '%{http_code} %{time_total}\n'`
   over the list of links), with rate limiting configured so that the
   load generator's address is not limited by `feed_link_by_ip`.
4. **Pass**: every response is `200`; the growth of `reused` is at least 90%
   of the growth of `built` + `reused`; the slowest response is not
   noticeably slower than a `GET /json/messages` request for the same
   channel.

An in-process approximation, useful during development, replaces the fixture
server by a patched `fetch_feed` and the HTTP clients by the Django test
client; it checks the scheduler, the worker and the reuse rate but says
nothing about network or proxy capacity. Its result does not replace the
staging run.

Result of the in-process approximation, run once during implementation
(2026-12-25, test database, one worker process, fetches patched to return a
five-item feed): 500 imported feeds in one organization were all queued in
0.15 s and fetched, with their 1,500 first messages posted, in 25 s (about
50 ms per feed, far inside a 5 minute interval); 500 members each requesting
their own link for the same channel were answered in 9.4 s in sequence, the
slowest in 72 ms, with `built` = 1 and `reused` = 499 (99.8% reused). The
staging run with real network fetches and concurrent clients has **not** been
done.

## Checks that must not be skipped

- Search a database dump and captured API and event payloads for a sentinel
  password (`s3ntinel-feed-secret`) after exercising add, edit, preview
  failure, notice, audit log, OPML export and organization export: no
  occurrence outside `zerver_channelfeedcredential` ciphertext.
- Two users polling `is/mentioned.atom` concurrently each get only their own
  messages.
- Visual verification of every new or changed UI surface with the
  `/visual-test` skill, following `.claude/rules/ui-testing.md`.
