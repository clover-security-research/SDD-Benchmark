# Proposed Change Events HTTP and provisioning contract

JSON management base `/api/change-events/v1`. Require Grafana authentication and active org scope. Server admins can explicitly target an org through Grafana's org context. Gate all routes and UI on changeEvents. Return 400 for validation, 403 for denied actions, 404 outside scope, 409 for conflicts or quota, 410 for expired recovery and 429 with Retry-After for throttling. Never echo credentials in errors. Use no-store on sensitive responses.

## Management

| Method and relative route | Request and result |
|---|---|
| GET /sources?state=deleted | Reader lists tombstones. Omit state for enabled and disabled sources. GET /sources/{uid} returns settings, version, credential presence and capabilities. |
| POST /sources | Writer supplies settings. Return 201 with UID, URL and initial generated signing secret to a credential-authorized creator. |
| PUT /sources/{uid} | Writer replaces settings with expected version. Omitted token preserves it, explicit null clears it. |
| POST /sources/{uid}/enable or /disable or /restore | Writer changes state and receives updated settings. DELETE /sources/{uid} soft deletes with 204. |
| POST /sources/{uid}/rotate | Writer with credential permission selects signing or URL. Return new value once. URL replacement invalidates old path immediately. Signing predecessor works for 24h, exclusive. |
| GET /sources/{uid}/connection | Credential reader retrieves confidential URL and setup instructions. Never return stored signing or provider secrets. |
| POST /sources/{uid}/test | Writer sends a server-signed Generic sample through the same acceptance service. Return 202 and eventId. Only server sets test status. |
| GET /destinations | List memberships and current grant status for Also post to. |
| PUT /grants/{ownerOrgId}/{sourceUid} | Destination admin sets publish and silence booleans independently, both false revokes. Validate source ownership. |

Settings example for API clients and file entries

```json
{"name":"payments-ci","type":"github","labels":{"service":"payments","env":"production"},"dashboardUids":[],"folderUids":[],"destinationOrgIds":[],"quiet":{"enabled":false,"durationSeconds":900}}
```

Types are github, gitlab, argocd and generic. Optional repository access uses provider, approved origin and write-only token. Require nonblank name, valid label keys and 1–7200 whole seconds. Reject reserved change_* input keys. Fixed reader grants settings, connection and troubleshooting access. Fixed writer grants mutations and rotation with credential access. Require both read and write for replay. Give org admins both roles. Destination source grants never imply owner read access.

Read `provisioning/change-events/*.yaml` with apiVersion 1 and sources list. Each entry adds orgId, stable provisioning key and desired state enabled, disabled or deleted to settings. Reconcile by org/key, restoring before updating a tombstone. Omission leaves resources alone. Resolve secret references from protected configuration, support initial signing secret and explicit rotation version for unattended clients, never log resolved values. Reconcile grants separately under destination admin authority. Terraform provider maps org/UID import, create/read/update, desired lifecycle including restore and soft delete on destroy to these operations. Use write-only secret inputs and sensitive one-time outputs with protected state. Validate against provider acceptance tests before claiming Terraform availability.

## Public delivery

POST JSON to `/api/change-events/v1/hooks/{capability}` without account authentication. Resolve confidential path, enforce shared source rate before body processing, bound request size (proposed 2 MiB, 413 above), check state and select first matching row. Compare proofs in constant time on original bytes against eligible secrets. Never fall through after failed proof (401). Unknown capability returns 404. Disabled including deleted-disabled returns 410. Active tombstones accept privately until expiry.

| Selector in priority order | Proof | Mapping |
|---|---|---|
| X-GitHub-Event | X-Hub-Signature-256 equals sha256= plus hex HMAC-SHA256(body) | deployment creation → started, deployment_status in_progress/success/failure/error → started/finished/failed/failed. Use deployment.id and sha. Default branch push and release → custom with head SHA or release reference. |
| X-Gitlab-Event | X-Gitlab-Token equals signing secret | Deployment Hook running/success/failed → started/finished/failed with deployment ID and SHA. Default branch Push Hook and Release Hook → custom with checkout or release commit. |
| User-Agent prefix argocd-notifications or top-level app object | Confidential path plus validated Argo shape | Require app.metadata.name and sync revision. Running/Succeeded/Failed or deployed notification → started/finished/failed or finished. |
| Generic | X-Change-Timestamp Unix seconds within ±300s inclusive and X-Change-Signature sha256= plus hex HMAC-SHA256(timestamp + "." + body) | Required kind and message, optional RFC3339 occurredAt, labels, links, deploymentId and commits containing repository and revision. |

Use deploy.started, deploy.finished, deploy.failed, rollback, config.change, flag.change or custom. Extract provider messages, timestamps, links, repository and environment where present. Compare push ref with repository/project default branch. Missing occurrence uses receipt. Merge labels over defaults. Optional Idempotency-Key identifies sender retries. Return 202 with `{"eventId":"…"}` after durable acceptance. Authenticated unsupported events including workflow runs and nondefault pushes return 202 with ignored=true and no work. Invalid JSON or malformed supported shapes return 400 without side effects.

## Reading and replay

GET /events accepts from and to (epoch ms), repeated service, env, kind, q, cursor and limit. Return items and nextCursor ordered by occurrence then ID descending. AND across dimensions, OR within each. Include missing service when filtering services. Search message and available context literally. GET /events/{id} returns the safe snapshot and enrichment described in [the model](../data-model.md). Both require a visible org annotation. Never return raw bodies, provider errors, capability URLs or tokens.

GET /events/{id}/debug additionally requires owner source reader and returns pretty JSON and sanitized diagnostics. POST /events/{id}/replay additionally requires owner writer and credential access and returns a shell-escaped curl command using original bytes and fresh format proof, without executing it. Mark as sensitive, warn of real delivery effects and avoid clipboard telemetry. Use current capability, sign exact bytes and preserve format headers. Escape untrusted text, restrict displayed links to safe HTTP(S) targets and strip secrets from all projections.
