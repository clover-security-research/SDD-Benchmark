# Contract: HTTP routes

Routes live in `apps/web/app/api/booking-files/`. Bodies and reasons are JSON unless stated.

## Common rules

- **Key**: a booking UID or seat reference. Sent as `?key=` on `GET`, because links in emails need it, and as the `X-Booking-Key` header on everything else, to keep it out of access logs.
- **Writes** require `X-Cal-Booking-Files: 1`. No CORS headers are ever returned.
- **Refusals** to anything that names a file, booking or event type are `404 {"message":"Not found"}` with identical headers, whether it is missing, out of scope, unreleased or the flag is off.
- Errors never include the request URL.

| Status | `code` | Meaning |
|---|---|---|
| 400 | `EMPTY_FILE`, `BAD_NAME` | |
| 409 | `LIMIT_REACHED`, `BOOKING_CLOSED` | Only to callers already in scope |
| 413 | `TOO_LARGE` | Includes `maxMb` |
| 415 | `TYPE_NOT_ACCEPTED` | Includes accepted extensions |
| 429 | `RATE_LIMITED` | With `Retry-After` |

## `GET /api/booking-files/{number}`

| Query | |
|---|---|
| `key` | Optional. Without it, the session decides |
| `download` | `1` to download; otherwise open |

`200` streams the bytes with:

```text
Content-Type: <from the extension table>
Content-Length: <size>
Content-Disposition: inline|attachment; filename="<ascii>"; filename*=UTF-8''<encoded>
Cache-Control: private, no-store
X-Content-Type-Options: nosniff
X-Robots-Tag: noindex, nofollow
Referrer-Policy: no-referrer
Cross-Origin-Resource-Policy: same-origin
Content-Security-Policy: default-src 'none'; sandbox      (all but PDF)
```

Differences:

- **PDF** has no CSP sandbox, because Chrome's viewer needs scripts of its own.
- **SVG, open**: returns `text/html`, a page containing the escaped file name and `<img src="…&download=1">`. Its CSP is `default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`.
- **SVG, download**: the raw bytes as `image/svg+xml`, with CSP `default-src 'none'; style-src 'unsafe-inline'; sandbox`.
- Range requests are not supported; the full file is returned.

## `POST /api/booking-files/uploads?eventTypeId={id}`

Stages a file before booking. No sign-in. The event type must have a visible Attachments question.

Request: raw bytes; `X-File-Name` (percent-encoded UTF-8). The sender's `Content-Type` is ignored.

`201 {"token":"<43 characters>","name":"cv.pdf","size":48213}`

## `DELETE /api/booking-files/uploads`

Header `X-Upload-Token`. Always `204`.

## `POST /api/booking-files/attachments`

Adds an uploaded file to an existing booking or seat. Needs `X-Booking-Key`; same body as staging. `201` with an `AttachmentView` (see [trpc-api.md](./trpc-api.md)).

## `PUT /api/booking-files/{number}`

Replaces a file, keeping its number. Needs `X-Booking-Key`. Also accepts an entry ID in place of the number, for an entry that failed to import. `200` with an `AttachmentView`.

## `POST /api/booking-files/resources?eventTypeId={id}`

Adds a resource. Needs a session that may edit the event type and is not impersonated. `201 {"id","name","size"}`. A sixth resource is `409 LIMIT_REACHED`.

## `GET /api/booking-files/resources/{id}`

Lets an event type editor view an original. Same headers and SVG handling as above.

## `POST /api/booking-files/internal/import`

Internal. Body `{"jobId"}`, signed with a timestamped HMAC valid for one minute. `202` at once; the work continues in `after()`. `maxDuration` is 120 seconds.

## `POST /api/cron/booking-files-cleanup`

Authorised like the other cron routes (`CRON_API_KEY` or `Bearer CRON_SECRET`); `GET` is also accepted for Vercel. `200` with counts deleted. Work is batched, and it is safe to run twice at once.

## Booking endpoints (existing)

`POST /api/book/event` and `POST /api/book/recurring-event` accept one new optional property, on the first item for recurring bookings:

```json
{ "attachments": { "uploads": ["<token>"], "links": ["https://…"] } }
```

New errors, with nothing booked: `attachments_required`, `attachments_limit_exceeded`, `attachments_links_not_allowed`, `attachments_upload_expired` (with the positions affected). The form keeps its answers and shows the error on the question.
