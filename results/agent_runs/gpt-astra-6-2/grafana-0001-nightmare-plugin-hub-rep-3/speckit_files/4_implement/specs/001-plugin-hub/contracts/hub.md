# Plugin Hub interfaces

Proposed JSON API prefix is `/api/plugin-hub`. Resolve account membership from the authenticated caller and deployment bindings. Resolve each stack path parameter in that account before checking target-scoped grants. Use opaque release IDs across UI routes and API calls. Every operation requires enablement and entitlement except the account-admin enablement operation, which requires the deployment flag and entitlement.

| Method and relative route | Caller and behavior |
|---|---|
| GET/PATCH /settings | Account admin reads or edits enablement, host policy, concurrency, inventory and signing default using an expected policy revision. |
| POST /publishers/{publisher}/keys | Account admin registers an authorized signer handle and verification key. Return fingerprint and state only. |
| GET /keys/{id}/releases; POST /keys/{id}/retire or /revoke | Admin lists dependent versions and stacks before changing trust. Immediate revocation also invalidates queued work. |
| POST /signatures | Submit grant. Request an account signature on validated, account-owned immutable build evidence with authorized origins. Use the configured signer service and return signature and fingerprint. |
| POST /releases | Submit grant. Accept a signed build reference and optional structured template with write-only secret fields. Validate allowed source and manifest, freeze evidence and return 201 with release ID, revision and submitted state. |
| GET /releases; GET /releases/{id} | Member. Paginated merged catalog or detail with version, publisher, source class, original download origin/location (no credentials), review state, signer, parsed manifest, file/asset list, permissions and last-approved diff or first-release indicator. Template preview exposes ordinary settings and configured booleans. |
| POST /releases/{id}/approve or /revoke | Curate grant. Supply expected revision and reviewed digest. Persist actor and decision. Approval schedules eligible enrolled targets only. |
| PUT /stacks/{stack}/enrollments/{pluginId} | Target install grant. Set enabled, selected source/authority and target organization. Disabling invalidates pending delegated work. |
| POST /stacks/{stack}/installations | Target install grant. Accept exact release ID, target org and expected slot revision. Creates or reuses an operation and returns 202 with operation ID. Explicitly selecting an approved major is a manual install. |
| PUT/DELETE /stacks/{stack}/installations/{pluginId}/pin | Target install grant. Set pin to exact eligible release or clear it using the current slot revision. Setting the pin reconciles to it. |
| GET /stacks/{stack}/installations; GET /stacks/{stack}/operations/{id} | Authorized stack viewer. Return desired and active releases, pin, enrollment, affected status, pending/success/failed outcome and safe reason. |

Use 401 for unauthenticated access, 403 for missing grants within visible scope, 404 for hidden or foreign resources, 409 for stale evidence, source collisions or conflicting slot revisions, and 400 for malformed requests. Disabled routes reveal no catalog content. Mutation responses use explicit allowlisted DTOs. Never echo write-only fields, raw validation input, signing handles or source credentials.

## Stack delivery

A mutually authenticated stack worker claims only its deployment's jobs. Claim returns operation ID, immutable release/evidence reference, target binding, expected intent revision, fencing token and lease expiry. Heartbeat and completion carry that token. Obtain template material through a target-bound service call at apply time. Persist only protected data-source configuration and acknowledge the applied generation. Revalidate current trust, approval and stack intent at publication and on subsequent load. An unavailable authority defers activation and fresh loads. An air-gapped deployment hosts this authority locally.
