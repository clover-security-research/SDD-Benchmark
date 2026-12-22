# Contract: Feed Link Endpoint (served to external feed readers)

This is a public HTTP interface that doesn't use a session. It's implemented in
`zerver/views/channel_feed_links.py` and routed from `zproject/urls.py` outside `/api/v1`.

## URL

```
GET https://<org host>/feed/<narrow path>.atom[?u=<user id>&sig=<signature>]
GET https://<org host>/feed/<narrow path>.json[?u=<user id>&sig=<signature>]
```

- `<narrow path>` is exactly the part after `#narrow/` in the web app URL, for example
  `channel/9-design/topic/launch/with/4821`, `is/mentioned`, `is/starred`, `dm/12-raj`,
  `search/release%20notes`.
- Allowed operators are `channel`, `topic`, `with`, `is` (`mentioned`, `starred`, `dm`), `dm`,
  `dm-including`, `sender` and `search`. Anything else gives a 404.
- `sig = base64url_nopad(HMAC_SHA256(key=user.feed_link_secret, msg="<realm_id>:<user_id>:<narrow path>"))[:32]`.
  It's verified with `hmac.compare_digest` against the path **as received**, before
  percent-decoding.

## Responses

| Condition | Status | Body |
|---|---|---|
| `CHANNEL_FEEDS_ENABLED=False`, `realm.enable_feed_links=False`, realm deactivated, unknown/deactivated user, bad `sig`, `u` without `sig` or vice versa, disallowed operator | **404** | Standard Zulip 404 page (identical for every reason) |
| Unsigned link, and the narrow isn't a web-public channel/topic, or the realm doesn't allow web-public access | **404** | Same |
| Valid, and the reader can access the narrow | **200** | Atom 1.0 or JSON Feed 1.1 with up to 50 newest messages, newest first |
| Valid signature, but the user can no longer access the narrow, or the channel/user no longer exists | **200** | Valid feed with **one** informational entry, `id` `tag:<host>,2026:feed-access-lost/<sha256(narrow)[:16]>`, title "You no longer have access to this view", and no messages (FR-034) |
| `If-None-Match` matches the current ETag | **304** | Empty |
| Rate limit (`api_by_ip` for unsigned; `api_by_user` for signed) exceeded | **429** | Standard |

### Headers

- `Content-Type: application/atom+xml; charset=utf-8`, or `application/feed+json; charset=utf-8`
- `ETag: W/"<32 hex>"`
- `Cache-Control: private, max-age=300` (signed), or `public, max-age=300` (unsigned)
- `X-Robots-Tag: noindex`
- `Referrer-Policy: no-referrer`

## Atom document shape

```xml
<feed xmlns="http://www.w3.org/2005/Atom">
  <id>tag:example.zulipchat.com,2026:feed/<sha256(normalized narrow)[:16]></id>
  <title>#design &gt; launch – Example Org</title>
  <link rel="alternate" href="https://example.zulipchat.com/#narrow/channel/9-design/topic/launch"/>
  <link rel="self" href="<request URL>"/>
  <updated>2026-12-12T09:30:00Z</updated>
  <entry>
    <id>tag:example.zulipchat.com,2026:message/4821</id>
    <title>#design &gt; launch</title>
    <link rel="alternate" href="https://example.zulipchat.com/#narrow/channel/9-design/topic/launch/near/4821"/>
    <author><name>Raj Patel</name><uri>…avatar url…</uri></author>
    <published>2026-12-12T09:30:00Z</published>
    <updated>2026-12-12T09:31:10Z</updated>   <!-- last_edit_time if edited -->
    <content type="html">&lt;p&gt;rendered message HTML…&lt;/p&gt;</content>
  </entry>
</feed>
```

An author `<email>` is included only if the reader could see that sender's email in the app.
Unsigned feeds never include it.

## JSON Feed 1.1 shape

```jsonc
{
  "version": "https://jsonfeed.org/version/1.1",
  "title": "#design > launch – Example Org",
  "home_page_url": "https://example.zulipchat.com/#narrow/channel/9-design/topic/launch",
  "feed_url": "<request URL>",
  "items": [
    {"id": "tag:example.zulipchat.com,2026:message/4821",
     "url": "https://example.zulipchat.com/#narrow/channel/9-design/topic/launch/near/4821",
     "title": "#design > launch",
     "content_html": "<p>…</p>",
     "date_published": "2026-12-12T09:30:00Z",
     "date_modified": "2026-12-12T09:31:10Z",
     "authors": [{"name": "Raj Patel", "avatar": "https://…"}]}
  ]
}
```

## Guarantees

1. Access is evaluated on **every** request through `fetch_messages`/`access_narrow`, before any
   cache read (FR-033, SC-007).
2. Personal narrows are never served from another user's cache entry (research R9).
3. Topic links that contain `with/<id>` follow the topic through moves and renames, and channel
   links use channel IDs (FR-031, FR-034).
4. Links never expose `feed_link_secret`. Only the server issues signatures (`POST /feed_links`).
