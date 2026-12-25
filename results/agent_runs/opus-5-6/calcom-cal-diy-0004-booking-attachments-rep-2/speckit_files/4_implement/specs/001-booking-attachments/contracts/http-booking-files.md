# Contract: Booking file HTTP routes

Base path: `/api/booking-files`. Handlers live in `apps/web/app/api/booking-files/`. Routes marked **PRD** have fixed names; the others are additions needed to complete the attendee flows.

| Method and path | Purpose | Fixed by |
|---|---|---|
| `POST /staged` | Upload before booking, or before adding to a booking | PRD |
| `GET /F-<n>` | Open or download | PRD |
| `PUT /F-<n>` | Replace | PRD |
| `DELETE /F-<n>` | Remove | PRD |
| `POST /reuse` | Copy an earlier file to this booking | PRD |
| `GET /` | List files for a booking link | Addition |
| `POST /` | Add staged files or a link to a booking | Addition |
| `POST /F-<n>/retry` | Retry a failed link | Addition |
| `POST /reuse/code` | Send a one-time code | Addition |
| `POST /reuse/verify` | Check the code | Addition |
| `POST /resources` | Upload an event type resource | Addition |

## Access parameters

| Caller | Parameters |
|---|---|
| Non-seated booking link | `?booking=<booking uid>` |
| Seat link | `?booking=<booking uid>&seat=<seat reference uid>` |
| Host | None; uses the signed-in session (`GET` only) |
| Webhook subscriber, seated | `?token=<signature>` (`GET` only) |

`seat` decides access; `booking` is not trusted on its own for seated files. Rules are in the [access matrix](./access-matrix.md).

## Common behaviour

- The feature flag is checked on every request. When off, every route answers `404`.
- Refused, missing, deleted, unavailable and malformed file numbers all return the same response: `404 {"message":"Not found"}`. The body never contains the request URL.
- Exception: a browser navigation to `GET /F-<n>` without link parameters or session is redirected to login, for every number, existing or not.
- Errors have the form `{ "code": string, "message": string }`. `message` is translated. Codes appear only once access to the booking is established, or for anonymous uploads.
- No CORS headers are sent. Changes require `application/json` or `application/octet-stream`, or a `PUT`/`DELETE` method.
- `Cache-Control: private, no-store` on every response.

## `POST /staged`

Query: `eventTypeId`, `name` (percent-encoded), `type` (declared content type), `size`. Body: raw bytes, `application/octet-stream`. No account needed.

`201 { "id": "<unguessable id>", "name": "resume.pdf", "size": 48211, "expiresAt": "<ISO date>" }`

| Status | Code | When |
|---|---|---|
| 400 | `SIZE_MISMATCH`, `EMPTY_FILE` | Bytes received differ from the declared size, or are zero |
| 404 | — | Event type unknown, feature off, or no Attachments question |
| 413 | `TOO_LARGE` | Over the limit, by declaration or while streaming |
| 415 | `UNSUPPORTED_TYPE` | Extension not accepted |
| 429 | `RATE_LIMITED` | Includes `Retry-After` |

## `GET /F-<n>`

Optional `download=1` forces a download. Only `READY` files are served. Counts a resource download when the file is a resource.

### Response headers

| Header | Viewable, matching type | Everything else, or `download=1` |
|---|---|---|
| `Content-Type` | Canonical type; TXT adds `charset=utf-8` | `application/octet-stream` |
| `Content-Disposition` | `inline` | `attachment` |
| `Content-Security-Policy` | Non-PDF: `sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:` PDF: `default-src 'none'; object-src 'self'; frame-ancestors 'self'` | `sandbox; default-src 'none'` |

Always: `X-Content-Type-Options: nosniff`, `Cache-Control: private, no-store`, `Referrer-Policy: no-referrer`, `Cross-Origin-Resource-Policy: same-origin`, `Content-Length`.

File names use an ASCII `filename` plus a UTF-8 `filename*`, with control characters and path separators replaced. The PDF policy must be checked in each supported browser; if it blocks a viewer, relax that policy but keep `nosniff` and the type check.

## `PUT /F-<n>`

- Raw body with `name`, `type` and `size` as for `/staged`: replaces the contents and keeps the number. The old file remains until the new one is complete.
- `application/json` `{ "link": "https://…" }`: allowed only when the entry has failed.

`200` with a [file item](#file-item). Errors as for `/staged`, plus `409 CHANGES_CLOSED` (started, cancelled or rejected) and `403 LINKS_NOT_ALLOWED`. Resources return `404`.

## `DELETE /F-<n>`

`204`. `409 CHANGES_CLOSED` after the start time. Hosts remove files through [tRPC](./trpc.md).

## `GET /`

`200 { "files": FileItem[], "canChange": boolean, "maxFiles": number, "remaining": number, "allowLinks": boolean }`

### File item

```json
{
  "number": "F-1042",
  "name": "resume.pdf",
  "size": 48211,
  "origin": "upload",
  "state": "ready",
  "uploader": { "name": "Ada", "email": "ada@example.com" },
  "canChange": true,
  "opensInBrowser": true,
  "failure": null
}
```

`state` is `importing`, `ready` or `failed`. `failure` is `{ "reason": "PERMISSION_REQUIRED", "statusCode": 403 }` when failed. Resources omit `uploader.email`. The interface builds Open and Download addresses from the number and its own link parameters. The pasted link is never returned.

## `POST /`

`{ "files": ["<staged id>"], "links": ["https://…"] }`. `201 { "files": FileItem[] }`. All entries succeed or none do.

Errors: `409 LIMIT_REACHED`, `409 CHANGES_CLOSED`, `410 UPLOAD_UNAVAILABLE` (expired, used, or for another event type), `403 LINKS_NOT_ALLOWED`, `422 INVALID_LINK`, `429 RATE_LIMITED`.

## `POST /F-<n>/retry`

`202` with a file item in state `importing`. `429` after 10 retries per booking per hour. `404` unless the entry is a failed link.

## Reuse

All three need link parameters. A host session alone is not accepted.

| Route | Body | Success |
|---|---|---|
| `POST /reuse/code` | none | `202 { "sentTo": "a•••@example.com" }`; always sent to the address on the booking or seat |
| `POST /reuse/verify` | `{ "code": "123456" }` | `204`, sets the verification cookie |
| `POST /reuse` | `{ "number": "F-1042" }` | `201` with the new file item |

- Wrong, expired and exhausted codes all return `400 CODE_INVALID`.
- `POST /reuse` without current verification returns `401 VERIFICATION_REQUIRED`, before the number is looked up.
- Numbers that are missing, deleted, someone else's, resources or failed imports all return `400 FILE_UNAVAILABLE`.

## `POST /resources`

Signed-in user who may edit the event type. Query: `eventTypeId`, `name`, `type`, `size`; raw body. `201 { "id": 7, "name": "workbook.pdf", "size": 90211 }`. `409 LIMIT_REACHED` at 5. Same type and size errors as `/staged`.
