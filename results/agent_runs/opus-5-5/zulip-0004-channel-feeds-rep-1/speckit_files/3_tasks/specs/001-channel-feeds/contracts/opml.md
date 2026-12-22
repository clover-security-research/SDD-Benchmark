# Contract: OPML export/import (GA)

Endpoints: see [incoming-feeds-api.md](./incoming-feeds-api.md).

## Export (OPML 2.0)

```xml
<?xml version="1.0" encoding="utf-8"?>
<opml version="2.0" xmlns:zulip="https://zulip.com/opml/1">
  <head>
    <title>Org name channel feeds</title>
    <dateCreated>Sat, 12 Dec 2026 08:00:00 GMT</dateCreated>
  </head>
  <body>
    <outline type="rss" text="IT news" title="IT news"
             xmlUrl="https://news.example.com/feed?token=•••"
             zulip:channel="announcements" zulip:topic="{feed}"
             zulip:interval="15" zulip:authType="header"
             zulip:headerName="PRIVATE-TOKEN"/>
  </body>
</opml>
```

- One `<outline>` per feed; no secrets (FR-044, FR-024); `xmlUrl` is the
  redacted address (FR-026). `zulip:username` is present for Basic auth.
- `zulip:companyNetwork` is **not** exported (imports never set it).

## Import

- Parsed with `defusedxml` (entity/external-entity constructs rejected,
  FR-045). Nested outlines (reader folders) are flattened; any outline
  with an `xmlUrl` is a feed.
- Channel: `zulip:channel` matched by exact name (case-insensitive, as
  `get_realm_stream`), else `fallback_channel_id`. FR-005 is checked for
  the importer on each target; failures are per-entry errors.
- Defaults for missing attributes: name = `text`/`title`/host, topic
  `{feed}`, interval 15, auth none.
- Created with importer as creator; `is_company_network=False`;
  paused with `needs_secret` if `zulip:authType` ≠ none or `xmlUrl`
  contains the hidden-value marker `•••`; `posted_initial_items=False`
  so FR-008 applies on first fetch.
- Limits: 1 MB file, 500 outlines; duplicate (same url+channel+topic as
  an existing feed) → per-entry `"status": "skipped"`.
