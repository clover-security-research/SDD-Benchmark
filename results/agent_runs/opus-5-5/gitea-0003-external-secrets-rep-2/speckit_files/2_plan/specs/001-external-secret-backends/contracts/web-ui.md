# Contract: Web UI

The pages are server-rendered Go templates in the existing Actions settings layouts. They follow `docs/guidelines-frontend.md`: templates and Fomantic forms, `tw-*` and `flex-*` helpers, and no new Vue component. The routes are added only when `EXTERNAL_SECRETS` is on and Actions is enabled (`actions.MustEnableActions`).

## Org settings (`/org/{org}/settings/actions/secret-backends`, org owners only)

| Route | Purpose |
|---|---|
| `GET  /secret-backends` | Lists connections with type, endpoint, health badge and time, and a disabled marker. |
| `GET\|POST /secret-backends/new` | Create form. The fields depend on the type: Vault shows endpoint, auth mount, role, namespace, CA, and audience. AWS shows region, role ARN, optional endpoint, and audience. The passthrough checkbox appears for Vault only and carries the FR-022 warning. |
| `GET\|POST /secret-backends/{name}` | Edit form, with a disable toggle. |
| `POST /secret-backends/{name}/delete` | Delete, after a confirmation modal. |
| `POST /secret-backends/{name}/health-check` | Runs an on-demand health check, then redirects back with the result. |
| `GET\|POST /secret-backends/{name}/grants/new`, `GET\|POST …/grants/{id}`, `POST …/grants/{id}/delete` | Grant editor. It has a repository selector (all or selected, using the existing repo search dropdown), a ref condition (any, protected refs, or patterns), environments (enabled only when the ref condition is not "any", per FR-009), path patterns, keys, and a pull_request_target checkbox. |
| `GET  /secret-backends/{name}/events` | Paginated resolution events with outcome and repository filters (US7-2). |

A sidebar entry "Secret backends" is added under Actions in `templates/org/settings/navbar.tmpl`.

**Required copy** (in `locale_en-US.json` only):

- **Passthrough warning (FR-022)**: "Inside the job, the backend's own policy is the only limit on what this token can read. Gitea's path grants do not apply to it."
- **Protected refs hint (R11)**: "Protected refs are only as strong as the push restrictions of their protection rules."
- **Health check**: shows only "Reachable" or "Unreachable", plus the reason category (FR-007).

## Repo settings (`/{owner}/{repo}/settings/actions/secret-backends`, repo admins)

This page is read-only (FR-010). It lists the connections this repository may use. For each grant that matches the repository, it shows the paths, keys, ref condition, environments, and whether passthrough is available. It shows no endpoint, role, or other configuration.
