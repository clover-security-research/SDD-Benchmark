# Contract: Holder HTTP interface (`/share/<id>/…`)

Unauthenticated. Served by `jenkins.share.ShareRootAction` (`UnprotectedRootAction`, URL name
`share`). `<base>` is the resource root URL when one is configured, and otherwise the Jenkins root
URL (research R3). When a resource root URL is configured, the same paths on the main domain answer
`302` to `<base>`.

This is a **closed whitelist**: every path not listed here, under any `/share/<id>/` prefix, returns
`404` with the generic not-found page.

## Common response rules

| Condition (evaluated on **every** request, in order) | Status | Body |
|---|---|---|
| Too many unknown-id lookups from this client (> 20/min) | `429` + `Retry-After` | generic text |
| Unknown id (no such link, or build/job deleted) | `404` | generic "not found" page, identical for every unknown id |
| Link revoked / expired / feature disabled / sharing off for job or ancestor | `410` | "This link is no longer available." page with no build details |
| Path names a section not in the **effective sections** | `404` | generic not-found page |
| Otherwise | as below | |

Headers on every response under `/share/`:

```text
Referrer-Policy: no-referrer
X-Robots-Tag: noindex, nofollow
X-Frame-Options: DENY
X-Content-Type-Options: nosniff
Content-Security-Policy: … frame-ancestors 'none' …
Cache-Control: private, no-cache        (200/206/304 holder content)
Cache-Control: no-store                 (404/410/429/403 responses)
```

No `Set-Cookie` is issued by share endpoints. Requests carrying a Jenkins session are treated exactly
like anonymous ones.

## Shared-build endpoints

| Method & path | Section required | Response |
|---|---|---|
| `GET /share/<id>/` | — | HTML page: Summary + effective sections. No sidebar, breadcrumb, search or login link. `ETag` supported. |
| `GET /share/<id>/api/json` | — | JSON (schema below). Only Summary + effective sections. |
| `GET /share/<id>/console` | CONSOLE | HTML console (annotated, masked, truncated like the build page, `?full=true` for the full log). Running builds poll `logText/progressiveHtml` every 5 s. |
| `GET /share/<id>/consoleText` | CONSOLE | `text/plain; charset=UTF-8`, `Content-Disposition: attachment; filename="<job>-<number>.log"` |
| `POST /share/<id>/logText/progressiveHtml?start=N` | CONSOLE | Existing progressive-text protocol (`X-Text-Size`, `X-More-Data`). |
| `GET /share/<id>/tests/` | TESTS | Test summary: totals and suites. |
| `GET /share/<id>/tests/<suiteIdx>/` | TESTS | Suite page. |
| `GET /share/<id>/tests/<suiteIdx>/<caseIdx>/` | TESTS | Case page (status, duration, escaped error message and stack trace). |
| `GET /share/<id>/artifacts/` | ARTIFACTS | Listing (path, size) + "downloads left" or the exhausted message. |
| `GET /share/<id>/artifacts/<relative path>` | ARTIFACTS | File download (rules below). |
| `GET /share/<id>/related/` | RELATED | Upstream and downstream lists with truncation flags. |
| `GET /share/<id>/related/<job full name, `/`-separated, each segment URL-encoded>/<number>/` | RELATED | Related page: Summary + CONSOLE/TESTS if effective + its own related list. `404` unless the build is in the link's filtered related set (FR-022, FR-023, FR-025). |
| `GET /share/<id>/related/<job>/<number>/{console,consoleText,tests/…,api/json}` | RELATED + that section | As above, for the related build. There is never an `artifacts` or `rerun` path under `related/`. |
| `GET /share/<id>/rerun` | RERUN | `405` |
| `POST /share/<id>/rerun` | RERUN | Form fields `shareToken` (required), plus `name=value` per parameter. See below. |
| `GET /share/<id>/reruns/<n>/` | RERUN | Summary-only page of the n-th re-run started through this link. |

## Artifact download rules

1. Resolve `<relative path>` under the artifact root. Reject `..`, empty segments and anything that
   is not a descendant of the root → `404`.
2. `SharedLinkStore.reserveDownload(link, path)`:
   - `NEW` / `RESUME` → continue.
   - `EXHAUSTED` → `403` with the page "This link's downloads have been used. Ask the sender for a new link."
3. Response:
   - Full file: `200`, `Accept-Ranges: bytes`, `Content-Length`, `ETag`, `Last-Modified`.
   - `Range: bytes=a-b` (single range) → `206` + `Content-Range`.
   - Unsatisfiable range → `416` + `Content-Range: bytes */<size>`.
   - Multi-range → `200` full body.
   - `If-Range` mismatch → `200` full body.
   - Always `Content-Type: application/octet-stream` and
     `Content-Disposition: attachment; filename="<ascii fallback>"; filename*=UTF-8''<original name>`.
4. The check in step 2 and the link status checks run **before** any byte is written. A connection
   resumed after revocation therefore gets `410`.

## Run again

`POST /share/<id>/rerun` (exempt from session crumbs only for this path; link token required):

| Check | Failure |
|---|---|
| `shareToken` valid HMAC for this link, issued ≤ 60 min ago | `403` |
| Re-run effective (feature on, not disabled controller-wide, link includes RERUN) | `404` |
| Job buildable, sharing allowed, sharer resolvable and has Item/Build | `409` with "Run again is not available right now." |
| No active re-run for this link | `429` "A re-run from this link is already queued or running." |
| Fewer than 10 re-runs today for this link | `429` "This link has reached today's re-run limit." |
| Choice value not in the parameter's choices | `400` |

Success: `303 See Other` → `/share/<id>/reruns/<n>/`. Parameter handling is described in research R15.

## JSON schema (`api/json`)

```json
{
  "_class": "jenkins.share.SharedBuildPage",
  "label": "string",
  "expiresAt": "2026-12-20T10:00:00Z",
  "sections": ["CONSOLE", "TESTS", "ARTIFACTS", "RELATED", "RERUN"],
  "build": {
    "job": "display name",
    "jobFullName": "folder/job",
    "displayName": "#42",
    "number": 42,
    "result": "SUCCESS | UNSTABLE | FAILURE | NOT_BUILT | ABORTED | null",
    "building": false,
    "timestamp": 1765620000000,
    "duration": 123456,
    "description": "string (formatted HTML) | null",
    "causes": ["Started by user Alice"]
  },
  "console": { "url": "console", "textUrl": "consoleText" },
  "tests": { "total": 120, "failed": 2, "skipped": 3, "passed": 115, "url": "tests/" },
  "artifacts": {
    "downloadLimit": 3, "downloadsUsed": 1, "exhausted": false,
    "files": [{ "path": "out/fw.img", "name": "fw.img", "size": 2147483648, "url": "artifacts/out/fw.img" }]
  },
  "related": {
    "upstream": [{ "jobFullName": "a", "number": 7, "result": "SUCCESS", "url": "related/a/7/" }],
    "downstream": [],
    "upstreamTruncated": false,
    "downstreamTruncated": false
  },
  "rerun": { "available": true, "last": { "number": 43, "result": null, "building": true } }
}
```

Keys for sections that are not effective are **absent**, not `null`. No other keys exist. No `tree`,
`depth`, `xpath` or `jsonp` parameters are honoured. Related-build JSON (`related/<job>/<n>/api/json`)
uses the same shape without `artifacts`, `rerun`, `label` and `expiresAt`.
