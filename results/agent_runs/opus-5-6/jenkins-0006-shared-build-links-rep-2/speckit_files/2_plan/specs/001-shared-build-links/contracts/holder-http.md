# Contract: Holder addresses

Base: `<root URL>/share/<id>/`, or the resource root URL when configured. `<id>` is 43 base64url characters. No session, crumb or
token is needed, and any that are sent change nothing.

## Addresses

Every address not listed returns 404. Unknown query parameters, including `tree`, `depth` and `xpath`, are ignored.

| Method and path | Section | Response |
|-----------------|---------|----------|
| `GET ` (front page) | – | Summary, plus a panel for each available section |
| `GET api/json` | – | The front page as JSON |
| `GET console/` | Console | Full output with annotations |
| `GET console/progress?start=N` | Console | New HTML since byte N; `X-Text-Size`, `X-More-Data`, `X-ConsoleAnnotator` |
| `GET consoleText` | Console | Full output, `text/plain` |
| `GET tests/`, `GET tests/<caseKey>/` | Tests | All cases; one case |
| `GET artifacts/`, `GET artifacts/<path>` | Artifacts | List; file |
| `GET related/<job full name>/<number>/` | Related builds | The related build's front page |
| `GET related/…/<number>/{api/json,console/,console/progress,consoleText,tests/,tests/<caseKey>/}` | Related + that section | As above, for the related build |
| `POST run-again` | Run again | Queues a build |
| `GET run-again/<rerunRef>` | Run again | JSON status of that build |

`HEAD` is accepted wherever `GET` is. Other methods return 405. An address without its final slash redirects within the link.
`GET /share/assets/<file>` serves only the feature's fixed styles, scripts and icons.

Related addresses are read from the right: a known suffix, then the number; the rest is the job's full name. If job names make this
ambiguous, the build that belongs to the chain is used.

## Order of checks

1. Identifier known and build exists (else 404). 2. Not revoked, expired or suspended (else 410). 3. Path known, section chosen and
enabled (else 404). 4. Related build in the chain and visible (else 404). 5. Only then read reusable content or produce new content.

All 404 pages are identical, as are all 410 pages. Neither contains build information.

## Status codes

| Code | When |
|------|------|
| 400 | `X-ConsoleAnnotator` outside `console/progress`; invalid run-again values |
| 403 | No downloads left |
| 404, 410 | See above |
| 405 | Method not allowed |
| 409 | Re-run already queued or running, or job cannot be built |
| 429 | 20 re-runs in 24 hours |
| 500 | Unexpected error; own page without details |
| 503 | A claim could not be saved |

## Headers

| Header | Value |
|--------|-------|
| `Referrer-Policy` | `no-referrer` |
| `X-Robots-Tag` | `noindex, nofollow` |
| `Cache-Control` | `private, no-store`; files: `private, no-cache`; assets: `public, max-age=86400` |
| `X-Content-Type-Options`, `X-Frame-Options` | `nosniff`, `DENY` |
| `Content-Security-Policy` | `default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'` |
| `Reporting-Endpoints`, `Content-Security-Policy-Report-Only` | Removed |

No cookie or session is created by the feature. Descriptions pass through the configured markup formatter.

## JSON

```json
{
  "label": "Vendor QA",
  "expiresAt": "2027-02-20T10:00:00Z",
  "build": {
    "jobDisplayName": "firmware", "displayName": "#42", "number": 42,
    "result": "SUCCESS", "building": false,
    "startedAt": "2027-02-13T09:12:00Z", "durationMillis": 184000,
    "description": "Release candidate", "causes": ["Started by user Ada"]
  },
  "console": {"text": "…last 150 KB…", "truncated": true, "url": "consoleText"},
  "tests": {"total": 120, "failed": 1, "skipped": 2, "failures": [{"name": "…", "url": "tests/<caseKey>/"}]},
  "artifacts": {"files": [{"path": "out/fw.bin", "size": 3221225472, "url": "artifacts/out/fw.bin"}],
                "downloadLimit": 3, "downloadsUsed": 1},
  "related": {"upstream": [], "downstream": [{"job": "scan", "number": 7, "result": "SUCCESS", "url": "related/scan/7/"}],
              "shortened": false},
  "rerun": {"available": true}
}
```

`result` is `null` while running. A section that is not available has no key at all. URLs are relative to the link; the link's own URL is never
included. Related builds have no `artifacts` or `rerun`.

## Files

- `200`, or `206` for one range. Several ranges in one request are answered with the whole file.
- `ETag`, `Last-Modified`, `Accept-Ranges: bytes`; `If-Range` and `If-None-Match` are honoured.
- `Content-Type: application/octet-stream`, `Content-Disposition: attachment` with the original name (RFC 6266).
- No redirect to external storage, no ZIP, no patterns. Counting rules: [data model](../data-model.md#download-claim).

## Run again

`POST run-again`, `application/x-www-form-urlencoded`, one `p.<parameter name>` field per changed string or choice parameter. Fields
for unknown or non-editable parameters, repeated fields and choices not offered return 400 and queue nothing.

Success: `303` to the front page with `?rerun=<rerunRef>`; with `Accept: application/json`, `201` and the status object:

```json
{"state": "QUEUED | RUNNING | FINISHED | CANCELLED", "number": 43, "progressPercent": 40, "result": null}
```

The form shows sensitive parameters by name only, marked as kept.
