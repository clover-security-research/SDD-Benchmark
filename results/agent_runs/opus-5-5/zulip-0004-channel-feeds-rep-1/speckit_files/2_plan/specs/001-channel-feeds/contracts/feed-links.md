# Contract: Feed links (feeds out)

Design rationale: [research.md R11–R13](../research.md#r11-feed-links-signing-narrow-parsing-message-selection).

## 1. Generating a link — `POST /json/feed_links` (also `/api/v1/feed_links`)

Authenticated. Body: `narrow_path` (string; the part after `#narrow/`
in a web app URL, e.g. `channel/5-ward-7/topic/handover/with/1234`).

Response:

```json
{
  "result": "success",
  "url": "https://org.zulip.example/feed/channel/5-ward-7/topic/handover/with/1234.atom?u=42&sig=3q2-7wAAAAAAAAAAAAAAAA",
  "anonymous_url": "https://org.zulip.example/feed/channel/5-ward-7.atom"
}
```

- `url` is always returned for a parseable `narrow_path` (FR-032 — the
  client only offers the menu item for views the user can open; the
  server doesn't refuse to sign, since contents are access-checked on
  every fetch anyway).
- `anonymous_url` is present only when the narrow is a channel or
  channel+topic view of a channel that is currently web-public and
  `realm.allow_web_public_streams_access()` (FR-040).
- JSON Feed: replace `.atom` with `.json`; the signature does not
  cover the suffix.

## 2. URL format (FR-033)

```text
https://<realm host>/feed/<narrow path>.atom?u=<user id>&sig=<signature>
https://<realm host>/feed/<narrow path>.json?u=<user id>&sig=<signature>
https://<realm host>/feed/<narrow path>.atom              (anonymous)
```

- `<narrow path>`: as in the web app's `#narrow/` fragment, using
  Zulip's hash encoding (`.`-escaping; see `hash_util.ts` /
  `zerver/lib/url_encoding.py`). Parsed with
  `zerver/lib/url_decoding.parse_narrow_url`.
- `sig` = base64url-no-pad( first 16 bytes of
  HMAC-SHA256(key = user.feed_link_secret,
  msg = "zulip-feed-link" ‖ 0x00 ‖ "v1" ‖ 0x00 ‖ ascii(user_id) ‖ 0x00 ‖ utf8(narrow_path)) ).
- Topic views include `with/<message_id>` so they follow moves.

## 3. Serving — `GET /feed/<narrow path>.(atom|json)`

No session; any cookie is ignored (FR-035). Not under `/json` or
`/api`. CSRF-exempt GET. Response headers:

| Header | Value |
|---|---|
| `Content-Type` | `application/atom+xml; charset=utf-8` or `application/feed+json; charset=utf-8` |
| `Cache-Control` | `private, max-age=300` (signed), `public, max-age=300` (anonymous) |
| `ETag` | strong, hash of body |
| `X-Robots-Tag` | `noindex` |
| `Referrer-Policy` | `no-referrer` |

`If-None-Match` matching the current ETag → `304` with no body.

### Status codes

| Situation | Response |
|---|---|
| Valid signature, active user & realm | `200` feed (possibly empty) |
| Bad/missing `sig`, unknown `u`, user in another realm, deactivated user, deactivated realm, reset secret | `404` with a fixed, identical body (FR-038) |
| Anonymous link for a narrow that is not currently a web-public channel/topic, or spectator access off | `404`, same body |
| Narrow unparseable / refers to missing objects, with valid signature | `200` empty feed (Edge Cases) |
| Rate limit (`feed_links_by_ip`) | `429` with `Retry-After` |

The signature check happens before any database lookup that could
reveal whether a narrow's objects exist.

### Message selection (FR-036)

Equivalent to `GET /messages` with `anchor=newest`, `num_before=50`,
`num_after=0`, the parsed narrow, and the linked user (or spectator for
anonymous links), using `zerver/lib/narrow.fetch_messages` and
`zerver/lib/message.messages_for_ids`. Muting, guest restrictions and
protected history apply exactly as in the web app. `near`/`id`
operators are dropped; `with` is resolved to the message's current
conversation.

### Atom 1.0 body

```xml
<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <id>tag:org.zulip.example,2026:feed/channel/5-ward-7/topic/handover/with/1234</id>
  <title>#ward-7 › handover – Org name</title>
  <link rel="alternate" href="https://org.zulip.example/#narrow/channel/5-ward-7/topic/handover/with/1234"/>
  <link rel="self" href="(the requested URL)"/>
  <updated>2026-12-12T08:00:00Z</updated>
  <icon>(realm icon URL)</icon>
  <entry>
    <id>tag:org.zulip.example,2026:message/1240</id>
    <title>Raj Patel in #ward-7 › handover</title>
    <link rel="alternate" href="(message_link_url)"/>
    <author><name>Raj Patel</name><uri>(avatar URL)</uri></author>
    <published>…</published>
    <updated>(last edit time or send time)</updated>
    <content type="html">(rendered_content, absolute URLs)</content>
  </entry>
</feed>
```

Entries newest first, at most 50. Sender display respects the
user's/realm's name and email visibility rules (the same dicts the web
app receives). The `<title>` uses the channel/topic name at request
time.

### JSON Feed 1.1 body

```json
{
  "version": "https://jsonfeed.org/version/1.1",
  "title": "#ward-7 › handover – Org name",
  "home_page_url": "https://org.zulip.example/#narrow/…",
  "feed_url": "(the requested URL)",
  "icon": "(realm icon URL)",
  "items": [
    {
      "id": "1240",
      "url": "(message_link_url)",
      "title": "Raj Patel in #ward-7 › handover",
      "content_html": "(rendered_content)",
      "date_published": "2026-12-12T08:00:00Z",
      "date_modified": "…",
      "authors": [{"name": "Raj Patel", "avatar": "(avatar URL)"}]
    }
  ]
}
```

Reactions are not included (spec Assumptions).

## 4. Reset — `POST /json/users/me/feed_links/reset`

Authenticated, no params. Rotates `feed_link_secret`, writes
`USER_FEED_LINKS_RESET` audit entry (FR-039). Response
`{"result": "success"}`. Existing links then return `404`.
