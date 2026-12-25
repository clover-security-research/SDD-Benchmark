# Proposed Hub API and UI contract

Use authenticated JSON under `/api/plugin-hub/v1`. The server resolves account context, checks entitlement and toggle, then checks membership and action-specific scope. A stack identifier is always resolved inside the caller's account. Cross-account lookups and disabled routes return 404. Missing permission inside the account returns 403.

| Method and resource | Input / authority | Successful response |
|---|---|---|
| GET /releases, GET /releases/{id} | Member, cursor and optional plugin/provenance/state filters | Page or detail with immutable revision, provenance, version, signature level, source, manifest summary, complete file/asset inventory, permissions, prior approval diff or first-release indicator, template defaults and configured-field booleans, decision and approver |
| POST /signatures, POST /releases | Submitter with plugins.catalog:submit supplies a private account artifact reference and permitted roots for signing, or signed source, manifest and optional template for submission | Signed artifact reference or 201 submitted revision. Select an authorized account signer server-side. Only the administrator manages keys. |
| POST /releases/{id}/approve or /revoke | plugins.catalog:curate, expected decision generation | Decision, actor, new generation. Approval queues matching opted-in targets. |
| PUT /trust, POST /trust/keys, POST /trust/keys/{id}/retire | Account administrator, expected revision, source/internal ID configuration or key rotation/import request | Sanitized trust metadata and revision |
| PUT /stacks/{id}/consent | Target plugins:install, enabled, target org and release selector | Persisted consent and generation |
| POST /stacks/{id}/installations | Target plugins:install, release revision and idempotency key | 202 and operation ID. Replay returns same operation. |
| GET /stacks/{id}/installations/{plugin} | Authorized target reader | Desired/active release, pin, operation, provisioning state and safe failure reason |
| PUT or DELETE /stacks/{id}/installations/{plugin}/pin | Target plugins:install, approved revision for PUT, expected generation | New desired state and generation |

Use 409 for stale generations, conflicting idempotency keys, revoked approvals or identity conflicts. Return 422 for invalid declarations. Asynchronous failure reasons distinguish source unavailable, verification failed, incomplete provisioning and administrator action required. Never echo credential inputs.

Stack workers authenticate as their registered target, lease only their assigned generation, obtain scoped artifact and provisioning access and acknowledge outcomes with operation ID and lease token. Validate approval, consent or manual authorization, trust generation and lease again at commit. Use authenticated encrypted transport. Keep write-only template input and target-only secret delivery separate from all user-readable DTOs.

The catalog labels public/private provenance. Submission, review, install, consent and pin controls follow independently returned capabilities. Review exposes changed, added and removed files and permissions. Install preview shows ordinary defaults and configured secret fields. The target view distinguishes queued work, active version, failure and incomplete provisioning. Reopening a pending operation restores its status.
