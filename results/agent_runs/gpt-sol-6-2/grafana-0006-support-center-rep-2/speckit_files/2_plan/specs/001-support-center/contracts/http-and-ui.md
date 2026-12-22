# Support Center HTTP and UI contract

All new endpoints below are relative to Grafana's configured application subpath and require the feature gate. The versioned prefix is `/api/support-center/v1`. Admin endpoints use Grafana authentication, CSRF protection for mutations and scope checks. The `{scope}` path segment is `org` or `instance`. The server resolves the org from the current session. Responses use Grafana's JSON error envelope.

| Route | Result |
| --- | --- |
| GET /{scope}/collectors | Authorized collector IDs, defaults and required flags |
| GET /{scope}/bundles | Newest-first list, sorted by creation time and UID, with state, creator, size, expiry, scope/org and active share count |
| POST /{scope}/bundles | Accept collector IDs, optional datasource UID subset and approved endpoint URLs. Omitted collectors or datasource selection uses defaults. Return 201 with pending state and bundle metadata |
| GET /{scope}/bundles/{uid} | Poll metadata and safe terminal error |
| GET /{scope}/bundles/{uid}/archive | Download complete archive using persisted encoding and attachment filename |
| GET /{scope}/bundles/{uid}/files and /files/{fileId} | Sanitized manifest and one manifest member for eligible complete bundles |
| DELETE /{scope}/bundles/{uid} | Delete and invalidate links, returning 204 |
| GET and POST /{scope}/bundles/{uid}/shares | List metadata, or accept optional label and return 201 with the new link and metadata |
| DELETE /{scope}/bundles/{uid}/shares/{shareId} | Revoke, returning 204 |
| GET and POST /org/publishers | List effective trust with type and mutability, or register an org name and key |
| DELETE /org/publishers/{publisherId} | Remove org registration, returning 204 |
| POST /{scope}/recipes/verify and /recipes/apply | Accept the signed envelope. Verify returns publisher and step preview. Apply returns 202 with run status |
| GET /{scope}/recipe-runs and /recipe-runs/{id} | List and retrieve progress, deadlines, outcomes and share pickup state |
| POST /{scope}/recipe-runs/{id}/stop | End active overrides for the run and return current status |
| POST /{scope}/recipe-runs/{id}/share | Claim a successful requested link once after checking live eligibility, share permission and limit |

Missing, expired, deleted or out-of-scope resources return 404 on new routes. Use 403 for missing action access, 400 for invalid input and 409 for incompatible state, duplicate reservation or a full share limit. Instance-authorized routes can query both scopes in the instance list. Instance-level mutations of org objects check the corresponding operation permission and resource scope.

## Signed-out access

`/support/share#<token>` opens a signed-out shell. The client reads the fragment into memory and clears it from history. Requests to `/shared/files`, `/shared/files/{fileId}` and `/shared/archive` under the same API prefix use `Authorization: Bearer <token>`. Use no-store and no-referrer headers and exclude this header from request instrumentation. Return 404 uniformly for invalid credentials and inactive resources. Only admitted archive requests increment statistics. File responses use safe content types and disable content sniffing.

## UI and legacy entry points

- **Administration → Support** shows the org list, collector picker, status, viewer, share management and recipe controls as permitted. **Server admin → Support** lists all bundles and creates instance bundles.
- The viewer exposes the target summary and incomplete-capture reasons, inert log/JSON/HAR text, a HAR request list and details, and Copy as cURL for eligible exchanges. Pending, failed, encrypted and legacy entries have no viewer or share controls.
- Keep `/support-bundles[/create]` and the `/api/support-bundles` legacy collector-list request, response status and UID download path. Append scope and org fields to the creation result. Preserve legacy archive format, authorization policy and unexpired links. The legacy surface remains available with the feature flag off.
