# Contract: Holder endpoints (unauthenticated)

**Feature**: `001-shared-build-links` | Served by `jenkins.share.ShareRootAction` (`UnprotectedRootAction`, URL name `share`).

Base: `<R>/share/<id>/` where `<R>` is the resource root URL when configured, otherwise the Jenkins root URL (FR-006). `<id>` matches `^[A-Za-z0-9_-]{43}$`.

## Common rules (apply to every endpoint below)

| Condition | Response |
|---|---|
| `<id>` malformed or unknown | `404 Not Found`, generic Jenkins 404 body, no build details |
| Known link, but build or job deleted | `404` (links are deleted with the build, FR-048) |
| Known link, but revoked, expired, feature disabled, or sharing disallowed on job/any ancestor folder | `410 Gone`, `gone.jelly`: "This link is no longer available." No label, job or build (FR-017) |
| Section not included in link or disabled controller-wide | `404` |

- Validity is checked before any cached content is read (R6, R13).
- Headers on all responses: `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow`, `Cache-Control: private, no-store`, `X-Content-Type-Options: nosniff`, plus the core CSP (FR-018).
- No session, API token or crumb is required (FR-011). The visitor's own session, if any, is ignored.
- HTML pages have the label as `<title>`, no sidebar, breadcrumbs, search or login link, and no anchors to other Jenkins pages (FR-010).

## Endpoints

| Method | Path (relative to base) | Section | Result |
|---|---|---|---|
| GET | `` (index) | Summary | HTML page: Summary and every included, allowed section inline or as tabs |
| GET | `api/json` | Summary | JSON, see schema below (FR-015). `?tree=` and `?depth=` are ignored. `api/xml` and `api/python` → 404 |
| GET | `console/` | CONSOLE | HTML full annotated console (internal links stripped, R10) |
| GET | `console/text` | CONSOLE | `text/plain; charset=UTF-8`, `Content-Disposition: attachment; filename="<job>-<n>-console.txt"` |
| GET | `console/progressive?start=<long>` | CONSOLE | HTML fragment, headers `X-Text-Size`, `X-More-Data` (running builds only. For finished builds it returns the rest with `X-More-Data: false`) |
| GET | `tests/` | TESTS | HTML summary plus failed cases. 404 if no test results yet |
| GET | `tests/case/<index>` | TESTS | HTML per-case page (name, status, duration, error, stack trace) |
| GET | `artifacts/` | ARTIFACTS | HTML list, or the "downloads used" message when exhausted (FR-027) |
| GET, HEAD | `artifacts/file/<relativePath>` | ARTIFACTS | File download (see below) |
| GET | `related/<job full name segments>/<number>/` | RELATED | Related build page: Summary plus CONSOLE/TESTS if included, and its own related list. 404 unless `(job, number)` is in the allowed set (FR-022, FR-023) |
| GET | `related/<…>/<number>/console/`, `…/console/text`, `…/console/progressive`, `…/tests/…`, `…/api/json` | as above | Same contracts, applied to the related build. Never `artifacts` or `runAgain` (FR-021) |
| GET | `runAgain` | RERUN | HTML form with editable parameters only |
| POST | `runAgain` | RERUN | See below. Crumb-exempt (only this path, FR-030) |
| GET | `runAgain/status` | RERUN | JSON `{ "state": "queued"|"running"|"finished"|"none", "number": 43, "result": "SUCCESS"|null }` for the most recent build started by this link only (FR-033) |

### Artifact download (`artifacts/file/<relativePath>`)

- `relativePath` must exactly equal the `relativePath` of one of `run.getArtifacts()`. Otherwise → 404.
- Response headers: `Content-Type: application/octet-stream`, `Content-Disposition: attachment; filename*=UTF-8''<encoded original name>`, `Content-Security-Policy: sandbox; default-src 'none'`, `Accept-Ranges: bytes`, `Content-Length` (FR-019, FR-024).
- `Range: bytes=a-b` (one range) → `206` with `Content-Range`. A request with several ranges → `200` full body. An unsatisfiable range → `416`.
- Download limit (FR-025 – FR-027, R9):
  - New file and limit reached → `403` with `text/plain` body "This link's downloads have been used. Ask the sender for a new link." (localized).
  - Counted file within 24 h and under its `2 × size` byte cap → served without using another download.
  - When the byte cap is hit mid-response, the connection is closed after exactly the capped number of bytes.
- `HEAD` never reserves a download.

### Run again (`POST runAgain`)

Request: `application/x-www-form-urlencoded`, one field per editable parameter name (`param.<name>=<value>`). Unknown or non-editable names are ignored.

| Condition | Response |
|---|---|
| Choice value not among the definition's choices, or string over 1,024 chars or containing NUL | `400`, nothing queued (US6 AS3) |
| Job disabled or not buildable now | `409` "This job cannot be run right now." |
| Previous link-started build still queued or running | `409` "A run from this link is already in progress." (FR-031) |
| 10 builds started by this link in the last 24 h | `429` "This link has reached its daily run limit." |
| OK | `303 See Other` → `runAgain` (page shows status polling `runAgain/status`) |

The queued build carries `ShareLinkCause` ("Started through shared link '<label>' (created by <sharer>)") and the shared build's parameters, with the editable ones overridden. Sensitive values are never echoed (FR-016, FR-029, FR-032).

## `api/json` schema

```json
{
  "_class": "jenkins.share.SharedBuild",
  "label": "Acme CM – Dec firmware",
  "expiresAt": 1765843200000,
  "build": {
    "jobDisplayName": "firmware-nightly",
    "displayName": "#1234",
    "number": 1234,
    "result": "SUCCESS",
    "building": false,
    "timestamp": 1765238400000,
    "duration": 845000,
    "description": "…",
    "causes": ["Started by timer"]
  },
  "sections": ["console", "artifacts"],
  "console": { "textUrl": "console/text", "size": 120034 },
  "tests": { "total": 200, "failed": 2, "skipped": 1, "failures": [ { "name": "…", "className": "…", "url": "tests/case/0" } ] },
  "artifacts": { "downloadLimit": 3, "downloadsUsed": 1, "exhausted": false,
                 "files": [ { "path": "out/fw.bin", "fileName": "fw.bin", "size": 2147483648, "url": "artifacts/file/out/fw.bin" } ] },
  "related": [ { "relation": "UPSTREAM", "jobDisplayName": "release", "number": 88, "result": "SUCCESS", "url": "related/release/88/" } ],
  "runAgain": { "editableParameters": [ { "name": "DEVICE", "type": "choice", "choices": ["a","b"], "value": "a" } ] }
}
```

A key is present only when its section is included and allowed. Nothing else about the build, job or controller is returned: no actions, change sets, culprits, other parameters or URLs to the job (FR-015).
