# Contract: Holder HTTP interface (`/share/…`)

Used by link holders, who have no Jenkins identity. Served by `jenkins.sharing.holder.SharedLinkRootAction`. `<base>` is the resource root URL when one is configured, otherwise the Jenkins root URL. `<id>` is 43 URL-safe Base64 characters.

## Order of checks (every request)

1. Feature available (start-up switch) — else 404.
2. Path matches a route below with an allowed method — else 404.
3. Link with `SHA-256(id)` exists and its build still exists (same start timestamp) — else 404.
4. Feature enabled, link not revoked, not expired, sharing allowed for the job and every enclosing folder — else **410** "This link is no longer available".
5. The route's section is on the link and still available controller-wide — else 404.
6. Route-specific checks (related reachability, download limit, run limits).

No build content, cached or otherwise, is read before step 5 succeeds. The 404 response is one fixed body and header set for every cause, including "exists but not allowed". The 410 body contains no label, job or build information.

## Routes

| Method | Path under `<base>share/<id>/` | Section | Response |
|---|---|---|---|
| GET | `` (must end in `/`; without it → redirect to add it) | – | HTML page: Summary + the link's sections. Counts one view. |
| GET | `api/json` | – | JSON document below. No query parameters are honoured (`tree`, `depth`, `pretty`, `jsonp` are ignored). |
| GET | `console` | CONSOLE | HTML page with the full annotated console. |
| GET | `console/progressive?start=<n>` | CONSOLE | HTML fragment from byte offset `n`; headers `X-Text-Size`, and `X-More-Data: true` while the build is running. |
| GET | `consoleText` | CONSOLE | `text/plain` attachment. |
| GET | `artifact/<relative path>` | ARTIFACTS | File download (attachment, original file name). Supports `Range` (single range) and `If-Range`; `206`/`416` as usual. May answer **403** "This link's downloads have been used. Ask the sender for a new link." |
| GET | `artifacts.zip` | ARTIFACTS | All artifacts as one archive; uses one download; not resumable. Same 403. |
| GET | `rerun` | RERUN | Confirmation form (changeable parameters only). Changes nothing. |
| POST | `rerun` | RERUN | Form fields: `confirm` (value from the form), `param.<name>` for changeable parameters. `303` back to the page on success. **403** when the link's runs are used up; **409** when a run from this link is in progress, the job is disabled, or its parameters changed; **400** for an invalid or expired `confirm` or an invalid value. Nothing is queued on any error. |
| GET | `related/<job full name>/<number>/` | RELATED | HTML page: Summary, Console/Tests if on the link, related list. |
| GET | `related/<job full name>/<number>/api/json` | RELATED | JSON document below without `artifacts`, `downloads`, `rerun`, `runs`. |
| GET | `related/<job full name>/<number>/console`, `…/console/progressive`, `…/consoleText` | RELATED + CONSOLE | As above, for the related build. |

Outside the link: `GET <base>share/assets/holder.css` and `holder.js` (fixed allow-list, cacheable, no link content). Everything else under `/share/` is 404. `HEAD` is accepted wherever `GET` is and never counts a view or a download.

## Headers on every link response

`Cache-Control: private, no-store` · `Referrer-Policy: no-referrer` · `X-Robots-Tag: noindex, nofollow` · `X-Content-Type-Options: nosniff` · `X-Frame-Options: DENY` · the Content-Security-Policy from research R3. Artifact responses additionally: `Content-Disposition: attachment; filename=…`, `Content-Type: application/octet-stream`, `Content-Security-Policy: sandbox`, `Accept-Ranges: bytes`.

No cookie is set and no session is created.

## `api/json` document

Fixed shape. A key for a section is **absent** when the link does not include that section.

```json
{
  "label": "RC2 for vendor",
  "expiresAt": "2027-01-02T10:00:00Z",
  "build": {
    "jobDisplayName": "firmware-release",
    "displayName": "#128",
    "number": 128,
    "building": false,
    "result": "SUCCESS",
    "startTime": "2026-12-26T09:14:03Z",
    "durationMillis": 734000,
    "descriptionHtml": "…",
    "causes": ["Started by user Alice Example"]
  },
  "console": { "textUrl": "consoleText", "htmlUrl": "console" },
  "tests": { "total": 412, "failed": 2, "skipped": 5,
             "failedTests": [ { "name": "…", "durationMillis": 31 } ] },
  "artifacts": [ { "path": "out/image.bin", "fileName": "image.bin", "size": 73400320, "url": "artifact/out/image.bin" } ],
  "downloads": { "limit": 3, "used": 1, "exhausted": false },
  "related": {
    "upstream":   [ { "jobName": "compliance-scan", "number": 77, "result": "SUCCESS", "url": "related/compliance-scan/77/" } ],
    "downstream": [ ],
    "truncated": false
  },
  "rerun": { "available": true, "changeableParameters": [ { "name": "DEVICE_MODEL", "type": "choice", "choices": ["A1", "B2"], "value": "A1" } ] },
  "runs": [ { "number": 131, "building": true, "result": null } ]
}
```

Rules: all URLs are relative to the link address; `descriptionHtml` and console HTML are the filtered markup of research R8; `causes` follow research R9; no field carries the link id, the reference, the sharer's id, delivery destinations, or a controller URL.
