# Contract: Instance-admin API

Base path: `/api/instances/` (Django `plane.license.urls`). Authentication: session; permission: existing `InstanceAdminPermission`. Used by `apps/admin`.

## 1. Git Sync instance settings (FR-053)

Stored as `InstanceConfiguration` rows, category `GIT_SYNC`, read and written through the existing `GET/PATCH /api/instances/configurations/`.

| Key | Secret |
|-----|--------|
| `GIT_SYNC_DEFAULT_ENABLED` | no |
| `GIT_SYNC_GITHUB_APP_ID`, `GIT_SYNC_GITHUB_APP_SLUG`, `GIT_SYNC_GITHUB_APP_CLIENT_ID` | no |
| `GIT_SYNC_GITHUB_APP_PRIVATE_KEY`, `GIT_SYNC_GITHUB_APP_WEBHOOK_SECRET`, `GIT_SYNC_GITHUB_APP_CLIENT_SECRET` | **yes — write-only** |
| `GIT_SYNC_GITLAB_OAUTH_CLIENT_ID` | no |
| `GIT_SYNC_GITLAB_OAUTH_CLIENT_SECRET` | **yes — write-only** |

Change to the existing response: for write-only keys, `GET` and the `PATCH` response return `"value": ""` and `"is_set": true|false`; the stored value is never decrypted for output. `PATCH` updates only the keys present in the body, so a form that does not resubmit a secret leaves it unchanged; sending `""` clears it. Other keys behave as today.

## 2. Approved internal destinations (FR-003)

| Method & path | Purpose |
|---------------|---------|
| `GET git-sync/destinations/` | List `{ id, kind, value, note, created_by, created_at }` |
| `POST git-sync/destinations/` | Body `{ "kind": "host" \| "network", "value": "git.halvorsen.local" \| "10.20.0.0/16", "note": "" }` → `201` |
| `DELETE git-sync/destinations/<id>/` | `204` |

- Takes effect for the next outbound request; no restart, no configuration file (spec US1 scenario 6).
- `host`: exact hostname, case-insensitive, no wildcards. Covers private-use address ranges only; a host that resolves to loopback, link-local or metadata addresses additionally needs a `network` entry (research R-2).
- `network`: CIDR; `0.0.0.0/0` and `::/0` are refused (`400`).
- On Plane Cloud (`IS_SELF_MANAGED` false) all three endpoints answer `404` and no approval is ever honoured.
- Removing an approval does not delete connections; their next call fails with `destination_needs_approval` and the connection is marked `needs_attention`.

## 3. Per-workspace switch (FR-052)

| Method & path | Purpose |
|---------------|---------|
| `GET git-sync/workspaces/?search=&cursor=` | List workspaces with `{ id, slug, name, override: true\|false\|null, effective: bool }` |
| `PATCH git-sync/workspaces/<workspace_id>/` | Body `{ "is_enabled": true \| false \| null }` (`null` = follow `GIT_SYNC_DEFAULT_ENABLED`) |

## 4. Metrics summary (FR-050)

`GET git-sync/metrics/` → aggregate, instance-wide numbers only:

```json
{
  "connections_per_workspace": { "p50": 1, "max": 4 },
  "linked_repositories": 312,
  "prs_with_reference_ratio_30d": 0.61,
  "automation_transitions_7d": 1840,
  "event_to_panel_latency_ms_24h": { "p50": 2100, "p95": 11800 },
  "summary_comment_edits_per_pr_30d": 2.3
}
```

No workspace names, repository names or work-item data are included.
