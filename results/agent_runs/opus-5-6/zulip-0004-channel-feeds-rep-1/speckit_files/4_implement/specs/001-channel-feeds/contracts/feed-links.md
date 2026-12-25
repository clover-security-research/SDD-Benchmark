# Contract: Feed Links

Served by `zerver/views/feed_links.py` at `/feed/<path>.atom` and `/feed/<path>.json`, `GET` and `HEAD` only, without a session, outside `rest_dispatch`.

## Path grammar

```text
path      = term *("/" term)
term      = ["-"] operator "/" operand
          | "empty-topic"
```

| View | Path |
|---|---|
| Channel | `channel/12` |
| Topic | `channel/12/topic/lunch/with/3456` |
| General chat topic | `channel/12/empty-topic/with/3456` |
| Mentions, starred | `is/mentioned`, `is/starred` |
| Direct messages | `dm/10,14` (sorted IDs, including the owner) |
| Search | `channel/12/sender/10/search/budget` |

Channels and users are always IDs. Operands use `encode_hash_component`, so a path contains only letters, digits and `-_~.,/`. There are no `%` signs and no empty segments. Operators are those of `NarrowBuilder`; `near` is dropped. Paths over 1,500 characters are refused when the link is created. A path that is not in canonical form is not found, so each view has one address.

## Signature

`sig = hex(HMAC-SHA256(user_secret, "feed-link-v1\n" + realm_id + "\n" + user_id + "\n" + path_with_extension))`

## Order of processing

1. Feature available, realm found and active. Otherwise 404.
2. With `u` or `sig`: load the user in this realm (dummy secret if none), compare in constant time, then require active and not a bot. Any failure: count against the IP limit, then 404.
3. Rate limit: `feed_link_by_user` (60/min) if signed, `feed_link_by_ip` (300/min) if not. Exceeded: 429.
4. Without both parameters: only a channel or topic path, in an organization with web-public access, for a channel that is web-public now. Otherwise 404.
5. Reactivate a soft-deactivated user, then fetch messages as that user or as a spectator (R11). Lost access or a missing view: the empty feed for signed links.
6. Compute the fingerprint. Matching `If-None-Match`: 304. Otherwise cached or newly built document.

No earlier step may return content or 304. All 404 responses have the same status, headers and body.

## Response

| Header | Signed | Unsigned |
|---|---|---|
| `Cache-Control` | `private, no-cache` | `no-cache` |
| `ETag` | fingerprint | fingerprint |
| `X-Robots-Tag` | `noindex, nofollow` | — |
| `Referrer-Policy` | `no-referrer` | `no-referrer` |

`Content-Type` is `application/atom+xml; charset=utf-8` or `application/feed+json; charset=utf-8`. No cookies are set. The request does not update presence, user activity or read state.

## Content

- At most 50 messages, newest first.
- Each has: a stable ID (`tag:` URI from realm and message ID), message link, sender name and avatar as Zulip shows them to this user, sent and edited times, and rendered HTML with absolute links.
- Uploaded files are links to the normal URLs and need normal access. Reuse the helpers in `email_notifications.py` that make URLs absolute, replace inline images and flatten spoilers; move them to a shared module first.
- Characters not allowed in XML 1.0 are removed.
- The title names the view using only what the user can currently see. The self link has no `u` or `sig`.
- **Empty feed**: title "Zulip", no entries, and an ID derived only from the path. It is the same whether access was lost, or the channel was deleted or never existed.

## Which changes break a link

| Change | Result |
|---|---|
| Channel or topic renamed, topic moved to a readable channel, channel archived | Continues |
| Name, email, password or settings changed | Continues |
| Unsubscribed or removed, view gone | Empty; fills again if access returns |
| Reset, deactivated user or organization, feature off | 404 |
| Web-public channel made non-public | 404 for the unsigned link; signed links follow the user's access |
