# Contract: OPML export and import

Feeds are exported and imported as OPML 2.0 (FR-042, FR-043). Export is standard OPML, so other feed readers can
read the file. Zulip-specific details are carried as attributes that other readers ignore.

Implemented in `zerver/lib/channel_feeds/opml.py`. Parsing uses `defusedxml` (no DTDs or entities). Writing uses
the standard library XML writer with escaping. Tests: `zerver/tests/test_channel_feeds_opml.py`.

## Export

Content type `text/x-opml` or `application/xml`, with a `Content-Disposition` attachment name based on the
organization name (no secrets in the name).

```xml
<?xml version="1.0" encoding="UTF-8"?>
<opml version="2.0">
  <head>
    <title>Channel feeds for <organization name></title>
    <dateCreated>2026-12-24T12:00:00Z</dateCreated>
  </head>
  <body>
    <outline type="rss" text="Example build log"
             xmlUrl="https://example.com/builds.atom"
             zulipChannel="builds" zulipTopic="{feed}"
             zulipIntervalMinutes="15" zulipAuthType="basic" zulipUsername="ci-bot"/>
    <outline type="rss" text="Wiki changes"
             xmlUrl="https://wiki.internal.example/changes.json"
             zulipChannel="docs" zulipTopic="Wiki"
             zulipIntervalMinutes="60" zulipAuthType="none"/>
  </body>
</opml>
```

| Attribute | Required | Meaning |
|---|---|---|
| `text` | yes | Feed name (FR-042) |
| `xmlUrl` | yes | Feed address (FR-042) |
| `type` | yes | Always `rss` (the OPML convention for feed subscriptions, including Atom and JSON Feed) |
| `zulipChannel` | yes | Channel name at export time (FR-042) |
| `zulipTopic` | yes | Topic template (FR-042) |
| `zulipIntervalMinutes` | yes | 5, 15, 30 or 60 (FR-042) |
| `zulipAuthType` | yes | `none`, `basic`, `header_token` (FR-042) |
| `zulipUsername` | when auth is basic | Username only (FR-042, FR-028) |
| `zulipHeaderName` | when auth is header_token | Header name only |

**Never exported**: passwords, tokens, header values, the encrypted secret, feed-link secrets, or the feed's
internal ids. A test checks each secret value in the database is absent from the file (SC-006).

**Ordering**: entries are sorted by channel name, then feed name, so diffs between exports are readable.

## Import

`POST /api/v1/channel_feeds/opml` with the file and a fallback channel and topic. Owners and administrators only.

Matching rules (FR-043):

1. An entry whose `zulipChannel` equals the name of a channel the importer can see goes to that channel. The topic
   is `zulipTopic` if present, otherwise the feed's title.
2. Any other entry, including a non-Zulip OPML entry with no `zulip*` attributes, goes to the fallback channel and
   fallback topic chosen at import time.
3. Names are compared exactly after Unicode NFC normalisation. If two visible channels share the same name, the
   entry goes to the fallback channel and the summary says why.
4. `zulipIntervalMinutes` outside {5, 15, 30, 60} becomes 15. A missing value becomes 15.
5. Entries with an `xmlUrl` that is not `http` or `https` are skipped and listed in the summary.

Authentication rules (FR-044):

- An entry with `zulipAuthType` of `basic` or `header_token` is created **paused** with
  `pause_reason = awaiting_secret` and no secret. It appears in `paused_awaiting_secret` in the summary.
- Its username or header name is kept, so the owner only needs to enter the secret.
- Entries with `none` are created active. Their first fetch follows the normal first-fetch rule (three newest items
  posted, the rest recorded; FR-006).

Import is all-or-nothing per file: if the XML is not well formed, nothing is created and the error explains where the
parse failed. Entries that fail validation are skipped one by one and listed; they do not abort the import.

Each created feed produces the usual `RealmAuditLog` event (FR-047).

## Summary shape

```json
{
  "result": "success",
  "created": [{"feed_id": 12, "name": "Wiki changes", "channel": "docs"}],
  "paused_awaiting_secret": [{"feed_id": 13, "name": "Example build log"}],
  "fallback_used": 1,
  "skipped": [{"name": "Broken", "reason": "The address must start with http:// or https://."}]
}
```

## Compatibility

- The file is OPML 2.0 (`<opml version="2.0">`), which is what FR-042 requires.
- Readers that do not know the `zulip*` attributes still see a valid list of subscriptions with names and addresses.
- Import accepts OPML 1.0 and 2.0 documents. Only the `outline` elements with an `xmlUrl` are read; nested groups are
  flattened.
