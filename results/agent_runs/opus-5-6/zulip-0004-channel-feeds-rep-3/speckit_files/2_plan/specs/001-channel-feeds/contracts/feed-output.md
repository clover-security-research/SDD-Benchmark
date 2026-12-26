# Contract: Feed Links and Documents

## Address

```text
GET https://<org>/feed/<narrow path>.<atom|json>[?u=<user id>&sig=<signature>]
```

- `GET` and `HEAD` only. No cookies are read or set, and session or API credentials are ignored.
- `<narrow path>` uses Zulip's narrow URL encoding: `<operator>/<operand>` pairs, with `-` before a negated operator.
- `sig` is 64 lowercase hexadecimal characters: HMAC-SHA256 with the user's secret over `<user id>:<narrow path>`.
- Both `u` and `sig` make a personal link. Neither makes an unsigned link. One without the other is invalid.

## Responses

| Situation                                                                                                                  | Response                                      |
| -------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------- |
| Valid, content unchanged (`If-None-Match`)                                                                                 | 304, no body                                  |
| Valid                                                                                                                      | 200 with the document                         |
| Valid signature, owner lost access, or the target is gone                                                                  | 200, valid feed, no items, title "Zulip feed" |
| Valid, nothing matches                                                                                                     | 200, valid feed, no items                     |
| Bad signature, malformed path, unknown, deactivated or other-organization user, deactivated organization, feature disabled | 404                                           |
| Unsigned, and not web-public now for any reason                                                                            | 404                                           |
| Over the rate limit                                                                                                        | 429 with `Retry-After`                        |

Every 404 has the same status, headers and body. A 304 is only sent after access has been evaluated for that request.

## Headers

| Header            | Personal                                                                        | Unsigned      |
| ----------------- | ------------------------------------------------------------------------------- | ------------- |
| `Content-Type`    | `application/atom+xml; charset=utf-8` or `application/feed+json; charset=utf-8` | Same          |
| `ETag`            | Weak                                                                            | Weak          |
| `Cache-Control`   | `private, no-cache`                                                             | `no-cache`    |
| `X-Robots-Tag`    | `noindex`                                                                       | Not sent      |
| `Referrer-Policy` | `no-referrer`                                                                   | `no-referrer` |

## Content

Up to 50 messages, newest first.

| Meaning                                        | Atom                           | JSON Feed 1.1                       |
| ---------------------------------------------- | ------------------------------ | ----------------------------------- |
| View name                                      | `feed/title`                   | `title`                             |
| View in Zulip                                  | `link rel="alternate"`         | `home_page_url`                     |
| This feed (unsigned only)                      | `link rel="self"`              | `feed_url`                          |
| Stable identifier                              | `entry/id`                     | `items[].id`                        |
| Item title: channel and topic, or conversation | `entry/title`                  | `items[].title`                     |
| Link to the message                            | `entry/link`                   | `items[].url`                       |
| Rendered content                               | `entry/content type="html"`    | `items[].content_html`              |
| Sender                                         | `entry/author/name`            | `items[].authors[].name`            |
| Avatar                                         | `media:thumbnail` in the entry | `items[].authors[].avatar`          |
| Sent                                           | `entry/published`              | `items[].date_published`            |
| Edited, or sent                                | `entry/updated`                | `items[].date_modified` (if edited) |

- All links are absolute. Uploaded files are links that require login; no temporary or signed file address is included.
- A sender the owner may not see has the same placeholder name and avatar as in the app.
- An item's identifier does not change when its message moves, so readers do not show it again.
- Personal documents contain neither the signature nor the user's ID.

## Side effects

None on message state: no read flags, presence or session. The server may reactivate a soft-deactivated owner so the content is complete, and it counts the request in analytics.
