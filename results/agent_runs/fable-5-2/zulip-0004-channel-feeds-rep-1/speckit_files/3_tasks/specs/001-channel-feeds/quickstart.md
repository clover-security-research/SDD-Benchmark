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

## Checks that must not be skipped

- Search a database dump and captured API and event payloads for a sentinel
  password (`s3ntinel-feed-secret`) after exercising add, edit, preview
  failure, notice, audit log, OPML export and organization export: no
  occurrence outside `zerver_channelfeedcredential` ciphertext.
- Two users polling `is/mentioned.atom` concurrently each get only their own
  messages.
- Visual verification of every new or changed UI surface with the
  `/visual-test` skill, following `.claude/rules/ui-testing.md`.
