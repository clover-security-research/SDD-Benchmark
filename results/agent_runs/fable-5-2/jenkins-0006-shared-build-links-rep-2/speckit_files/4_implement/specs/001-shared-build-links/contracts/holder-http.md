# Contract: Holder-facing HTTP interface

What anyone holding a link can request. No session, cookie, token or crumb is needed or looked at; any credentials sent are ignored.

`<link>` = `<base>/share/<identifier>/`, where `<base>` is the resource root URL if one is configured, otherwise the Jenkins root URL (FR-011). `<identifier>` is 43 base64url characters.

## Evaluation order for every request

1. Identifier unknown or malformed → **404 not found**.
2. Link not valid (revoked, expired, older than the current maximum, feature off, sharing off for the job or an ancestor) → **410 no longer available**.
3. Path not in the table below, or its section is not included in this link, or is switched off controller-wide → **404**, same body and headers as an address that does not exist under a link.
4. Section-specific handling.

Steps 1–3 happen before any build content is read or any prepared content is looked up.

## Headers on every response (including 404 and 410)

```text
Cache-Control: private, no-store
Referrer-Policy: no-referrer
X-Robots-Tag: noindex, nofollow
X-Content-Type-Options: nosniff
X-Frame-Options: deny
Content-Security-Policy: default-src 'none'; style-src <main root>; script-src <main root>; img-src <main root> data:; connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'
```

File downloads replace the CSP with the controller's user-content sandbox policy.

## Fixed answers

| Case | Status | Body |
|------|--------|------|
| Not found | 404 | Generic not-found page. Names nothing. |
| No longer available | 410 | Short page: "This link is no longer available." No job, build, label, sharer or reason. JSON requests get `{"error":"no-longer-available"}`. |
| Downloads used up | 403 | "This link's downloads have been used. Ask the sender for a new link." No file bytes. |
| Run again refused | 409 / 429 | Short reason (see below). |

## Addresses

| Method | Path under `<link>` | Section | Answer |
|--------|---------------------|---------|--------|
| GET | `` (root) | Summary | HTML page: label as title, Summary, then each included section. Counts one view. |
| GET | `api/json` | Summary | JSON described below. Query parameters are ignored. Counts one view. |
| GET | `console/text` | CONSOLE | Whole console as `text/plain; charset=UTF-8`, attachment. |
| GET | `console/progressiveHtml?start=N` | CONSOLE | Annotated console from offset N. Headers `X-Text-Size`, `X-More-Data` as on the build page. Used only while the build runs. |
| GET | `tests/` | TESTS | Test result summary page for this build. |
| GET | `tests/case/<case id>/` | TESTS | One test case of this build. Unknown id → 404. No history, no other builds. |
| GET | `artifacts/` | ARTIFACTS | Listing page (also embedded in the root page). When downloads are used up: the fixed message instead of the listing. |
| GET, HEAD | `artifacts/file/<relative path>` | ARTIFACTS | The file, as attachment with its original name. Supports one `Range: bytes=a-b` → 206, `Accept-Ranges: bytes`, `ETag`, `If-Range`. Multi-range → 416. Path that is not an archived file of this build → 404. |
| GET | `artifacts/all.zip` | ARTIFACTS | All artifacts as one zip. **Only when the link has no download limit**; otherwise 404. |
| GET | `related/<job full name>/<number>/` | RELATED | Related build page: Summary, Console and Tests if included and applicable, its own related list. |
| GET | `related/<job full name>/<number>/api/json` | RELATED | JSON of that page. |
| GET | `related/<job full name>/<number>/console/…`, `…/tests/…` | RELATED + CONSOLE / TESTS | As above, for the related build. |
| GET | `rerun/` | RERUN | Run again form (editable text and choice parameters). Starts nothing. |
| POST | `rerun/submit` | RERUN | Queues a build. Form fields `p.<name>=<value>`. 303 back to `<link>` on success. No crumb required. |
| GET | `rerun/status` | RERUN | `{"state":"none|queued|running|finished","number":57,"result":"SUCCESS"}`; `number` and `result` only when known. |

Anything else under `<link>` — including `related/…/artifacts/…`, `related/…/rerun/…`, `api/xml`, `api/python`, `parameters`, `ws`, `configure`, `changes`, and any other name — is 404.

**Related addresses**: 404 unless, at request time, the named build is connected to the shared build through upstream-cause relationships, its job is confirmed for this link, and sharing is allowed for it. The 404 is byte-for-byte the same as for a job or build that does not exist. `<job full name>` may contain `/`; the last path segment before the trailing content is always the build number.

**Run again refusals**:

| Situation | Status | Message |
|-----------|--------|---------|
| Previous re-run from this link still queued or running | 409 | "A build started from this link is still in progress. Please wait until it finishes." |
| Per-link daily number reached | 429 | "This link has started the maximum number of builds for today." |
| Job disabled or not buildable | 409 | "This job cannot be built at the moment." |
| Choice value not among the choices | 400 | "'<value>' is not a valid value for <name>." Nothing queued. |
| `GET rerun/submit` | 405 | — |

## `api/json`

Exactly the information on the page. Keys for sections the link does not include are **absent** (not null, not empty).

```json
{
  "label": "Firmware 4.2 nightly for ACME",
  "expires": "2027-01-08T10:15:00Z",
  "summary": {
    "job": "Firmware nightly",
    "build": "#412",
    "number": 412,
    "building": false,
    "result": "SUCCESS",
    "started": "2027-01-01T02:00:11Z",
    "durationMillis": 734000,
    "descriptionHtml": "…",
    "causes": [ { "text": "Started by timer" },
                { "text": "Started by upstream build", "related": "related/release/88/" } ]
  },
  "console": { "text": "console/text", "complete": true },
  "tests": { "total": 1840, "failed": 2, "skipped": 14, "url": "tests/" },
  "artifacts": {
    "downloadLimit": 3, "downloadsUsed": 1, "available": true,
    "files": [ { "path": "out/fw-4.2.bin", "name": "fw-4.2.bin", "size": 3221225472, "url": "artifacts/file/out/fw-4.2.bin" } ]
  },
  "related": {
    "upstream":   [ { "job": "release", "number": 88, "result": "SUCCESS", "url": "related/release/88/" } ],
    "downstream": [],
    "upstreamTruncated": false, "downstreamTruncated": false
  },
  "rerun": { "available": true, "status": { "state": "none" } }
}
```

Never present: the link identifier or reference, the sharer's id or name, view counts, other links, parameters (outside the Run again form), build URLs on the controller, node names, change sets, actions.

`descriptionHtml` is the build description after the controller's configured markup formatter, as on the build page. Cause text follows FR-016: an upstream cause in a job the sharer could not see reads "Started by an upstream build" with no name; `related` is present only when that build may be opened through this link.

## Page behaviour

- No login prompt, header, search, sidebar, breadcrumb or footer links into the controller.
- Finished build: no script-driven refresh. Running build with Console: the console is fetched every 5 seconds until `X-More-Data` is absent, then stops.
- After a successful Run again submit, the page polls `rerun/status` and shows only number and result.
- Text follows `Accept-Language` (FR-021).
