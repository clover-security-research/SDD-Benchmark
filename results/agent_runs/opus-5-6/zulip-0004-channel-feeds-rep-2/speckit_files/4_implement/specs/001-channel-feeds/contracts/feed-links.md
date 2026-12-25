# Contract: Feed links

The public interface used by feed readers. It isn't part of the REST API and needs no session or API key.

## Address

```text
https://<org>/feed/<narrow path>.atom?u=<user id>&sig=<signature>     personal
https://<org>/feed/<narrow path>.json?u=<user id>&sig=<signature>     personal, JSON Feed 1.1
https://<org>/feed/<narrow path>.atom                                 open (web-public)
```

| View | Path |
|---|---|
| Channel | `channel/9-general` |
| Topic | `channel/9-general/topic/release.20notes/with/12345` |
| @-mentions | `is/mentioned` |
| Starred | `is/starred` |
| DM or group DM | `dm/11,15-group` |
| Search | any other supported narrow, for example `channel/9-general/search/outage` |

The signature covers the exact path with its extension, so the `.atom` and `.json` addresses have different signatures. Only `GET` and `HEAD` are accepted. Signing is described in [research.md](../research.md) R11.

## Responses

| Situation | Status | Body |
|---|---|---|
| Readable view | 200 | Up to 50 messages, newest first |
| Readable, but empty | 200 | Valid feed, no entries |
| Valid link, view no longer readable | 200 | Valid feed, one constant notice entry, generic title |
| Valid link, plan no longer includes feeds | 200 | As above |
| `If-None-Match` matches | 304 | Empty |
| Forged, altered, reset, incomplete or unknown link | 404 | "Not found" |
| User or organization deactivated | 404 | Same |
| Link used on another organization | 404 | Same |
| `CHANNEL_FEEDS_ENABLED` is off | 404 | Same |
| Open link to anything not web-public now | 404 | Same |
| Too many requests | 429 | Plain text, with `Retry-After` |

Every 404 has the same body and headers.

## Headers

| Header | Personal | Open |
|---|---|---|
| `Content-Type` | `application/atom+xml; charset=utf-8` or `application/feed+json` | Same |
| `Cache-Control` | `private, no-cache` | `public, no-cache` |
| `ETag` | Yes | Yes |
| `X-Robots-Tag` | `noindex, nofollow` | Same |
| `Referrer-Policy` | `no-referrer` | Same |
| `Set-Cookie` | Never | Never |

## Entry contents

| | Atom | JSON Feed |
|---|---|---|
| ID | `<id>`: message permalink | `id` |
| Link | `<link rel="alternate">`: `…/near/<message id>` | `url` |
| Title | Channel and topic, or conversation | `title` |
| Content | `<content type="html">`, absolute links | `content_html` |
| Sender | `<author><name>` | `authors[].name` |
| Avatar | `<link rel="icon">` in the entry, and a small image at the start of the content | `authors[].avatar` |
| Time | `<published>`, `<updated>` (last edit) | `date_published`, `date_modified` |

- An entry ID uses only the message ID, not the channel or topic, so that a move or rename doesn't make a reader show the message again: `https://<org>/#narrow/id/<message id>`.
- Senders the user can't see appear as "Unknown user", with the same avatar as in the app.
- Uploaded images are replaced by links to the file, which needs a login.
- The document never contains `u`, `sig` or a link to itself.
