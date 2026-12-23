# Shared Build Links Interface Contract

This contract describes the planned Stapler routes and holder representations for the Jenkins core feature. `{run-url}` means the existing URL of one build; `{token}` is the high-entropy bearer secret; `{relative-path}` is a URL-encoded artifact path. These routes are implemented in core and are not general Jenkins API access.

## Authenticated create and manage API

Attach the following operations to the transient action on a build. All mutations require an authenticated caller, Jenkins CSRF protection where applicable, and permission checks against the build/job and current sharing policy. Automation uses the same permission checks and options as the interactive form.

### `POST {run-url}/shared-build-links/create`

Create a link. Accept form or JSON fields:

```json
{
  "label": "Vendor review",
  "sections": ["CONSOLE", "TESTS"],
  "expiry": { "days": 14 },
  "artifactDownloadLimit": null,
  "delivery": { "type": "NONE" },
  "sendWhenFinished": false
}
```

`sections` accepts `CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED_BUILDS`, and `RERUN`; `SUMMARY` is implicit. Expiry accepts 1, 7, 14, or 30 days, or a custom date/duration that does not exceed current policy. Forever-retained builds may use no expiry. `artifactDownloadLimit` accepts null, 1, 3, 5, or 10 and is valid only with `ARTIFACTS`. `delivery` accepts none, email, or one of the supported webhook types. Delivery failure does not undo link creation.

Success returns `201 Created` with the generated URL available to the caller, stable non-secret `linkId`, expiry, granted sections, and delivery status. The bearer token URL is returned only to the creating caller; it is never included in later list/audit responses. Invalid input or inapplicable/disabled sections return `400`; insufficient Jenkins permission returns `403`; missing build returns `404`.

### `GET {run-url}/shared-build-links/api/json`

List active links visible to the caller. Each item includes `linkId`, label, selected sections, creator snapshot, creation time, expiry, download cap/usage, view count, and latest delivery status. No secret or reusable token material is returned. Permission filtering follows FR-023/FR-024.

### `POST {run-url}/shared-build-links/{linkId}/extend`

Accept an expiry value. Only the creator or administrator can extend; extension must be within the current maximum lifetime counted from the extension time. Return the updated record without its bearer token.

### `POST {run-url}/shared-build-links/{linkId}/revoke`

Revoke according to the sharer/job-owner/administrator roles in FR-024. Return `204 No Content`. Revocation applies to the next holder request.

### `POST {run-url}/shared-build-links/test-delivery`

Send a test to an email address or supported webhook destination. For webhook sends, return a bounded response such as `{ "status": 200, "body": "ok" }`; sanitize and cap response text. Keep the sharer's five most recently used webhook destinations in the authorized share-flow UI, with secrets protected.

## Holder routes

All holder routes are served by one `UnprotectedRootAction`. They do not establish a Jenkins identity. Every request re-resolves the token and checks state, expiry, build existence/retention, effective controller/job/folder policy, and the specific section grant.

### `GET /share/{token}`

Return the holder HTML page. Show only the build summary plus selected, currently enabled sections. Do not render Jenkins navigation or links outside this grant. Responses use `Cache-Control: no-store` and `Referrer-Policy: no-referrer`; page content has no third-party assets. Escape all build-controlled text.

### `GET /share/{token}/api/json`

Return machine-readable JSON with the same granted data as the page. The representation is allowlisted and includes summary fields (job/build display names and number, result, start time, duration, description, causes), plus only selected section data. Do not serialize `Run`, `Job`, actions, URLs, environment, or other Jenkins model objects wholesale.

### Section resources

| Route | Contract |
|---|---|
| `GET /share/{token}/consoleText` | Requires `CONSOLE`; returns annotated/masked console text as plain text. While running, the page polls at five-second intervals; terminal output is stable. |
| `GET /share/{token}/tests` | Requires `TESTS`; returns the test summary and per-case results when available. |
| `GET /share/{token}/artifacts` | Requires `ARTIFACTS`; returns an allowlisted artifact listing. |
| `GET /share/{token}/artifact/{relative-path}` | Requires `ARTIFACTS`; serves only an artifact below the build artifact root, preserves the original filename, supports HTTP Range resumption, and increments the cap only once when a file transfer completes. At cap, return a clear exhausted-limit response while the other sections remain available. |
| `GET /share/{token}/related-builds` | Requires `RELATED_BUILDS`; resolves current upstream/downstream relationships and returns identifying names, numbers, and results. |
| `GET /share/{token}/related/{buildReference}` | Requires `RELATED_BUILDS`; show related build Summary plus only the originating link's selected Console/Tests sections. Never show Artifacts or Re-run. Reject references outside the currently related set. |
| `POST /share/{token}/rerun` | Requires `RERUN` and a currently buildable job. Queue the same build parameters, allowing edits only to string/choice parameters. Return a tracking reference and new queue/build information. Reject all other parameter edits. |
| `GET /share/{token}/rerun/{trackingReference}` | Requires the same valid link and a tracking reference issued by that link; returns new build number and progress/result. |

### Unavailable behavior

Unknown, expired, revoked, deleted-build/job, or sharing-disabled links all return the same `404` status and generic unavailable page/response. Do not reveal which condition applies, job names, or build existence. A request for an ungranted section does not return its content. Revocation or disabling is enforced on the very next request.

## Controller and scope configuration

Controller settings are exposed through the normal `Manage Jenkins` settings path and protected by Jenkins administrator permission. They cover feature enablement, the 1–180 day maximum (default 30), globally disabled optional sections, the trusted public sharing base URL, and permitted webhook destinations. Per-job and folder scopes can disable sharing. Folder implementations integrate through the core policy extension point described in [data-model.md](../data-model.md).

