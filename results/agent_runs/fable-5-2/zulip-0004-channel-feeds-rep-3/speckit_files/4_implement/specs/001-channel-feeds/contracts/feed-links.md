# Contract: Feed links (public HTTP interface)

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R14–R17)

Feed links are fetched by feed readers with no Zulip session. They are
not part of `/api/v1`.

## Address

```text
GET https://<organization host>/feed/<view path>.<format>?u=<user id>&sig=<signature>
GET https://<organization host>/feed/<view path>.<format>            (web-public views only)
```

- `<view path>`: the view's address in the web app without the leading
  `#narrow/`, for example `channel/12-design`,
  `channel/12-design/topic/release.20notes`, `is/mentioned`,
  `is/starred`, `dm/9,15-group`, `search/outage`.
- `<format>`: `atom` (Atom 1.0) or `json` (JSON Feed 1.1). The same
  `u` and `sig` work for both.
- `u`: numeric user id. `sig`: URL-safe base64 HMAC-SHA256 issued by
  `POST /users/me/feed_links`. Clients never compute it.
- `HEAD` is supported; other methods are refused.

## Processing order (normative)

1. Per-IP rate limit.
2. Feature availability for server and organization.
3. Parse the view path and reduce it to its canonical form.
4. Signed request: load user and secret, verify `sig` in constant time,
   require active user and active organization; then per-user rate
   limit. Unsigned request: require the organization to allow
   web-public access and the view to be a channel or channel-and-topic
   view of a channel that is web-public **now**.
5. Decide what this reader can see in the view **now**.
6. Only then look up prepared content or evaluate `If-None-Match`.

Nothing from steps 5–6 (including `304 Not Modified`) is returned if
steps 1–4 fail.

## Responses

| Case | Status | Body |
|---|---|---|
| Reader can see the view | 200 | feed with up to 50 newest messages, newest first |
| Signed, valid, but reader can no longer see the view's channel | 200 | valid feed with no messages from the view and one notice entry |
| Valid request, reader's validator matches | 304 | empty |
| Any failure in steps 2–4 (unknown user, bad or missing signature, malformed or unsupported view, deactivated user or organization, unsigned request for a view that is not web-public, feature unavailable) | 404 | one fixed body, identical in every case |
| Rate limited | 429 | fixed body, `Retry-After` |

The 404 response is byte-for-byte the same for all failure causes and
does not depend on whether the user, channel or topic exists.

## Headers on success

- `Content-Type`: `application/atom+xml; charset=utf-8` or
  `application/feed+json; charset=utf-8`.
- `ETag`: hash of the body.
- `Cache-Control`: `private, max-age=300` for signed links;
  `public, max-age=300` for unsigned links.
- `X-Robots-Tag: noindex` and `Referrer-Policy: no-referrer` for signed
  links.

## Entry content

| Feed field | Source |
|---|---|
| id | permanent link to the message |
| link | link to the message in the web app |
| title | channel and topic, or conversation description, as a spectator or the user would see it |
| content (HTML) | the message's rendered content |
| author name | sender's name as visible to this reader |
| author avatar | sender's avatar URL as visible to this reader (JSON Feed `authors[].avatar`; Atom extension element) |
| published / updated | message time / last edit time |

Never included: sender email addresses, message flags, reactions, the
reader's secret, or any message the reader could not see by opening the
same view in the app at that moment.

Feed-level fields: title (view description), link to the view in the
web app, self link (the requested address), updated time.

## Freshness

- Message content may be up to 5 minutes old; edits and deletions
  appear within 5 minutes.
- Access decisions are never delayed: removal from a private channel,
  link reset, deactivation, and a channel ceasing to be web-public all
  take effect on the next request.

## Stability

Links keep returning a valid 200 feed through channel renames, topic
renames and moves, archiving and unarchiving, and changes to the user's
subscriptions, name, email and settings. A link does not follow
messages moved to another topic or channel.
