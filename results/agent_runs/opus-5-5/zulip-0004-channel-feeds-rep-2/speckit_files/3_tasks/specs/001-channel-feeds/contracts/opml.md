# Contract: OPML export/import (GA phase)

**Feature**: `001-channel-feeds` | Code: `zerver/lib/channel_feeds/opml.py`.

## Export format (OPML 2.0)

```xml
<?xml version="1.0" encoding="utf-8"?>
<opml version="2.0" xmlns:zulip="https://zulip.com/ns/channel-feeds/1">
  <head>
    <title>Feeds for Halden Faculty of Science</title>
    <dateCreated>Sat, 12 Dec 2026 08:00:00 GMT</dateCreated>
  </head>
  <body>
    <outline type="rss" text="Postgres releases" title="Postgres releases"
             xmlUrl="https://www.postgresql.org/news.rss"
             zulip:channel="infra" zulip:topic="{feed}" zulip:interval="15"
             zulip:auth="none"/>
    <outline type="rss" text="Jenkins" xmlUrl="https://ci.example.org/rssLatest"
             zulip:channel="builds" zulip:topic="Jenkins" zulip:interval="5"
             zulip:auth="basic" zulip:username="ci-reader"/>
    <outline type="rss" text="GitLab" xmlUrl="https://gitlab.example.org/a.atom?feed_token=…"
             zulip:channel="dev" zulip:topic="{author}" zulip:interval="30"
             zulip:auth="header" zulip:headerName="PRIVATE-TOKEN"/>
  </body>
</opml>
```

- The export **never** contains a password, header token or any encrypted value (FR-045, SC-005).
- The export contains full addresses, including query-string tokens. Only administrators
  can download it (FR-035 allows addresses in exports).
- `on_company_network` is **not** exported. Import never sets it (FR-046).

## Import rules

- Input is parsed with `defusedxml.ElementTree`. It is limited to ≤1 MB and ≤500 outlines.
  Nested outlines (feed-reader folders) are walked recursively.
- Each `<outline>` with a non-empty `xmlUrl` becomes one feed. The rest are skipped with
  `no_address`.
- Channel matching: the `zulip:channel` attribute, matched case-insensitively against
  non-archived channels in the realm. If it's missing or unmatched, the feed goes to
  `fallback_channel_id`. The importer must be able to post in the target channel. Otherwise
  the outline is skipped with `cannot_post`.
- Missing Zulip attributes: name = `text` or `title`; topic = `{feed}`; interval = 15;
  auth = none.
- `zulip:auth` set to `basic` or `header` → the feed is created with
  `paused_reason=needs_credentials`.
- The importing administrator is the creator. Every created feed has `first_fetch_pending=True`.
- Each created feed writes a `CHANNEL_FEED_CREATED` audit log entry and sends an `add` event.
- The response summary is in [rest-api.md](./rest-api.md#post-channel_feedsopml-ga).
