# Contract: Feed-link endpoint

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R-11, R-12, R-13, R-15, R-16)

This is the one endpoint in the feature that returns message content without
a login. It is served by `zerver/views/feed_links.py` and is not under
`/api/v1` or `/json`.

## Request

```text
GET https://<organization host>/feed/<view path>.<format>[?u=<user id>&sig=<signature>]
```

- `<view path>`: the part of the view's app URL after `#narrow/`, in the
  app's own encoding. Examples: `channel/12-engineering`,
  `channel/12-engineering/topic/releases/with/3456`, `is/mentioned`,
  `is/starred`, `dm/9,17-group`, `search/outage`.
- `<format>`: `atom` (Atom 1.0) or `json` (JSON Feed 1.1) (FR-041).
- With `u` and `sig`: a signed link for one user and one view.
- With neither: a public link, valid only for a web-public channel or topic.
- With only one of them: treated as a link that does not exist.

Only `GET` and `HEAD`. No cookies or session are read or set, and no other
credential (API key, session) is accepted in place of `sig` (FR-054).

## Order of processing

1. Feature on for the server (FR-062) and organization active; else **404**.
2. Rate limit by requesting address (FR-053); else **429**.
3. Parse the path. Unparseable: **404**.
4. **Signed**: look up user `u` in this organization; require active,
   non-bot, organization setting `enable_signed_feed_links` on (FR-055);
   compute the expected signature (always, with a dummy key if any earlier
   check failed) and compare in constant time. Any failure: **404**.
   **Public**: require logged-out access to be allowed for the organization
   and the view to be a channel or channel-plus-topic view; else **404**.
5. Rate limit by link (FR-053); else **429**.
6. Run the access-checked message query as that user (or as a logged-out
   visitor) (FR-044, FR-050). This step happens on every request.
7. Compare the result's fingerprint with `If-None-Match`: **304** if equal.
8. Otherwise return the document, from a stored copy if one exists for this
   exact user (or public view), view, format and fingerprint (FR-051):
   **200**.

Every **404** above has an identical status, headers and body, and takes the
same code path as far as practical, so the response does not show whether the
user exists, is deactivated, or the signature was wrong (FR-043).

After step 4 succeeds, nothing returns an error because of the view: a
channel that no longer exists, that the user can no longer see, or a view
with no messages all produce **200** with a valid feed and zero entries
(FR-045).

## Signature

```text
sig = base64url( HMAC-SHA-256( key = user's feed-link secret,
                               msg = "v1" | realm id | user id | canonical view ) )
```

- The canonical view is derived by the server from the parsed path: operator
  names normalised, channels reduced to their ID, terms in a fixed order.
  The channel's name slug and the format suffix are not part of it.
- Valid for exactly one user and one view. Changing `u`, any part of the
  view, or `sig` invalidates it.
- The secret is held only in `UserFeedLinkSecret`. It is never sent to a
  client. Links are produced only by `POST /feed_links`
  ([rest-api.md](./rest-api.md)).

## Response

Headers:

| Header | Signed | Public |
|--------|--------|--------|
| `Content-Type` | `application/atom+xml; charset=utf-8` or `application/feed+json; charset=utf-8` | same |
| `Cache-Control` | `private, no-cache` (FR-052) | `no-cache` |
| `ETag` | fingerprint of the access-checked result | same |
| `Referrer-Policy` | `no-referrer` | same |
| `X-Robots-Tag` | `noindex` | `noindex` |

Body: the 50 newest messages in the view that the user can see now, newest
first (FR-048). Per message:

| Element | Atom | JSON Feed |
|---------|------|-----------|
| Stable identifier | `id` (message link) | `id` |
| Link to the message in Zulip | `link rel="alternate"` | `url` |
| Rendered content | `content type="html"` | `content_html` |
| Sender name | `author/name` | `authors[0].name` |
| Sender avatar | `author` extension element | `authors[0].avatar` |
| Sent time | `published` | `date_published` |
| Last edit time | `updated` | `date_modified` |
| Title | channel > topic, or the conversation's participants | `title` |

Not included: email addresses, reactions, read state, any other user's data,
and anything the app's message API would not give this user. Links to
uploaded files are ordinary Zulip URLs that require login (FR-048).

Feed-level title and link name the view only when the user can currently see
it; otherwise they are generic.

## What must not happen (each needs a test)

- A response containing a message the link's user could not fetch from
  `GET /messages` with the same view at that moment (SC-006). Covered for
  every view kind, and after: unsubscribe from a private channel, guest
  removed, channel made private, channel archived, protected-history
  channel, user deactivated, organization deactivated, secret reset, signed
  links turned off.
- A stored copy rendered for one user returned to another (SC-007); in
  particular for `is/mentioned`, `is/starred` and direct-message views, whose
  paths are the same text for every user.
- A public link returning anything from a channel that is not web-public
  now, or when logged-out access is off (FR-050).
- A different response for "wrong signature", "unknown user" and
  "deactivated user".
- The signature or the secret appearing in a log line, an error report or an
  analytics row (FR-070).
- A session cookie or login resulting from a feed-link request (FR-054).
