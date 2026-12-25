# Contract: Holder Web Interface

**Audience**: people with a link and no Jenkins account. **Auth**: none. The link identifier in the address is the only credential.

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data**: [../data-model.md](../data-model.md)

All paths are relative to the controller's root URL, or to the resource (second) domain when one is configured (FR-003, spec edge case). Responses are described by status and content, not by markup.

## Common rules

- Every request resolves the identifier through the controller index, then checks LIVE state (data-model.md section 1). Unknown identifier: `404 Not Found`, with no difference from any other not-found page (FR-037).
- Known but not LIVE: `410 Gone` with a short explanatory page (revoked, expired, sharing off for the job or folder, or controller switch off). The page never shows the build's content (FR-034, FR-035).
- Responses carry `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`, and a Content-Security-Policy that disallows third-party scripts. Running-build responses carry `Cache-Control: no-store`.
- No login prompt, sidebar, breadcrumb to the job, or search box is rendered (FR-006).
- Holder pages are translated where the locale is available, with English fallback (FR-050).

## Routes

### GET `/share/<id>/`: link page

Shows the build's job display name, build display name and number, result, start time, duration, description and causes (US1 scenario 4), then one section per included section, in this order: Summary, Console, Tests, Artifacts, Related builds, Run again.

| Included section | Content |
|------------------|---------|
| Summary (always) | the fields above |
| Console | full console output, annotations removed, HTML-escaped; for running builds, refreshed every 5 seconds from `/share/<id>/console` (FR-007) |
| Tests | test results summary and cases |
| Artifacts | list with original names and sizes; each entry links to its download |
| Related builds | upstream chain, then downstream builds, each with job full name, build number and result (FR-009) |
| Run again | parameter form for string and choice values (FR-018, FR-019) |

Not-included sections do not appear and their data is not in the response (FR-049). Views are counted per link (FR-042).

Status: `200 OK` when LIVE; `404` or `410` otherwise.

### GET `/share/<id>/api/json`: JSON form

Same content and the same access rules as the page (FR-008). Keys mirror the sections: `summary`, `console` (when included), `tests`, `artifacts`, `relatedBuilds`, `rerun`. Each section appears only when included.

Status: `200 OK` when LIVE; `404` or `410` otherwise.

### GET `/share/<id>/console`: console fragment for running builds

Returns the console text since the given offset, so the page can refresh every 5 seconds (FR-007). Query: `start` (byte offset, default 0). Response headers include the next offset. Returns `410 Gone` when the build has finished and the page should stop refreshing. Available only when CONSOLE is included.

### GET `/share/<id>/artifact/<relative path>`: artifact download

Only when ARTIFACTS is included and the path is in the build's archived list (FR-039).

Request headers:
- `Range: bytes=<start>-[<end>]` (optional). Single range only.

Responses:
- `200 OK` with the whole file and `Content-Disposition: attachment; filename="<original name>"` (US3 scenario 1).
- `206 Partial Content` with `Content-Range: bytes <start>-<end>/<total>` for a valid range (FR-014).
- `416 Range Not Satisfiable` for a start beyond the end or a malformed range. No download is counted (spec edge case).
- `403 Forbidden` with "This link's downloads have been used. Ask the sender for a new link." when `downloadsUsed >= downloadLimit` and the request does not continue a partial download (FR-017). Other sections keep working (US3 scenario 4).
- `410 Gone` when not LIVE.

Counting (FR-016): one download per file, counted when its last byte is delivered. A request that continues an in-progress download from the expected offset is part of the same download. See research.md R-5.

### GET `/share/<id>/related/<job full name>/<number>/`: related build page

Only when RELATED_BUILDS is included, and only for a build that is in the link's upstream chain or downstream builds (FR-010). The job full name is checked against the relation data before anything is read. The job's sharing flags must allow sharing (spec Assumptions).

Shows Summary, Console and Tests only (FR-011). Has its own Related builds list (FR-012), which lets a holder move along the chain.

Status: `200 OK`; `404` when the build is not related to this link or its job disallows sharing (not listed, not reachable, spec edge case); `410` when the link is not LIVE.

### POST `/share/<id>/rerun`: Run again

Only when RERUN is included and the job is not disabled and is buildable (FR-046). Form fields: one per editable string or choice parameter, by name. Boolean parameters keep the shared build's value and cannot be sent (FR-019). Password and secret parameters cannot be sent and are never shown (spec Assumptions).

Responses:
- `202 Accepted` with a JSON body `{ "queueId": <n>, "statusUrl": "/share/<id>/rerun/<queueId>/status" }`. The new build starts as `ACL.SYSTEM2` after checks pass (research.md R-7).
- `400 Bad Request` for a value outside the choices of a choice parameter, with the parameter's error text (spec edge case).
- `404` for an unknown parameter name.
- `410` when not LIVE.
- `409` if the job is disabled or not buildable at the time of the request.

Cause on the new build: "Started through shared link '<label>' (created by <sharer>)" (FR-020).

Security notes: holders have no session, so the Jenkins crumb does not apply. Cross-site requests are refused through `Sec-Fetch-Site` (research.md R-11).

### GET `/share/<id>/rerun/<queueId>/status`: progress of a Run again

Returns JSON `{ "state": "QUEUED" | "BUILDING" | "DONE", "buildNumber": <n|null>, "result": <string|null> }`. Scoped to the same link (FR-021). The holder's page polls until the holder leaves, and shows the new build's number and result under the link.

The new build is not added to the link's related builds, and no page for it is opened through the link. The status endpoint reports only its number and result (FR-021 does not require more).

Status: `200 OK`; `410` when not LIVE.
