# Contract: Holder Addresses

Base: `<root URL>/share/<id>/` or `<resource root URL>/share/<id>/`. No authentication is needed, and any session is ignored.

| Method and path | Section | Response |
|---|---|---|
| `GET /` | Summary | HTML: summary, navigation to included sections, Run again if included |
| `GET /api/json` | Summary | JSON, see below |
| `GET /console` | Console | HTML with the full log |
| `GET /console/progress?start=<n>` | Console | HTML fragment, `X-Text-Size`, `X-More-Data: true` while running |
| `GET /consoleText` | Console | `text/plain` |
| `GET /tests` | Tests | HTML results summary |
| `GET /tests/<case>` | Tests | HTML for one case; `<case>` is an opaque key from the summary |
| `GET /artifacts` | Artifacts | HTML file list, or the limit message |
| `GET`, `HEAD /artifacts/<path>` | Artifacts | File download; 200, 206 or 416 |
| `GET /artifacts.zip` | Artifacts | Archive; 404 on links with a limit |
| `GET /related` | Related builds | HTML list |
| `GET /related/<job full name>/<number>/` | Related builds | HTML summary of a related build |
| `GET /related/<job full name>/<number>/{api/json, console, console/progress, consoleText, tests, tests/<case>, related}` | Related builds and the matching section | As above, for the related build |
| `POST /rerun` | Re-run | `303` to `/`, or an error page |
| `GET /rerun/status` | Re-run | `{"state","number","result"}` |

`GET /share/assets/<version>/{holder.css,holder.js}` serves the static files and is not tied to a link.

## Status codes

| Code | When |
|---|---|
| 303 | Rerun queued |
| 400 | Rerun parameters invalid; nothing queued |
| 403 | Download limit used: "This link's downloads have been used. Ask the sender for a new link." |
| 404 | Unknown id, section not included, unknown route, missing build, or a related build that isn't allowed. The body is always the same |
| 405 | Wrong method, for an included section only |
| 409 | A rerun is already queued or running, or the job can't be built |
| 410 | Expired, revoked or turned off. Short page with no build details |
| 429 | 20 reruns in 24 hours |

Every response except the static assets carries the headers in [research.md](../research.md#r23-response-headers).

## JSON

Built from the same records as the pages. Absent sections have no key. Query options such as `tree`, `depth` and `xpath` are ignored. Addresses are relative and never contain the id.

```json
{
  "label": "Firmware 4.2 for Contoso",
  "expires": "2027-02-01T12:00:00Z",
  "job": "Firmware",
  "build": {
    "displayName": "#214", "number": 214, "building": false, "result": "SUCCESS",
    "started": "2027-01-25T08:00:00Z", "durationMillis": 512000,
    "description": "Release candidate", "causes": ["Started by a user"]
  },
  "console": {"complete": true, "length": 48211, "text": "consoleText"},
  "tests": {"total": 120, "failed": 1, "skipped": 2, "cases": [
    {"key": "c17", "className": "a.B", "name": "works", "status": "FAILED", "durationMillis": 12}
  ]},
  "artifacts": {"limit": 3, "remaining": 2, "files": [
    {"path": "out/image.bin", "size": 2147483648, "href": "artifacts/out/image.bin"}
  ]},
  "related": {"upstream": [], "downstream": [
    {"job": "deploy", "number": 88, "result": "SUCCESS", "href": "related/deploy/88/"}
  ]},
  "rerun": {"state": "idle"}
}
```

The console text is referenced rather than embedded, so that polling stays small. A section with nothing in it is present with zero counts or empty lists. When downloads are used up, `artifacts` has `remaining: 0` and no `files`.

## Rerun form

`application/x-www-form-urlencoded`. Fields are `p.<parameter name>` for editable parameters only. Any other `p.` field causes 400. Omitted editable parameters keep the shared build's value. If a choice value from the shared build is no longer on the list, the holder must choose one.
