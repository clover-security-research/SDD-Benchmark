# Contract: Holder HTTP Interface

**Audience**: Link holders with no Jenkins account. **Credential**: the link ID in the URL is the only credential (FR-040). No session, crumb or API token is needed, except that Run again POST is exempt from the crumb check only (research.md Decision 4).

**Base**: `<root URL>/share/<id>/` (or the resource root URL when it is configured, FR-003).

## Common rules

- Every request is first checked by `ShareLinkAccess` (data-model.md, derived access decision). The result decides the status code below.
- Responses never include links to Jenkins pages outside the link (FR-009, FR-042).
- Holder text is localised where a translation exists, and falls back to English (spec Open question 4).
- Holder pages use the standard Jenkins look only (spec Open question 3). No sidebar, breadcrumb, search box or login prompt (FR-009).

## Access results

| Condition | Status | Body |
|-----------|--------|------|
| Unknown `id` | 404 Not Found | Standard not-found page (FR-041, spec US3 scenario 5) |
| Build deleted (link removed) | 404 Not Found | Same as unknown id (spec Assumptions, deleted build) |
| Revoked, expired, job or folder sharing off, controller feature off | 410 Gone | Short page: "This link is no longer available." (FR-041) |
| Live link | 200 OK (or the route's status) | Requested content |

Revoked and expired links return the same "gone" page, so they are not distinguishable from switched-off links (FR-041).

## Routes

| Method | Path | Sections needed | Response |
|--------|------|-----------------|----------|
| GET | `/share/<id>/` | none (Summary always) | HTML: Summary (job display name, build display name and number, result, start time, duration, description, causes). Lists only the sections on the link. Running builds refresh the Console every 5 seconds until the build finishes (FR-010). Finished builds are static. |
| GET | `/share/<id>/api/json` | none | JSON with the same content as the page, limited to the link's sections (FR-011). Schema in the table below. |
| GET | `/share/<id>/console/` | CONSOLE | HTML console with the same annotations and masking as the build page (FR-012). Refreshes while running. |
| GET | `/share/<id>/console/text` | CONSOLE | `text/plain` full console (FR-012). Attachment with file name `console-<job>-<number>.txt`. |
| GET | `/share/<id>/tests/` | TESTS | HTML results summary and link to each case (FR-013). |
| GET | `/share/<id>/tests/<case>/` | TESTS | HTML per-case page (FR-013). Unknown case → 404. |
| GET | `/share/<id>/artifacts/` | ARTIFACTS | HTML artifact list. When the limit is reached, shows "This link's downloads have been used. Ask the sender for a new link." (FR-022). |
| GET | `/share/<id>/artifacts/<path>` | ARTIFACTS | File with its original file name (FR-019). Supports single-range `Range: bytes=N-` for resume (FR-019). Limit rules: see Downloads below. |
| GET | `/share/<id>/related/` | RELATED_BUILDS | HTML upstream chain and downstream builds, each with job name, number and result (FR-014). Computed on each view (FR-018). |
| GET | `/share/<id>/related/<job full name>/<number>/` | RELATED_BUILDS, plus the link's CONSOLE and TESTS | Related build page: Summary, and Console and Tests if the link includes them. Never Artifacts, download controls or Run again (FR-016). The related page has its own related list (FR-017). |
| POST | `/share/<id>/run-again/` | RERUN | Queues a new build of the same job (FR-023). Accepts edited string and choice parameters only (FR-024). Redirects to the new build's holder view under the same link (FR-026). Crumb-exempt (FR-044). |
| GET | `/share/<id>/run-again/status/<number>` | RERUN | Holder view of the queued build's number and result, updated until the holder leaves (FR-026). |

Routes for sections that are not on the link return 404 (SC-003), the same as an unknown path. They do not return the content.

### Related builds: refusal rules

- A related build whose job has sharing off is not listed and returns 410 if requested directly (spec User Story 6, scenario 5).
- A related build is only shown when the link includes RELATED_BUILDS (FR-014).

## Downloads

Rules from FR-019 to FR-022 and research.md Decision 6.

| Request | Result |
|---------|--------|
| First request for the file, no range, and `downloadsCompleted + active reservations < limit` (or no limit) | Reservation started. 200 OK with the file. |
| Same as above but no capacity left | 403 Forbidden with "This link's downloads have been used. Ask the sender for a new link." (FR-022). |
| `Range: bytes=N-` where N equals the open session's bytes delivered | Continues the same reservation. 206 Partial Content (FR-021). |
| `Range: bytes=N-` with no open session at offset N | Treated as a new download (reservation check applies). |
| Final byte delivered | Reservation committed, `downloadsCompleted` +1 (FR-021). |
| Connection closed before the final byte | Reservation released after the idle timeout (10 minutes). Count unchanged (spec US9 scenario 3). |
| Other sections after the limit is reached | Still 200 (spec US9 scenario 4). |

## JSON representation (`/share/<id>/api/json`)

Same content as the page, limited to the link's sections. Produced from the same `ShareLinkPage` model so the two cannot differ (FR-011).

```json
{
  "link": { "label": "string", "expiresAt": "ISO-8601 or null", "downloadLimit": 3, "downloadsRemaining": 2 },
  "build": {
    "jobFullName": "folder/job",
    "number": 42,
    "displayName": "#42",
    "jobDisplayName": "job",
    "result": "SUCCESS | FAILURE | UNSTABLE | ABORTED | null (running)",
    "building": false,
    "startTime": "ISO-8601",
    "duration": 123456,
    "description": "string or null",
    "causes": ["string"]
  },
  "console": { "available": true, "url": "/share/<id>/console/", "textUrl": "/share/<id>/console/text" },
  "tests": { "available": true, "passCount": 10, "failCount": 0, "skipCount": 0, "cases": "/share/<id>/tests/" },
  "artifacts": { "available": true, "files": [ { "path": "dist/app.zip", "size": 1234, "url": "/share/<id>/artifacts/dist/app.zip" } ] },
  "relatedBuilds": { "available": true, "upstream": [], "downstream": [] },
  "rerun": { "available": true, "parameters": [ { "name": "HW", "type": "choice", "editable": true, "value": "x64", "choices": ["x64", "arm64"] } ] }
}
```

Fields for sections not on the link are omitted, not set to `false` or `null`, so the JSON does not reveal that a section exists (FR-011, SC-003). The `artifacts.files` entries and `tests` counts are included only when the section is on the link.

`downloadsRemaining` is shown only when a limit is set and ARTIFACTS is on the link.

## Caching

- Finished build: HTML and JSON are cached for 10 minutes, shared by all links to the build that have the same section set (FR-058, research.md Decision 8).
- Running build: never cached (FR-058). The console refresh (FR-010) reads the live log.
- Access checks are never cached (SC-004).
