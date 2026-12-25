# Source management, provisioning and event reads

All paths below are relative to /api/change-events. Scope management to the authenticated organization's ID. Server-admin provisioning can explicitly select an owner. Source UID alone grants no access.

| Operation | Request / success |
|---|---|
| POST /sources | Writable settings from the data model. 201 returns source, UID, confidential URL and generated signing secret once. Name conflict 409, configured source limit 429. |
| GET /sources, GET /sources/{uid} | changesources:read in owner. Include settings and credential presence. Use deleted=true for Recently deleted. Credential-bearing setup URL requires explicit protected retrieval. |
| PATCH /sources/{uid} | changesources:write in owner. Partial settings, enabled flag and approved destination selection. Use version precondition for competing edits (412). |
| DELETE /sources/{uid}, POST /sources/{uid}/restore | Write permission. Soft-delete returns 204, restore returns restored settings or 410 after retention where tombstone exists. Reserve names until purge. |
| POST /sources/{uid}/rotate-secret, POST /sources/{uid}/replace-url | Write permission. Return new secret once or replacement confidential URL respectively. Responses containing credentials use Cache-Control: no-store. |
| GET /sources/{uid}/setup, POST /sources/{uid}/test | Protected owner setup details for source readers, real signed delivery for writers. Exclude enrichment tokens from responses. |
| GET /destinations, PUT or DELETE /sources/{uid}/grants/{orgId} | Picker lists caller memberships. Establish/change a grant with destination authority for org annotation creation and requested silence creation, plus owner authority to configure source. Destination administrator may revoke their own grant independently. |
| GET /events, GET /events/{eventId} | Authorize receiving org's annotation read, restricted to visible backing annotations. Filters service, env, kind, from/to (Unix ms), text and opaque cursor. Sort descending event time then ID. Return safe detail and next cursor. |
| GET /events/{eventId}/raw, GET /events/{eventId}/replay | Require both visible event and changesources:read in owning org. Return protected original JSON or replay template. Cross-org copies require the same owner check. |

Require write for every source mutation. Deny unauthorized actions with 403 and hide inaccessible resource identifiers on lookups with 404. List, tag search, hover, export, analytics and silence metadata consume only safe projections. Enrichment diagnostics are sanitized on the server.

## Declarative clients

Provision YAML under conf/provisioning/change-events/ with apiVersion: 1 and a sources list keyed by orgId and uid. Each entry supports the settings in the model, desired state present/deleted, enabled, and secret references resolved by provisioning. Stable UID makes reapply idempotent. Explicit present on a retained deleted UID restores before reconciling. Omission leaves sources alone. Resolve and validate grant authority on every change. Deliver generated credentials through a protected bootstrap channel, never startup logs.

The companion Terraform resource maps the same schema and lifecycle to the management API, imports by owner and UID, disables via enabled, soft-deletes on destroy and restores by UID during create. Treat generated credential outputs as sensitive and document protected state storage. Rotation and replacement are explicit actions, never consequences of a refresh. Test repeated apply, import, deletion, restore and drift with both clients.
