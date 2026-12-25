# Proposed Hub API and UI contract

Use authenticated Grafana JSON routes under `/api/plugin-hub`. Derive account from the signed-in context. Require membership, Enterprise entitlement, feature flag and enabled account on all routes except the account enablement control, which still requires entitlement, flag and account admin. Recheck at the service boundary. Neither submission nor curation grants installation.

| Method and path | Authority and exchange |
|---|---|
| GET /catalog, GET /releases/{id} | Members receive paginated items, opaque cursor and public availability. Show source, publisher, plugin ID, version, signature class, decision state, safe template and capabilities. Distinguish listed from submitted. |
| POST /submissions | plugins.catalog:submit sends multipart build, authorized origins, optional registered source reference and template with write-only secureJsonData. Return 201 with signed submitted release. |
| POST /public-reviews | plugins.catalog:curate supplies distributor listing ID and version. Resolve server-side and return submitted evidence. |
| GET /releases/{id}/review | Curator receives digest, manifest summary, files, permissions, firstRelease or baseline ID, added/changed/removed paths, permission and safe template differences including credential revision change only. |
| POST /releases/{id}/approve or /revoke | Curator supplies expected digest and revision. Return decision, actor, time and rollout reference where applicable. Refresh stale reviews. |
| GET or PUT /settings/enabled | Account admin reads or sets enabled with expected revision. |
| GET or PATCH /settings | Account admin manages allowed sources, internal IDs and rollout limit. Return key fingerprints, purposes, trust and affected releases. |
| POST /keys/rotate, POST /keys/{id}/retire | Account admin supplies expected policy revision. Return updated trust summary. Require replacement before retiring active signer. |
| GET /stacks/{stack}/plugins | Target-authorized reader sees managed versions, available upgrades, pins, health and participation. |
| PUT /stacks/{stack}/participation | Stack admin with plugins:install records or withdraws standing authorization with enabled and revision. |
| PUT or DELETE /stacks/{stack}/pins/{plugin} | Account admin sets approved release ID or clears pin with revision check. Deployment remains a separate authorized action. |
| POST /stacks/{stack}/installations | Target plugins:install sends release ID and optional reapplyTemplate after one confirmation showing publisher, version and target. Return 202 and operation ID. |
| GET /operations/{id}, POST /operations/{id}/targets/{stack}/retry | Filter results to authorized targets. Retry requires target install authority and current eligibility. Return phase, safe reason and retryability per stack. |

Use Idempotency-Key for deployment requests and If-Match for revisioned changes. Return existing operation for matching retries. Use 401 unauthenticated, 404 unavailable or out of scope, 403 missing grant on visible resources, 409 conflicting identities or pins, 412 stale revision, 422 invalid evidence and 503 temporary dependency failure. Return stable code and request ID without upstream bodies. Never serialize keys, credential values, encrypted blobs or signed URLs. Template reads expose defaults, authMode and secureJsonFields booleans only. Keep credential input out of Redux, persistence, analytics and error payloads.

## Stack executor

Authenticate service identity and bind dispatch to account, stack, operation, release digest, actor, authorization mode, generation and fencing token. Resolve the target root locally. Obtain fresh authorization from the coordinator at the activation boundary and reject unavailable or stale decisions. Transfer required credentials only through protected server-side channels to the destination secrets service. Report durable per-target outcomes. Local execution uses the same contract in process.
