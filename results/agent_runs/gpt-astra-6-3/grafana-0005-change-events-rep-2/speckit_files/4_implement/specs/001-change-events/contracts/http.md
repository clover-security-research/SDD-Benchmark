# Proposed HTTP and provisioning contract

## Management

Use authenticated JSON under `/api/change-events` in the current organization. Default fixed Change Sources reader and writer roles to Org Admins. Writer includes reader. Enforce actions server-side. Return 401 for missing identity, 403 for denied operations, 404 for invisible resources, 400 for invalid fields, 409 for name/version conflicts, 410 for expired recovery and 429 with a stable limit code for quotas. Never cache credential responses.

| Method and relative path | Contract |
| --- | --- |
| POST /sources | Return 201 with source, uid, deliveryUrl and signingSecret. |
| GET /sources?deleted=false and GET /sources/{uid} | Return settings, version, deliveryUrl, repositoryTokenConfigured and lifecycle timestamps. Use deleted=true for Recently deleted. |
| PATCH /sources/{uid} | Require version and changed fields. Omitted token preserves it, null clears it. Return updated settings. |
| DELETE /sources/{uid} and POST /sources/{uid}/restore | Writer soft deletes (204) or restores (200). |
| POST /sources/{uid}/secret | Reader explicitly reveals current signingSecret. |
| POST /sources/{uid}/rotate and POST /sources/{uid}/regenerate-address | Writer receives new key and previousUntil or new deliveryUrl. Address change invalidates prior URL immediately. |
| GET /memberships | List caller organizations for Also post to. |
| PUT or DELETE /grants/{sourceUid} | Destination admin approves posting and optional quieting or revokes them in current org. Require corresponding annotation create and silence create/update/expire authority. Bind approval to verified owner and source. |

Example create body

```json
{"name":"payments-ci","type":"github","labels":{"service":"payments","env":"prod"},"dashboardUids":[],"folderUids":[],"enabled":true,"quiet":false,"windowSeconds":900,"additionalOrgIds":[]}
```

Optional repositoryToken requires a trusted repository binding. Create the owner source first for cross-org approval, then attach approved destinations by PATCH. Reject unauthorized additions or quiet escalation. Recheck approval on admission. Revocation stops new work. Never substitute an organization on lookup failure.

File provisioning reads `provisioning/change-events/*.yaml` with apiVersion 1 and sources entries containing orgId, stable provisioning key, desired state (active or deleted) and the same settings. Reconcile by owner and key, enabled independently controls delivery. Apply explicit restore on return to active. Support server-admin approved grants per destination, secure environment substitution and no implicit deletion. Terraform resource `grafana_change_source` maps create/read/update/delete to these methods, imports by orgId/uid and supports retained state via deleted flag. Use destination-scoped grant resources, sensitive URL/secret outputs, write-only token inputs and protected state. Test repeated apply, drift, import, restore and destroy.

## Delivery

POST JSON to the returned `/api/change-events/hooks/{privateKey}` without Grafana login. Use a dedicated route without session authority. Redact path before access logging and tracing, including reverse proxies. Reject invalid address (404), inactive or expired source (410), failed authentication (401), malformed supported payload (400), source rate excess (429 with Retry-After) or failed durable commit (503). Return 202 with `{"eventId":"..."}` after commit or `{"ignored":true}` for authenticated unsupported events. Never fall through after a discriminator matches.

| Priority | Detection and authentication | Normalization |
| --- | --- | --- |
| 1 | X-GitHub-Event, X-Hub-Signature-256 equal to sha256= plus hexadecimal HMAC-SHA256 of raw bytes | deployment → start, deployment_status via state, push only for refs/heads/{repository.default_branch}, release → custom. Use deployment.id. |
| 2 | X-Gitlab-Event, X-Gitlab-Token equals signing secret | Deployment Hook via status and deployment_id, Push Hook for project.default_branch only, Release Hook → custom. |
| 3 | User-Agent starts with argocd-notifications or top-level app object, private address required | app.metadata.name paired unambiguously with app.status.sync.revision, operationState.phase or notification status. |
| 4 | Generic, X-Change-Timestamp Unix seconds within ±300 seconds, X-Change-Signature sha256= plus hex HMAC-SHA256 of timestamp, literal dot and raw bytes | Required kind and message, optional deploymentId, labels, occurredAt (RFC3339), commit with repository URL and revision, links array of title/url objects. |

Compare credentials in constant time. Accept only current or unexpired previous signing secret. Map running/in_progress to deploy.started, success/succeeded/deployed to deploy.finished and failure/failed/error to deploy.failed. Generic also permits rollback, config.change, flag.change and custom. Default-branch pushes become config.change. Ignore unsupported provider states. Preserve all references and enrich the first 20. Use provider timestamps when available, otherwise receipt. Delivery labels win over defaults.

## Investigation

GET `/events` accepts inclusive from/to epoch milliseconds, repeated service, env and kind, literal case-insensitive q over message and source, and opaque cursor. AND across dimensions, OR within one. Include absent service in service matches, require exact env when filtered. Sort newest occurrence then UID descending. Return items and nextCursor. GET `/events/{id}` returns the authorized copy and context from [the model](../data-model.md). GET `/events/{id}/raw` returns original JSON bytes. Require organization annotation read scope and live annotation visibility throughout. GET `/links` returns only applicable automatic enablement for a readable dashboard UID. No source secrets in these reads.

Copy as curl requires owner source writer access and explicit credential reveal. Build locally from original bytes, safe format headers and fresh signatures. Use shell-safe encoded stdin, warn about clipboard/history and replay side effects. Never reuse incoming authentication headers. Send test event signs a Generic sample locally and posts to the actual private URL with credentials omitted.

### Downstream Terraform mapping

Use an organization-scoped provider alias for each destination. Import a source with `<orgId>/<uid>`.
Read settings by UID and retain the returned version for PATCH. On 409 refresh state and present drift.
Model `deleted = true` as DELETE followed by a retained read. Restore with POST /restore before applying edits when the desired value returns to false.
On destroy disable first, then delete. A missing entry in a file has no effect on Terraform state.
A destination grant uses the destination provider alias and PUT /grants/{uid} with `ownerOrgId` and `quiet`.
Remove that grant with DELETE before destroying the source.
Mark the URL and generated signing secret sensitive, use write-only token arguments, and encrypt state with restricted access and audit logging.
Never put secret values in import identifiers or plan diagnostics.
