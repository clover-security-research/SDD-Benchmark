# Contract: Link-holder addresses (`/share/<id>/…`)

Everything a link holder can reach. No session, crumb or API token is needed or consulted; the caller's identity, if any, is ignored (FR-025). Base: `<resource root URL>` if configured, else `<root URL>`. When a resource root URL is configured, the same paths on the main root URL answer `307` to the resource root URL.

## Checks applied to every address below, on every request

| Order | Condition | Response |
|---|---|---|
| 1 | Feature unavailable or disabled | `410` fixed page |
| 2 | Unknown `<id>` (any shape) | `404` fixed page |
| 3 | Revoked, expired, or sharing off for the job or an ancestor | `410` fixed page |
| 4 | Build or job gone, or build identity mismatch | `404` fixed page (link removed) |
| 5 | Address needs a section the link lacks or that is off controller-wide | `404` fixed page |
| 6 | Any path not in the table below | `404` fixed page |

The fixed pages contain no job, build, label or sharer information. `410` text: "This link is no longer available."

## Response headers on every response

`Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: deny`, `Cross-Origin-Opener-Policy: same-origin`, `X-Robots-Tag: noindex, nofollow`, and the controller's Content-Security-Policy. No `Set-Cookie`.

## Addresses

| Method | Path | Section | Result |
|---|---|---|---|
| GET | `/share/<id>/` | none | HTML page: label as title, Summary, and the link's sections |
| GET | `/share/<id>/api/json` | none | JSON view of the same information (schema below). JSON only |
| GET | `/share/<id>/console/` | CONSOLE | Full annotated console as HTML |
| GET | `/share/<id>/console/progressiveHtml?start=<offset>` | CONSOLE | Console increment; headers `X-Text-Size`, `X-More-Data` |
| GET | `/share/<id>/console/text` | CONSOLE | `text/plain` attachment |
| GET | `/share/<id>/tests/` | TESTS | Test summary and case list |
| GET | `/share/<id>/tests/case/<caseId>/` | TESTS | One test case |
| GET | `/share/<id>/artifacts/` | ARTIFACTS | Artifact list with downloads used/limit |
| GET, HEAD | `/share/<id>/artifacts/file/<relative path>` | ARTIFACTS | Attachment under the original name. `Accept-Ranges: bytes`; single-range `Range` gives `206` |
| GET | `/share/<id>/artifacts/all.zip` | ARTIFACTS | All artifacts as one archive; one download; not resumable |
| GET | `/share/<id>/related/` | RELATED | Related-build list (also on the main page) |
| GET | `/share/<id>/related/<job full name>/<number>/` | RELATED | Related build page: Summary, Console/Tests if on the link, its own related list |
| GET | `/share/<id>/related/<job full name>/<number>/api/json` | RELATED | JSON for the related page |
| GET | `/share/<id>/related/<job full name>/<number>/console/…` | RELATED + CONSOLE | As the console addresses above |
| GET | `/share/<id>/related/<job full name>/<number>/tests/…` | RELATED + TESTS | As the tests addresses above |
| GET | `/share/<id>/rerun/` | RERUN | Run-again form: editable string and choice parameters only |
| POST | `/share/<id>/rerun` | RERUN | Queue a build. Body `application/x-www-form-urlencoded`, `name=value` per edited parameter |
| GET | `/share/<id>/rerun/status` | RERUN | JSON list of builds started through this link |

`<job full name>` is the job's full name with `/` between folder segments, each segment URL-encoded. There are no `artifacts` or `rerun` addresses under `related/…`.

### Related-build refusals

`404` (identical to "no such build") when the named build is not reachable from the link's shared build through upstream-cause relationships, when any build on the only connecting path is ineligible, or when the named build itself is ineligible (its job has sharing off, or the link's sharer could not read its job).

### Artifact download responses

| Case | Response |
|---|---|
| Path is not an archived artifact of the build | `404` |
| Slot available, or request continues an open download without re-requesting bytes | `200` / `206` |
| Limit used up | `403`, `text/plain`: "This link's downloads have been used. Ask the sender for a new link." |
| Unsatisfiable range | `416` |

### Run again responses

| Case | Response |
|---|---|
| Queued | `303` to `/share/<id>/` (the page then shows the new build's number and result) |
| Choice value not among the job's choices | `400` page naming the parameter; nothing queued |
| Job disabled or not buildable | `404` |
| Not POST | `405` |

Submitted names that are not string or choice parameters of the shared build are ignored.

## `api/json` schema

```text
{
  "label": string,
  "build": {
    "jobDisplayName": string, "displayName": string, "number": int,
    "result": "SUCCESS"|"UNSTABLE"|"FAILURE"|"NOT_BUILT"|"ABORTED"|null,
    "building": boolean, "startTime": epoch-millis, "duration": millis,
    "description": string|null, "causes": [string]
  },
  "sections": ["console"|"tests"|"artifacts"|"related"|"rerun"],   // effective sections
  "console":   { "length": long, "textUrl": string }                         // only if included
  "tests":     { "total": int, "failed": int, "skipped": int, "passed": int,
                 "cases": [ { "id": string, "className": string, "name": string,
                              "status": string, "duration": seconds } ] }    // only if included
  "artifacts": { "files": [ { "path": string, "size": long, "url": string } ],
                 "downloadLimit": int|null, "downloadsUsed": int }           // only if included
  "related":   { "upstream":   [ { "jobName": string, "number": int, "result": string|null, "url": string } ],
                 "downstream": [ same ] }                                    // only if included
  "rerun":     { "available": boolean,
                 "builds": [ { "number": int|null, "result": string|null, "building": boolean } ] } // only if included
}
```

A key for a section that is not included is absent. The response never contains the link id or address of any other link, the sharer's identity, view counts, delivery records, secret parameter values, or any controller URL outside `/share/<id>/`. Related-page JSON has the same shape without `artifacts` and `rerun`.
