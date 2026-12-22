# RBAC Contract: Plugin Hub

Defined in `pkg/registry/apps/pluginhub/accesscontrol.go`, following the pattern in `pkg/registry/apps/plugins/accesscontrol.go`. See FR-090, D-9, D-11, and research R-8.

## Actions

| Action | Scope | Grants |
|---|---|---|
| `pluginhub.entries:read` | `pluginhub.entries:*` | Read catalog entries, the review payload, templates (redacted), public signing keys, hub settings, and the public catalog. |
| `pluginhub.entries:submit` | `pluginhub.entries:*` | `POST /submissions`, and create or edit config templates. |
| `pluginhub.entries:curate` | `pluginhub.entries:*` | Approve, reject, or revoke entries. Approve or reject templates. Delete templates. |
| `pluginhub.installations:read` | `namespaces:<stack>` | Read installations and stack settings. |
| `pluginhub.installations:write` | `namespaces:<stack>` | Install, uninstall, pin, unpin, upgrade to a new major version, and opt into auto-provisioning. |
| `pluginhub.settings:write` | `pluginhub.settings:*` | Change allowed sources, internal plugin IDs, air-gapped mode, and public catalog settings. |
| `pluginhub.signingkeys:write` | `pluginhub.signingkeys:*` | Create, rotate, or retire signing keys. |
| `pluginhub.signingkeys:sign` | `pluginhub.signingkeys:*` | Sign a build with the active account key. |

## Fixed roles and default grants

| Fixed role | Actions | Default basic-role grants |
|---|---|---|
| `fixed:pluginhub:reader` | `entries:read`, `installations:read` | Viewer, Editor, Admin |
| `fixed:pluginhub:author` | reader + `entries:submit` | *none* (assigned explicitly) |
| `fixed:pluginhub:curator` | reader + `entries:curate` | *none*, because it is security-sensitive (D-9) |
| `fixed:pluginhub:installer` | reader + `installations:write` | Admin (org/stack admin) |
| `fixed:pluginhub:accountadmin` | reader + `settings:write`, `signingkeys:write`, `signingkeys:sign` | Grafana Server Admin. On Cloud, the account admin. |

## Invariants that tests must cover

1. No fixed role that holds `entries:curate` also holds any `settings:*` or `signingkeys:*` action (FR-090).
2. Holding `curate` never lets a user approve an entry whose `status.submittedBy.uid` is their own (FR-016). The same rule applies to templates: the last editor cannot approve.
3. `installations:write` on stack A does not grant anything on stack B (US3 AS5, US5 AS5).
4. A curator or author without `settings:write` gets `403` on HubSettings and SigningKey writes (US6 AS2).
5. When `entries:read` is missing, the response is still `403`. A cross-account object is always `404`.
