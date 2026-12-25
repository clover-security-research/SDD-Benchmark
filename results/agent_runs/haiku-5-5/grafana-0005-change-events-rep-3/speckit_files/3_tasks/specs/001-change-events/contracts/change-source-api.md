# Contract: Change Source API

**Feature**: `001-change-events` | **Spec**: FR-001 to FR-007, FR-051 to FR-055, FR-058 | **Data**: [data-model.md](../data-model.md) §1

This is the management interface for change sources. The UI, file provisioning and infrastructure-as-code tools all use the same fields. It is an App SDK kind served under the Grafana Kubernetes-style API for the `changeevents` app.

## Resource

```text
group:    changeevents.ext.grafana.app        (version: v0alpha1)
kind:     ChangeSource
plural:   changesources
scope:    namespaced (one namespace per organization)
```

The exact group and version follow the other apps' `kinds/manifest.cue` (see `apps/annotation`, `apps/quotas`). The values above are the proposal and are confirmed when the kind is written.

## Fields

```yaml
apiVersion: changeevents.ext.grafana.app/v0alpha1
kind: ChangeSource
metadata:
  name: 7f3c2a9e                    # generated, used in the ingest address
  namespace: org-1
spec:
  title: payments-deploys           # unique per organization, 1..120 chars
  type: github                      # github | gitlab | argocd | generic; immutable
  defaultLabels:
    team: payments
    service: payments-api
  linkedDashboards: [payments-overview]
  linkedFolders: [payments]
  enabled: true
  enrichmentTokenRef: payments-deploys-enrich   # secure value name, optional; write-only
  quietDuringDeploys:
    enabled: false                  # default off (FR-037)
    windowMinutes: 15               # 1..120 (FR-039)
  alsoPostTo: [2, 3]                # org IDs the caller is a member of (FR-045)
status:
  ingestPath: /api/change-events/ingest/7f3c2a9e
  signingSecretRef: payments-deploys-sign
  previousSecretRef: ""             # set during the 24 h overlap
  previousExpiresAt: ""
  lifecycle: active                 # active | disabled | deleted
  deletedAt: ""
```

Secrets are never returned by a read. `signingSecretRef` and `enrichmentTokenRef` are names of secure values, not the values.

## Operations

Standard create, read, list, update and delete apply to the kind. Four further operations are needed beyond them. Each is an App SDK subresource action (the same mechanism as the existing app custom routes):

| Operation | Method and path | Permission | Result |
|---|---|---|---|
| Rotate signing secret | `POST /.../changesources/{name}/rotate-secret` | source-write (FR-052) | Returns the new secret **once** in the response. Sets `previousSecretRef` and `previousExpiresAt = now + 24 h` (FR-004). For `argocd`, also issues a new route token. |
| Send test event | `POST /.../changesources/{name}/test-event` | source-write | Creates a sample delivery and sends it through the same ingest path as a real delivery (User Story 1, scenario 3). Returns the delivery id so the UI can show it arriving. |
| Restore | `POST /.../changesources/{name}/restore` | source-write | Only valid when `lifecycle = deleted`. Sets `lifecycle = active` and clears `deletedAt`. Secret, settings, dashboards and history are unchanged (FR-050). |
| List recently deleted | `GET /.../changesources?lifecycle=deleted` | source-read | Sources in Recently deleted with their purge time. |

Delete and disable are ordinary updates of `spec.enabled` and of `status.lifecycle`, performed through the update operation, to keep one write path:

- Disable: `spec.enabled = false` → `status.lifecycle = disabled`.
- Delete: `DELETE` on the resource → `status.lifecycle = deleted` and `deletedAt` set. The record is kept for the instance retention period (FR-048).

## Errors

| Status | When |
|---|---|
| `400` | Validation fails (name too long, bad label key, `type` change, too many default labels). |
| `403` | Caller lacks source-read or source-write (FR-051, FR-052). |
| `404` | Unknown source, or a source in another organization. |
| `409` | `title` already used in the organization (edge case), or a source limit reached (FR-057). |
| `422` | `alsoPostTo` lists an organization the caller is not a member of (FR-045). |

Errors follow the standard error shape the App SDK returns. Unified storage calls handle the returned gRPC status, not a legacy response field, as `pkg/storage/unified/AGENTS.md` requires.

## Permissions

| Role | Source-read | Source-write | Dashboard Changes annotation |
|---|---|---|---|
| Org Admin (default) | yes | yes | yes |
| Source reader (fixed role, FR-053) | yes | no | yes (with dashboard edit) |
| Source writer (fixed role, FR-053) | yes | yes | yes (with dashboard edit) |
| Editor | no | no | yes (with dashboard edit, FR-054) |
| Viewer | no | no | no |

Reading change events does not use these permissions. It uses the existing annotation read permission (FR-022).

## Provisioning

File provisioning (FR-005, FR-055) accepts the same fields. Only server administrators can provision sources from files. Provisioned sources carry a provisioned marker so the UI can show them as read-only.

## Audit

Create, update, delete, restore and rotate are written to the audit trail with the acting user (FR-058), where auditing is available.
