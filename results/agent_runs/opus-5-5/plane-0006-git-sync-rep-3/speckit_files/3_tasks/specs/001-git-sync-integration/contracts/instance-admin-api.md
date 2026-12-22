# Contract: Instance admin API (`plane/license/urls.py`, `apps/admin`)

Base: `/api/instances/`. Permission: the existing `InstanceAdminPermission`. These endpoints back the `apps/admin` **Git Sync** page.

| Method & path | Purpose |
|---|---|
| `GET git-sync/configuration/` | Returns non-secret keys plus `{key: "set"|null}` for encrypted keys: `GIT_SYNC_ENABLED_BY_DEFAULT`, `GITHUB_APP_ID`, `GITHUB_APP_SLUG`, `GITHUB_APP_CLIENT_ID`, `GITHUB_APP_PRIVATE_KEY`, `GITHUB_APP_WEBHOOK_SECRET`, `GITHUB_APP_CLIENT_SECRET`, `GITLAB_OAUTH_CLIENT_ID`, `GITLAB_OAUTH_CLIENT_SECRET` (FR-050, FR-006) |
| `PATCH git-sync/configuration/` | Write-only for secrets: an omitted key is unchanged, and `null` clears it. Stored in `InstanceConfiguration` with `is_encrypted=True` |
| `GET git-sync/network-allowances/` | Lists `InstanceOutboundAllowance` plus `inherited` (read-only, from `WEBHOOK_ALLOWED_IPS`/`HOSTS`) and `is_cloud` |
| `POST git-sync/network-allowances/` | `{kind: "host"|"cidr", value, note}`. Returns `400` for overlaps with loopback, link-local, unspecified, multicast or broadcast, for Plane internal hosts, and on Cloud (FR-003). Takes effect immediately, with no restart |
| `DELETE git-sync/network-allowances/{id}/` | Remove |
| `PATCH git-sync/workspaces/{slug}/` | `{is_enabled: true|false|null}`: per-workspace beta flag (FR-049) |

Example from US1-5: `POST git-sync/network-allowances/ {"kind":"cidr","value":"10.20.0.0/16"}` → `201`; afterwards a workspace admin can test and save `https://10.20.4.7`.
