# Shared Build Links REST Contract

This contract defines the authenticated automation interface and anonymous holder representation. The UI and CLI use the same service-layer validation and authorization rules.

## Authentication and common rules

- Authenticated operations require a Jenkins identity with the same `Run/Share` permission as the build-page action. Job/folder settings require `Job/Configure`; controller-wide settings require `Overall/Administer`.
- All mutations use `POST`, Jenkins CSRF protection, and normal Stapler request validation. JSON request/response bodies use UTF-8 and `application/json`.
- `jobFullName` and `buildNumber` identify the target build. The backend resolves the current item and checks permissions after resolving it; the caller cannot supply a URL that bypasses item authorization.
- A created capability URL is returned only in the create response and is never included in later list, detail, or audit responses. Treat it as a password.
- Creation accepts `expiresAt` as an ISO-8601 instant or a supported lifetime choice. It must satisfy the administrator's maximum. A kept-forever build may use a null expiry.
- `sections` may contain `CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED_BUILDS`, and `RERUN`. Summary is implicit and always returned. Optional sections are empty/off by default and must pass applicability and policy validation.
- `downloadLimit` is null/unlimited or one of `1`, `3`, `5`, `10`; it is valid only if Artifacts is selected.

## Authenticated operations

### Create a link

`POST /shared-build-links/api/v1/links`

Request:

```json
{
  "jobFullName": "folder/example-job",
  "buildNumber": 42,
  "label": "Release candidate review",
  "sections": ["CONSOLE", "TESTS"],
  "expiresAt": "2027-01-05T12:00:00Z",
  "downloadLimit": null,
  "delivery": {
    "type": "EMAIL",
    "destinations": ["reviewer@example.org"],
    "sendWhenFinished": false
  }
}
```

`delivery` is optional. Types are `EMAIL`, `SLACK`, `MICROSOFT_TEAMS`, `MATTERMOST`, and `GOOGLE_CHAT`. Email is accepted only when Mailer is installed/configured. A running build may set `sendWhenFinished` to true.

Success: `201 Created`.

```json
{
  "id": "internal-link-id",
  "url": "https://jenkins.example.org/shared-build/opaque-capability",
  "label": "Release candidate review",
  "expiresAt": "2027-01-05T12:00:00Z",
  "sections": ["SUMMARY", "CONSOLE", "TESTS"],
  "deliveryState": "SENT"
}
```

The URL origin is the configured resource-root URL when available and routable for this dispatcher; otherwise it is the Jenkins controller root URL. The opaque capability is never returned again by management endpoints.

### List links

`GET /shared-build-links/api/v1/links?jobFullName=...&buildNumber=...`

Returns links visible to the caller under `Run/Share`. Administrators may filter across jobs by `jobFullName`, `creatorId`, `expiresBefore`, `expiresAfter`, or `state`. The response includes internal ID, label, selected sections, creator display/ID, creation and expiry instants, completed downloads, download limit, and delivery status. It omits the capability URL and raw token.

### Extend or revoke

- `POST /shared-build-links/api/v1/links/{id}/extend` with `{ "expiresAt": "..." }` extends a link created by the caller; a job owner/admin may extend only if explicitly allowed by the management UI's permission policy. The extension cannot exceed the configured maximum from the extension date.
- `POST /shared-build-links/api/v1/links/{id}/revoke` revokes a caller-owned link. `Job/Configure` grants revocation for that job; administrators may revoke any matching link. Bulk administrator revocation accepts `{ "ids": ["..."] }` at `/shared-build-links/api/v1/links/revoke`.
- Success returns `200 OK` with the updated non-secret link record. Repeated revocation is idempotent.

### Test webhook and list recent destinations

- `POST /shared-build-links/api/v1/destinations/test` accepts `{ "type": "SLACK", "url": "https://..." }` and returns `{ "statusCode": 200, "responseBody": "..." }` with the exact response body received. Render the body as escaped plain text; never treat it as HTML.
- `GET /shared-build-links/api/v1/destinations/recent` returns up to five of the current user's recent webhook destinations, with secrets masked. Email addresses are not included in webhook history.

## Anonymous holder operations

Capability route: `/shared-build/{token}`. The route has no Jenkins login requirement, but validates token hash, expiry, revocation, build existence, controller policy, inherited job/folder policy, and selected section before every operation. Requests for unknown, expired, revoked, deleted, or policy-disabled grants return the same unavailable response and reveal no build metadata.

| Method and path | Behavior |
|---|---|
| `GET /shared-build/{token}` | Human-readable page containing Summary and only the included sections. It contains no controller navigation. |
| `GET /shared-build/{token}/api/json` | Machine-readable representation of the same Summary and included section content. |
| `GET /shared-build/{token}/console` | Annotated console view; refreshes every five seconds only while the build is running. |
| `GET /shared-build/{token}/consoleText` | Plain-text console download. |
| `GET /shared-build/{token}/tests/{casePath}` | Test summary or selected test case, only when Tests is included and results exist. |
| `GET /shared-build/{token}/artifact/{relativePath}` | Listed artifact or file stream, only when Artifacts is included and allowance is available. Supports HTTP `Range` requests using the same download-session cookie. |
| `GET /shared-build/{token}/related/{jobFullName}/{buildNumber}` | Related build page with that build's Summary and the original link's Console/Tests sections when available. Artifacts and Re-run are never exposed here. |
| `POST /shared-build/{token}/rerun` | Queues a build only when Re-run is included and the job remains buildable. Accepts changed string/choice parameters only; other original values are preserved. |

Holder responses set `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, and `X-Robots-Tag: noindex`. Responses do not expose links to unrelated Jenkins content. Artifact allowance is charged once per completed logical file download; a partial `206` response does not complete a file session, and an interrupted/resumed transfer uses one session and one allowance.

## Error behavior

- Authenticated operations return `400` for invalid fields, `401/403` for missing authentication/permission, `404` for unknown build/link where revealing existence is inappropriate, and `409` for a policy or lifecycle conflict (for example a disabled/unbuildable job at rerun time).
- Holder access failures use a uniform `404` page/JSON error for unknown or unavailable links. A valid link whose artifact allowance is exhausted receives `410 Gone` for the artifact and a safe request-new-link message; other included sections remain usable.
- Invalid/unsupported sections and delivery types are rejected instead of silently added or ignored. Webhook delivery errors are reported in delivery state and do not invalidate the grant.
