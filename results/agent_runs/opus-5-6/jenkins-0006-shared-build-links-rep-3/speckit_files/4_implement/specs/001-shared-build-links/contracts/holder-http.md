# Contract: Link Holder HTTP

Base: `<root URL or resource root URL>/share/<id>`. No authentication. Any Jenkins session or credentials sent have no effect on content.

## Routes

These are the only routes. Everything else is 404.

| Method | Path | Needs section | Returns |
|---|---|---|---|
| GET | `/` | | Summary, overview of each section, progress of a re-run |
| GET | `/api/json` | | Same information as `/` |
| GET | `/console/` | Console | Full console |
| GET | `/console/progress?start=N` | Console | New HTML since `N`, for running builds |
| GET | `/console/text` | Console | Plain text download |
| GET | `/tests/` | Tests | Totals and cases |
| GET | `/tests/<case>/` | Tests | One case |
| GET | `/artifacts/` | Artifacts | List |
| GET | `/artifacts/<path>` | Artifacts | File download |
| GET | `/related/` | Related builds | List |
| GET | `/related/<job full name>/<number>/` | Related builds | Summary of that build |
| GET | `/related/<job full name>/<number>/console/…`, `/tests/…`, `/related/` | Related builds, and that section | As above, for that build |
| GET | `/rerun` | Re-run | Form. Never queues a build |
| POST | `/rerun` | Re-run | Queues a build |
| GET | `/assets/console.css` | Console | Annotator styles |

`HEAD` works wherever `GET` does. It sends no content and uses no download.

## Order of checks and status codes

| Step | Condition | Status |
|---|---|---|
| 1 | Unknown id, or build no longer exists | 404 |
| 2 | Revoked, expired, or stopped by controller, folder or job | 410 |
| 3 | Unknown route | 404 |
| 4 | Section not on the link, or off controller-wide | 404 |
| 5 | Related build not permitted, not related or not existing | 404, identical in all three cases |
| 6 | Method not allowed | 405 |

Core's filters come before all of this: a `POST` without a crumb to anything but `/rerun` gets core's 403, and an address with a semicolon core's 400. These answers do not depend on the link. The crumb exemption is deliberately not wider than needed.

Further codes: 403 download limit used up; 416 unsatisfiable or multiple ranges; 400 invalid re-run submission; 409 re-run currently unavailable or one unfinished; 429 with `Retry-After` after 10 re-runs in 24 hours.

Error pages name no job, build, label or sharer. A 410 page says only that the link is no longer available.

## Headers

On every response:

```text
Cache-Control: no-store
Referrer-Policy: no-referrer
X-Robots-Tag: noindex, nofollow, noarchive
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
Content-Security-Policy: <fixed policy without reporting>
```

`Reporting-Endpoints` is never sent.

## Artifact download

- `Content-Type: application/octet-stream`, `Content-Disposition: attachment; filename*=UTF-8''…`, `Accept-Ranges: bytes`, strong `ETag`, `Content-Security-Policy: sandbox`.
- One `bytes` range is supported. `If-Range` with an old `ETag` returns the whole file.
- Never redirects to a storage address.
- When refused because of the limit: "This link's downloads have been used. Ask the sender for a new link."

## Console progress

Response: sanitized HTML. `X-Text-Size` is the next `start`; `X-More-Data: true` while the build runs. `start` is moved back to the beginning of its line. The page then reloads once when the build finishes. `building` in the JSON also stays true until the log is complete.

## JSON

All query parameters are ignored, including `tree`, `depth` and `jsonp`. Sections not available are absent, not null.

```json
{
  "label": "Firmware 4.2 for Acme",
  "expiresAt": "2027-01-09T10:15:00Z",
  "build": {
    "job": "firmware/release",
    "displayName": "#42",
    "number": 42,
    "result": "SUCCESS",
    "building": false,
    "startedAt": "2026-12-26T08:00:00Z",
    "durationMillis": 734000,
    "description": "Release candidate",
    "causes": ["Started by an upstream build"]
  },
  "console": { "tail": "…", "truncated": true, "size": 183422, "textPath": "console/text" },
  "tests": { "total": 210, "failed": 1, "skipped": 4,
             "cases": [{ "id": "a81f…", "name": "BootTest.cold", "status": "FAILED", "durationMillis": 1200 }] },
  "artifacts": { "limit": 3, "used": 1,
                 "files": [{ "path": "out/fw.bin", "size": 3221225472 }] },
  "related": { "incomplete": false,
               "upstream": [], "downstream": [{ "job": "scan", "number": 7, "result": "SUCCESS" }] },
  "rerun": { "available": true,
             "parameters": [{ "name": "DEVICE", "type": "choice", "value": "A1", "choices": ["A1", "B2"] }],
             "builds": [{ "number": 43, "result": null, "state": "RUNNING" }] }
}
```

The page shows the same: the last 200 console lines with a link to the full console, all test cases by status, all files, and so on. When downloads are used up, `artifacts` has `limit`, `used` and `message`, and no `files`.

## Run again

`POST /rerun`, `application/x-www-form-urlencoded`, one `param.<name>` field per changed parameter. No session or crumb is needed. Fields without the `param.` prefix are ignored. An unknown or non-editable name, or a choice not currently offered, returns 400 and queues nothing.

Success: 303 to `/share/<id>/`.
