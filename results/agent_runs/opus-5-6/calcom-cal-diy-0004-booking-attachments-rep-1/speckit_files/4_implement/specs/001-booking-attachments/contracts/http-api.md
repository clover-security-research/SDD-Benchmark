# Contract: HTTP routes

Served by `apps/web/app/api/booking-files/`. Data shapes are in [data-model.md](../data-model.md).

## Credentials

| Credential | How it is sent | Used for |
|---|---|---|
| Booking link | `?booking=<booking uid>` | Non-seated bookings |
| Seat link | `?booking=<booking uid>&seatReferenceUid=<seat uid>` | Seated bookings. The seat uid decides access; the booking uid may be an earlier one |
| Host session | Existing session cookie | `GET` only |

- `POST`, `PUT` and `DELETE` ignore the session, so another site can't use a host's cookie to change files. Hosts remove files through [tRPC](./trpc-api.md).
- An impersonating session is refused on file contents even with a valid link.

## Common responses

Errors are JSON: `{ "error": "<code>", "message": "<translated text>" }`.

| Status | Code | Meaning |
|---|---|---|
| 400 | `invalid_request` | Malformed input |
| 404 | `not_found` | No access, no such file or booking, expired, or feature off. Always the same body and headers |
| 409 | `changes_closed` | Started, cancelled or rejected (only for callers who have access) |
| 409 | `limit_reached`, `file_required` | Maximum reached, or last file of a required question |
| 409 | `upload_conflict` | Wrong offset or already complete |
| 413 | `too_large` | Includes `maxMegabytes` |
| 415 | `type_not_accepted` | Includes `acceptedExtensions` |
| 422 | `upload_unavailable` | Staged reference unknown, expired, used, incomplete, or for another event type |
| 422 | `links_not_allowed` | "Allow links" is off |
| 429 | `rate_limited` | Includes `Retry-After` |

## Staged uploads: `/api/booking-files/staged`

### `POST`: start an upload

| Header | Value |
|---|---|
| `X-Event-Type-Id` | Event type the upload is for |
| `X-File-Name` | Percent-encoded UTF-8 name |
| `Content-Type` | Type reported by the browser; stored, not trusted |
| `X-Upload-Complete` | `true` if this is the whole file |

Body: the first part, at most 4 MiB.

`201`: `{ "ref": "<opaque>", "received": 4194304, "complete": false, "expiresAt": "<ISO>" }`

Returns `404` unless the feature is on and the event type has an Attachments question. Counts once toward the source's limit.

### `PATCH`: add a part

Headers `X-Upload-Ref`, `X-Upload-Offset` (must equal `received`) and `X-Upload-Complete`. Body: at most 4 MiB. `200` returns the same shape as `POST`. The size limit applies to the bytes actually received; going over it deletes the upload.

### `DELETE`: discard

Header `X-Upload-Ref`. Always `204`.

References travel in headers so they don't appear in access logs.

## Files on a booking: `/api/booking-files`

### `GET ?booking=…`: list

`200`:

```json
{
  "files": ["BookingAttachmentDto"],
  "permissions": { "canAdd": true, "canAddLinks": true, "canReuse": true, "remaining": 2 },
  "limits": { "maxFiles": 3, "maxMegabytes": 25, "acceptedExtensions": ["pdf"] }
}
```

- `files` contains only what the caller may see. Withheld resources aren't mentioned.
- A shared booking link on a seated event gets the common `404`.
- The Files card polls this while anything is `PENDING`, which also runs due jobs.

### `POST ?booking=…`: add

Body: `{ "entries": [Entry] }`, with `Entry` as in [booking submission](./booking-submission.md#entries). All entries are added or none. `201` returns the list.

## One file: `/api/booking-files/F-<n>`

### `GET`: open or download

- Opens when the type can be displayed. `?download=1` always downloads.
- No link and no session: redirects to sign-in, whether or not the file exists.
- Not ready: `404`.

| Extension | Served as | Open |
|---|---|---|
| `pdf` | `application/pdf` | Display |
| `png`, `jpg`/`jpeg`, `gif`, `webp` | Matching image type | Display |
| `svg` | `image/svg+xml` | Display |
| `txt` | `text/plain; charset=utf-8` | Display |
| `csv`, `doc`, `docx`, `xls`, `xlsx`, `ppt`, `pptx`, `heic`, `zip` | Standard type | Download |

If the declared type disagrees with the extension, the file is always downloaded, as `application/octet-stream`. A missing or `application/octet-stream` declared type isn't a disagreement, nor are common browser variants such as `application/x-zip-compressed` for ZIP and `application/vnd.ms-excel` for CSV.

Headers on every file response:

| Header | Value |
|---|---|
| `X-Content-Type-Options` | `nosniff` |
| `Cache-Control` | `private, no-store` |
| `Referrer-Policy` | `no-referrer` |
| `Cross-Origin-Resource-Policy` | `same-origin` |
| `Content-Disposition` | `inline` or `attachment`, with a cleaned ASCII name and `filename*` |
| `Content-Security-Policy` (all but PDF) | `default-src 'none'; style-src 'unsafe-inline'; img-src data:; sandbox; frame-ancestors 'none'` |
| `Content-Security-Policy` (PDF) | `frame-ancestors 'none'` |

`next.config.ts` sets a site-wide `Referrer-Policy`; these routes need a later, more specific rule.

### `PUT ?booking=…`: replace

Body: `{ "entry": Entry }` (upload or link). Keeps the number. Resources return `404`.

### `DELETE ?booking=…`: remove

`204`. Resources return `404`.

### `POST /api/booking-files/F-<n>/retry?booking=…`

Retries a failed link. `202`. Counts toward the links limit.

## Reuse: `/api/booking-files/reuse`

| Request | Body | Response |
|---|---|---|
| `POST /reuse/code?booking=…` | None | `202`. Sends a code to the booking's or seat's attendee email |
| `POST /reuse/verify?booking=…` | `{ "code": "123456" }` | `204` and the proof cookie, or `422 code_invalid` for wrong, expired, used or too many attempts |
| `POST /reuse?booking=…` | `{ "number": "F-123" }` | `201` with the new file, or `422 file_unavailable` for every failed lookup |

Reuse without proof returns `403 verification_required`, whatever the number is.

## Limits

| Action | Limit per 10 minutes | Counted per |
|---|---|---|
| Uploads started plus links submitted or retried | 50 | Source address |
| Uploads started | 1,000 | Event type |
| Reuse attempts | 10 | Booking, or seat |
| Codes sent | 3 | Booking, or seat |
| Codes sent | 10 | Source address |

## Background route: `/api/cron/booking-files`

`GET` with `Authorization: Bearer <CRON_SECRET>`. Runs due jobs every minute and the retention sweep hourly. Returns counts only.
