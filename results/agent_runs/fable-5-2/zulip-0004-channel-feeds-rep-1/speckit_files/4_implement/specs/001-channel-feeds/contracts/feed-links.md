# Contract: Feed links (`/feed/…`)

## Address

```text
GET https://<org host>/feed/<view path>.atom?u=<user id>&sig=<signature>
GET https://<org host>/feed/<view path>.json?u=<user id>&sig=<signature>
GET https://<org host>/feed/<view path>.atom          (web-public views only)
```

- `<view path>` is the part of the view's URL after `#narrow/`, for example
  `channel/42-ward-7/topic/handover`, `is/mentioned`, `dm/12-raj`,
  `search/deploy`. Channel operands must start with the channel ID; DM
  operands are user-ID slugs. The text after the ID is not significant.
- `sig` = base64url, unpadded, of
  `HMAC-SHA256(user's feed-link secret, "v1:" + realm_id + ":" + user_id + ":" + canonical_narrow)`.
  `canonical_narrow` is the JSON list of `[operator, operand, negated]` with
  canonical operator names and operands reduced to IDs. The format suffix is
  not part of the signature.
- Supported operators: those accepted by `GET /messages`, except `near`,
  `with` and `id`.
- No Zulip session, cookie or API key is used or required. Cookies are
  ignored; the view is never authenticated by a browser session.

## Decision order (every request, before any stored response is used)

| # | Check | On failure |
|---|---|---|
| 1 | `feed_link_by_ip` rate limit | `429` + `Retry-After` |
| 2 | Organization exists for the host, is active; feature enabled | fixed `404` |
| 3 | Suffix is `.atom` or `.json`; path parses | fixed `404` |
| 4a | Personal: `u` and `sig` both present; user exists **in this organization**, is active; signature matches in constant time | fixed `404` |
| 4b | Public (neither `u` nor `sig`): organization allows anonymous access, narrow is spectator-compatible, channel is currently web-public | fixed `404` |
| 5 | Personal: `feed_link_by_user` rate limit | `429` |
| 6 | Access to the view for that user **now** | `200` with the generic empty feed |

"Fixed `404`" is one byte-identical response for every cause (unknown user,
other organization's user, bad signature, altered path, reset link,
deactivated user, missing parameter, not web-public). A request with only
one of `u`/`sig`, or with an invalid pair, is never served as a public link.

## Content

- The 50 newest messages of the view that the link's user may read at the
  moment of the request, newest first — obtained from the same message-fetch
  and message-access code as the Zulip API. A public link returns what a
  logged-out visitor could read.
- Per entry: stable ID, link to the message in Zulip, rendered HTML content,
  sender name and avatar URL, sent time, last-edit time as "updated".
- Relative links in content are made absolute. Links to uploaded files are
  ordinary Zulip links that still require login.
- Feed title and link: for a view the user can access, the view's current
  name; otherwise the generic title. The generic empty feed is identical for
  "lost access", "never had access" and "does not exist", and contains no
  channel, topic or user name.
- Edits and deletions appear within 5 minutes. Loss of access, link reset and
  deactivation apply to the very next request.

## Formats and headers

| | Atom | JSON Feed |
|---|---|---|
| Content type | `application/atom+xml; charset=utf-8` | `application/feed+json; charset=utf-8` |
| Version | Atom 1.0 | JSON Feed 1.1 |

Always: `ETag` (strong, over the body), `Last-Modified`,
`X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`.
Personal links: `Cache-Control: private, no-cache`.
Public links: `Cache-Control: no-cache`.
`If-None-Match` / `If-Modified-Since` → `304` with no body, only after the
decision order above has passed for this request.

## Reuse

A built response may be stored for up to 300 seconds only as described in
research R-10 (`shared-channel` and `web-public` classes). A stored response
is never selected by path alone.

## Logging

Server logs, error reports and analytics record the path and, for valid
personal links, the user ID; never the full `sig`.

## Error summary

| Status | Meaning |
|---|---|
| `200` | Feed (possibly empty) |
| `304` | Not modified |
| `404` | Refused (single indistinguishable response) |
| `429` | Rate limited |
