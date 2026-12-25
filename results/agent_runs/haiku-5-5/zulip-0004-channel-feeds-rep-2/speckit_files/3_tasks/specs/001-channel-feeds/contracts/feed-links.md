# Contract: Feed links (feeds out)

**Feature**: `001-channel-feeds` | **Requirements**: FR-030 to FR-040 | **Research**: R5, R6, R7, R8

Public read-only HTTP endpoint that serves a Zulip view as an Atom or JSON Feed.

## Request

```text
GET https://<organization>/feed/<narrow path>.<format>[?user=<id>&sig=<signature>]
```

| Part | Meaning |
|------|---------|
| `<narrow path>` | The same path used in the view's address, such as `channel/<id>-<slug>/topic/<topic>` or `is/mentioned` (FR-031). |
| `<format>` | `atom` for Atom 1.0, `json` for JSON Feed 1.1. |
| `user`, `sig` | Present for signed links. Absent for unsigned links to web-public views (FR-037). |

**Signature**: `sig = base64url(HMAC-SHA256(secret_of_user, "<format>:<narrow path>"))`, where `secret_of_user` is the `FeedLinkSecret` value for `user` (R5).

**Topic links** (R6): this is the one place where the path differs from the view's address. A topic address names the topic, and FR-035 requires the link to survive a rename, so the path carries the channel id and an anchor message id instead: `channel/<channel id>/topic-anchor/<message id>`. The signature covers this path. Recorded as a deviation from FR-031 for review.

## Responses

| Case | Status | Body |
|------|--------|------|
| Valid signature, view readable, content changed | `200 OK` | Feed document with the 50 newest messages, newest first (FR-033). `ETag` set. |
| Valid signature, `If-None-Match` matches `ETag` | `304 Not Modified` | Empty (FR-039). |
| Unsigned link to web-public view | `200 OK` | As above. Shared cache key (R8). |
| Missing or invalid signature on a signed link | `403 Forbidden` | Empty. No messages (FR-032). |
| User deactivated, or secret reset since the link was made | `403 Forbidden` | Empty (FR-036). |
| Narrow the user cannot open, or narrow that does not exist | `200 OK` | Feed with zero items. Same shape as an empty readable view, so existence is not revealed (spec Edge Cases). |
| Feature disabled by operator | `404 Not Found` | Empty (FR-045). |
| Plain HTTP request | Redirect to HTTPS where the server does so for other pages | (spec Edge Cases) |

## Item content

Each item in a `200` response includes:

- Rendered content (HTML generated from the message's rendered Markdown).
- Sender full name and avatar URL.
- Timestamp.
- A link to the message in Zulip.

Edited messages show the current content. Deleted messages are absent on the next fetch (FR-038).

## Caching

- Key: `(view kind, narrow, format)` for channel, topic and web-public views; `(user id, narrow, format)` for personal views (R8, FR-040).
- TTL: 300 seconds (FR-039).

## Stability guarantees

Links keep returning the same messages through channel renames, topic renames, moves, archiving, subscription changes, and changes to name, email or settings (FR-035, SC-007). Only `Reset my feed links` or account deactivation stops a signed link (FR-036).
