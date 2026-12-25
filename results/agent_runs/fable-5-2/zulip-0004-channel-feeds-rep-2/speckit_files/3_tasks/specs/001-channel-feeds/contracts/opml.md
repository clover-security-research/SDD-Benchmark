# Contract: OPML export and import (GA)

**Feature**: [../spec.md](../spec.md) (User Story 7, FR-056 – FR-060) | **Research**: [../research.md](../research.md) (R-18)

## Export

OPML 2.0. One `outline` per feed:

```xml
<opml version="2.0" xmlns:zulip="https://zulip.com/ns/opml">
  <head><title>Channel feeds</title></head>
  <body>
    <outline type="rss" text="Release notes" title="Release notes"
             xmlUrl="https://example.com/releases.atom"
             zulip:channel="engineering" zulip:topic="{feed}"
             zulip:interval="15" zulip:auth="none"/>
  </body>
</opml>
```

| Attribute | Content |
|-----------|---------|
| `text`, `title` | Feed name |
| `xmlUrl` | Feed address |
| `zulip:channel` | Channel name |
| `zulip:topic` | Topic template |
| `zulip:interval` | 5, 15, 30 or 60 |
| `zulip:auth` | `none`, `basic` or `header_token` |

Never present: usernames, passwords, tokens, header names, header values
(FR-056), the company-network mark, creator, fetch state.

Written with an XML writer so that names and addresses are escaped. The
namespace URI is a proposal.

## Import

Accepts the format above and plain OPML from feed readers (outlines with
`xmlUrl`, possibly nested in folders). Unknown attributes are ignored.

| Rule | Requirement |
|------|-------------|
| Parsed with the safe parser; DTDs, entities and external references refused | FR-060 |
| File size and entry count capped; over the cap, the whole file is refused | FR-060 |
| Channel matched by `zulip:channel` name, else the channel chosen at import | FR-057 |
| Each entry validated exactly as `POST /channel_feeds` by the importing user | FR-058 |
| `zulip:auth` other than `none`: created paused, `needs_credentials` | FR-059 |
| Any company-network attribute in the file is ignored | FR-059 |
| Organization feed limit applies | FR-010 |
| No backlog: each feed's first fetch posts only the three newest items | FR-060 |
| Invalid entries are skipped and reported; a malformed file creates nothing | FR-058, FR-060 |

Result: `{created, skipped: [{title, reason}]}`. One audit record for the
import with the count created (FR-068).
