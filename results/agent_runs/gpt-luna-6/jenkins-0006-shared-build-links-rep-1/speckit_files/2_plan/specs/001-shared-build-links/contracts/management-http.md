# Authenticated Management and Automation HTTP Contract

The authenticated Stapler endpoints are the supported HTTP automation interface. The build-page UI and CLI call the same service operations and share the same validation and permission rules.

## Create and inspect a build's links

- POST /job/{jobPath}/{buildNumber}/shared-build-links creates a link.
- Request fields: label (required), sections (optional; Summary is implicit), expires (common duration or custom date), downloadLimit (unlimited, 1, 3, 5, or 10), and optional delivery destination/when-finished choice.
- The caller must have build-read access and the sharing permission. The service validates the build, current scope policy, section availability, expiry, and download limit.
- Success returns link id, label, selected sections, expiry, download usage, delivery state, and the one-time plaintext share URL. Later list responses never contain the secret.
- GET /job/{jobPath}/{buildNumber}/shared-build-links/api/json returns live links and is available to users with sharing authority for the build.

## Extend, duplicate, and revoke

- POST /shared-build-links/{linkId}/extend updates expiry within the current configured maximum. Only the sharer with current sharing authority may extend.
- POST /shared-build-links/{linkId}/revoke revokes a link. The sharer, a job/folder owner with CONFIGURE for the scope, or an administrator may revoke according to scope.
- Creating another link for the same build uses the create operation with a new label and creates an independent secret and lifecycle record.
- Mutations require Jenkins CSRF protection and POST. Unauthorized requests use normal Jenkins access-denied behavior.

## Job, folder, and controller management

- Job/folder configuration exposes its sharing-enabled switch to users with CONFIGURE for that item. Scope policy affects existing links on the next public request.
- GET /manage/shared-build-links/api/json is administrator-only and supports filters for job, sharer, and expiry.
- POST /manage/shared-build-links/revoke accepts a set of link ids and revokes them atomically or reports per-id authorization/lookup failures without revoking unauthorized records.
- Controller policy configuration is administrator-only and covers feature state, maximum lifetime, available optional sections, and the sharing permission implication.

## Automation consistency

All fields are validated by SharedBuildLinkService. UI form submissions, these HTTP endpoints, and the CLI must produce equivalent link scope, expiry, limit, delivery behavior, and authorization results.
