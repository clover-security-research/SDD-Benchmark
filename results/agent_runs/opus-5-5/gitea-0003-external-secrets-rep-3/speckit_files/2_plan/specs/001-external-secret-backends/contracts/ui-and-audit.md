# Contract: Web UI and audit events

## Organization settings → Actions → Secret backends

The tab is added in `templates/org/settings/navbar.tmpl`. It is shown only when Actions and `[actions.external_secrets] ENABLED` are both on. The routes go in the org `/actions` settings group in `routers/web/web.go`. They are guarded by org-owner settings middleware, and when the feature is off they return 404.

| Route | Purpose |
|---|---|
| `GET  /org/{org}/settings/actions/secret_backends` | List: name, type, endpoint, enabled, passthrough, health status and time, grant count. Has a "Check now" button per row. |
| `GET/POST /org/{org}/settings/actions/secret_backends/new` | Create form. The type selector toggles the Vault or AWS fields. |
| `GET/POST /org/{org}/settings/actions/secret_backends/{name}` | Edit form, plus a read-only "Backend setup" box showing the issuer, the audience and an example role. The page also lists grants. |
| `POST …/{name}/enable`, `…/{name}/disable`, `…/{name}/delete`, `…/{name}/health-check` | Actions using `fetch-action.ts` |
| `GET/POST …/{name}/grants/new`, `GET/POST …/{name}/grants/{id}`, `POST …/{name}/grants/{id}/delete` | Grant forms: all repositories or a repository picker, environments, a protected-ref checkbox (pre-checked when environments are set), a `pull_request_target` checkbox with a warning, and path prefixes (one per line) |

UI rules:

- Use Go templates. These are simple forms, so no Vue (docs/guidelines-frontend.md).
- Use `tw-*` utilities and `flex-*` helpers.
- The passthrough checkbox shows the fixed warning (FR-024): "Passthrough tokens are limited only by the backend's own policy, not by the path prefixes configured here."
- Health status shows only the status class and time, never backend content.
- Strings go in `options/locale/locale_en-US.json` only, under `org.settings.secret_backends.*` and `actions.external_secrets.*`.

## Job view: external secrets table (FR-025)

The `routers/web/repo/actions/view.go` job response gains:

```json
"externalSecrets": [
  {"name": "DB_PASSWORD", "connection": "org-vault", "path": "secret/data/payments/db", "key": "password",
   "version": "", "passthrough": false, "outcome": "resolved", "outcomeText": "resolved", "leaseIssued": false}
]
```

The data comes from the `action_secret_resolution` rows of the job's selected attempt (task). `ActionRunJobView.vue` renders a compact table above the steps when the list is non-empty. Anyone who can view the run can see it. It never contains values.

## Audit events

Actions are registered in `models/audit/action.go`, and message templates follow the existing style. Metadata never contains values or tokens.

| Action | Scope | Metadata |
|---|---|---|
| `organization:secretbackend:create` | org | `secret_backend`, `type`, `endpoint` |
| `organization:secretbackend:update` | org | `secret_backend`, `fields` (changed field names), `endpoint` when it changed |
| `organization:secretbackend:enable` / `:disable` | org | `secret_backend` |
| `organization:secretbackend:delete` | org | `secret_backend` |
| `organization:secretbackend:grant:create` / `:update` / `:delete` | org | `secret_backend`, `grant_id`, `fields` |
| `repository:secretbackend:resolve` | repo | `secret_backend`, `path`, `key`, `version`, `run_id`, `job_id`, `task_id` |
| `repository:secretbackend:refuse` | repo | the same, plus `outcome` |
| `repository:secretbackend:lease:issue` / `:revoke` | repo | `secret_backend`, `run_id`, `job_id`, `task_id`, `kind`, plus `outcome` on revoke |
| `repository:secretbackend:passthrough` | repo | `secret_backend`, `run_id`, `job_id`, `task_id`, `outcome` |

The actor is the org owner for configuration events. For resolution events it is the run's trigger user, recorded with the existing `OriginSystem` origin, because there is no Actions origin and adding one is unnecessary. Resolution events are written once per reference.
