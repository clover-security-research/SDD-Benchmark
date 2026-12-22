# Contract: Feed links (outbound feeds for feed readers)

**Feature**: `001-channel-feeds` | View: `zerver/views/narrow_feeds.py:serve_narrow_feed` |
Route: `zproject/urls.py` (non-API, no session).

## URL

```
GET|HEAD https://<realm host>/feed/<narrow_path>.atom?u=<user_id>&sig=<signature>
GET|HEAD https://<realm host>/feed/<narrow_path>.json?u=<user_id>&sig=<signature>
GET|HEAD https://<realm host>/feed/<narrow_path>.(atom|json)            # web-public only
```

- `narrow_path`: the same path the web app uses after `#narrow/`, for example
  `channel/9-design/topic/handover`, `is/mentioned`, `is/starred`, `dm/8,12-group`,
  `search/postgres`, or `channel/9-design/topic/handover/with/1234`. It is parsed with
  `zerver/lib/url_decoding.py:parse_narrow_url("#narrow/" + narrow_path)`.
- `signature`: `base64url_nopad(HMAC-SHA256(UserFeedLinkKey.secret, f"{u}:{canonical_narrow_path}"))`,
  compared with `hmac.compare_digest`.

## Response matrix

| Situation | Status | Body |
|---|---|---|
| Valid signature, user active, realm active, feature available | 200 | Feed (may be empty) |
| `If-None-Match` matches the current ETag | 304 | — |
| Signature missing/invalid, `u` not in realm, user deactivated, no key row, realm deactivated, feature disabled, unparseable narrow, unknown channel id/user | 404 | Identical generic body for all cases (FR-038) |
| No `u`/`sig`, narrow is web-public, realm allows web-public access | 200 | Feed |
| No `u`/`sig`, otherwise | 404 | Same generic body |
| Method other than GET/HEAD | 405 | — |
| User lost access to the narrow | 200 | Valid feed without inaccessible messages (FR-039) |

The view never sets a session cookie and never redirects to login.

## Headers

- `Content-Type: application/atom+xml; charset=utf-8` or `application/feed+json; charset=utf-8`
- `ETag: "<sha256 of body>"`
- `Cache-Control: private, max-age=300` (signed) / `public, max-age=300` (unsigned)
- `X-Robots-Tag: noindex` for signed links
- `Referrer-Policy: no-referrer`

## Content (FR-041)

Up to the 50 newest messages the user can access, newest first, from
`zerver/lib/narrow.py:fetch_messages`.

**Atom 1.0** feed-level fields: `id` = canonical feed URL without `u`/`sig`; `title` = the
narrow's title as shown in the web app (for example "#design > handover", "Mentions",
"Starred messages", "Search: postgres"); `link rel=alternate` = `https://<host>/#narrow/<path>`;
`updated` = the newest message's time, or `now` if there are none.

Per entry:

| Atom element | JSON Feed 1.1 key | Source |
|---|---|---|
| `id` = `tag:<host>,2026:message/<id>` | `id` | message id |
| `title` | `title` | `"<sender> in #<channel> > <topic>"` or `"<sender> (direct message)"` |
| `content type="html"` | `content_html` | `rendered_content`, with relative URLs made absolute |
| `author/name` | `authors[0].name` | sender full name |
| `author/uri` + `link rel="related"` (avatar) | `authors[0].avatar` | absolute avatar URL |
| `published` | `date_published` | message `date_sent` (RFC 3339) |
| `updated` | `date_modified` | `last_edit_time`, or `date_sent` |
| `link rel="alternate"` | `url` | `message_link_url` |

JSON Feed top level:
`{"version":"https://jsonfeed.org/version/1.1","title":…,"home_page_url":…,"feed_url":<url without u/sig>,"items":[…]}`.

## Caching (FR-044)

See research R13. Cache key audiences are `public`, `channel` (a public channel with public
history, non-guest reader, access checked on every request), and
`user:{id}:{key_version}`. TTL is 300 s. Edits and deletions show up when the TTL expires.
`key_version` changes on reset, so cached entries from before a reset are never served to
new links. Reset also makes old signatures fail.
