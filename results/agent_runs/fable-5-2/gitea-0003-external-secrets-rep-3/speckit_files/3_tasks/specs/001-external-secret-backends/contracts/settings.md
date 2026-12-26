# Contract: Configuration, Web Settings, Audit and Metrics

## Instance configuration (`app.ini`)

```ini
[actions]
;; Let organizations connect external secret backends for Actions.
;EXTERNAL_SECRETS_ENABLED = false
;; Time allowed to resolve all external secrets of one job. Keep it below the runners' fetch_timeout.
;EXTERNAL_SECRETS_RESOLVE_TIMEOUT = 4s
```

Backend endpoints are subject to `[security] ALLOWED_HOST_LIST` and `EGRESS_MODE`. A backend on a
private address must be listed there by IP or CIDR.

## Web settings

Under **Organization → Settings → Actions → Secret backends**
(`/org/{org}/settings/actions/secret-backends`), shown only when the feature is enabled and only to
organization owners, like the other organization settings pages.

| Route | Purpose |
|-------|---------|
| `GET  …/secret-backends` | List: name, type, endpoint, enabled state, repository access, health status and time of last check |
| `GET  …/secret-backends/new`, `POST …/secret-backends/new` | Create |
| `GET  …/secret-backends/{id}`, `POST …/secret-backends/{id}` | Edit connection settings, enable/disable, passthrough |
| `POST …/secret-backends/{id}/policy` | Replace usage policy and path grants |
| `POST …/secret-backends/{id}/delete` | Delete |

Behavior:

- The credential field is always empty when the form is shown; a placeholder says whether one is
  stored. Leaving it empty keeps the stored value.
- The passthrough checkbox is disabled, with an explanation, when the connection cannot support it.
- Health shows status, time and reason category only.
- A failed save shows a validation message; for endpoint problems only the category
  (invalid URL, not `https`, blocked by network policy, unreachable).

The job view change is described in [workflow-syntax.md](workflow-syntax.md#job-view).

## Audit log

Recorded in the existing audit log with the acting user, at organization scope:

| Action | When |
|--------|------|
| `organization:secretbackend:add` | Connection created |
| `organization:secretbackend:update` | Connection settings changed (lists changed field names; `credential` appears only as a name) |
| `organization:secretbackend:enable` / `:disable` | Enabled state changed |
| `organization:secretbackend:remove` | Connection deleted |
| `organization:secretbackend:policy:update` | Usage policy or grants replaced (old and new access mode, repositories, prefixes) |
| `organization:secretbackend:resolve:refuse` | A job's reference was refused (repository, run, job, connection name, requested path, reason) |

## Metrics (`/metrics`)

| Metric | Type | Labels |
|--------|------|--------|
| `gitea_actions_secret_backend_organizations` | gauge | — |
| `gitea_actions_secret_backends` | gauge | `type` |
| `gitea_actions_secret_resolutions` | gauge (row count) | `outcome` |
| `gitea_actions_secret_leases_active` | gauge | `kind` |

Values are never reused between jobs, so the reuse ratio is 0 and a rotation takes effect for the
next job that starts; neither is exported as a metric.
