# Private Plugin Hub interface contract

Proposed Grafana JSON API base `/api/plugin-hub`. The authenticated product integration resolves the account and allowed stacks. All endpoints require Hub enablement and edition entitlement except that authorized account admins may configure enablement while the flag and entitlement are present. Tenant-mismatched or concealed resources return 404. Authenticated in-scope requests without authority return 403.

| Method and path | Authority | Request and result |
|---|---|---|
| GET `/catalog` | Org member | Paginated list, filter by provenance and name. Includes eligible public and approved private entries |
| GET `/catalog/{entryId}` | Org member with visibility | Version detail with provenance, signature classification and sanitized template preview. Pending and revoked private entries are restricted to the author, curators and account administrators |
| POST `/submissions` | Submit | Registered source reference, artifact reference, plugin ID, version and optional template write fields. Return 201 with immutable pending review. The author can use the protected account signer under the same authority |
| POST `/signing-requests` | Submit | Sign a registered private build through the active protected account signer. Return 202 with an operation ID, then an immutable signed artifact reference on success. Key material stays with the signer |
| GET `/review` and `/review/{entryId}` | Curate | Paginated review queue or snapshot with manifest, files, permissions and diff against the previous approved version when available |
| POST `/review/{entryId}/approve` or `/revoke` | Curate | Return updated status and review attribution. Approval also returns a rollout ID |
| PUT `/settings` | Account admin | Set enablement, connectivity mode and concurrency limit using revision precondition |
| GET/POST `/sources`, PATCH `/sources/{sourceId}` | Account admin | Inspect, register or modify account source rules. Responses omit source credential material |
| GET/POST `/keys`, POST `/keys/{keyId}/activate` or `/retire` | Account admin | Register verification key plus protected signer binding, activate or retire. Retiring the active key requires selecting a replacement first |
| POST `/public-trust/imports` | Account admin in isolated deployment | Import a verified Grafana trust bundle with monotonic revision, subject to the deployment trust policy |
| PUT `/stacks/{stackId}/policy` | Install on stack | Set opt-in status |
| GET `/stacks/{stackId}/installations` | Install on stack | Current provenance/version, pin, eligibility and last deployment |
| POST `/stacks/{stackId}/installations` | Install on stack | Selected entry ID and target org where applicable. Return 202 with deployment ID |
| PUT/DELETE `/stacks/{stackId}/installations/{pluginId}/pin` | Install on stack | Select eligible entry ID or remove pin, with current generation as precondition |
| GET `/deployments/{id}` | Authorized stack operator or account admin for scoped rollout | Paginated visible stack outcomes with queued, running, succeeded, failed or superseded status and safe reason codes |
| POST `/deployments/{id}/retry` | Install on target stack | Retry a failed stack deployment with current policy and generation checks. Account admins need stack install authority for retries |
| GET `/operations/{id}` | Operation initiator or account admin | Scoped signing status and signed artifact reference when available |

Mutations that create asynchronous work accept an idempotency key scoped by account, caller and operation type. Replays with the same request return the same operation, and conflicting reuse returns 409. Use 400 for malformed fields, 409 for conflicts or stale lifecycle transitions, and 422 for ineligible artifacts or versions. Deployment failures use sanitized codes such as `artifact_unavailable`, `source_denied`, `verification_failed`, `version_ineligible` and `runtime_conflict`. Server-side audit events are recorded for outcomes even when a deployment never activates. Credential values appear only in protected write fields and internal provisioning calls.

The plugin catalog displays provenance beside each listing and carries the selected entry ID through the install confirmation. The template preview renders nonsecret settings and credential presence. Review shows a baseline-free first submission explicitly. The stack page distinguishes running version, pin and attempted deployment, with reasons and authorized retry controls. Account settings expose key lifecycle, source policies and rollout limits. All disabled or unauthorized actions are also enforced server-side.
