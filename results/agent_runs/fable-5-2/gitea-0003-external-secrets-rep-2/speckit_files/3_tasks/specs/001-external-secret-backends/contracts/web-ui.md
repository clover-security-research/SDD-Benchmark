# Contract: Web Interface

Server-rendered Go templates in the style of the existing organization Actions settings pages (secrets, variables, runners), following `docs/guidelines-frontend.md`. Strings go in `options/locale/locale_en-US.json` only.

## Organization settings: Secret backends

Navigation: **Organization → Settings → Actions → Secret backends**, a new item in `templates/org/settings/navbar.tmpl` next to Secrets. The item and all routes exist only while `[actions] EXTERNAL_SECRETS_ENABLED` is true; otherwise the routes return 404 (FR-001). The routes sit in the organization settings group, which is limited to owners (FR-007).

| Method | Route (below `/org/{org}/settings/actions`) | Purpose |
|--------|----------------------------------------------|---------|
| GET | `/secret-backends` | List connections |
| GET, POST | `/secret-backends/new` | Create a connection |
| GET | `/secret-backends/{id}` | Connection details and its usage policy |
| POST | `/secret-backends/{id}/edit` | Change a connection |
| POST | `/secret-backends/{id}/delete` | Delete a connection |
| POST | `/secret-backends/{id}/check` | Run a health check now |
| POST | `/secret-backends/{id}/grants` | Add a grant |
| POST | `/secret-backends/{id}/grants/{grant_id}/edit` | Change a grant |
| POST | `/secret-backends/{id}/grants/{grant_id}/delete` | Remove a grant |
| GET | `/secret-backends/activity` | Resolution records |

### List

Per connection: name, type, address (or region), health status with the time of the last check, whether passthrough is on, and the number of grants. A connection with no grants is labeled as unused ("No repository can use this connection yet").

When the audit log is not recording, a notice says that changes to connections and policies are not being recorded.

### Create and edit form

- Type selector (Vault, AWS Secrets Manager); the remaining fields depend on the type, see [rest-api.md](rest-api.md).
- Credential inputs are password fields. On edit they are empty with the hint "Leave empty to keep the current credential". They are never pre-filled (FR-005).
- Changing the address or another field that decides where the credential is sent makes the credential required. The server enforces this; the form says why.
- Passthrough checkbox, unchecked by default, disabled with an explanation for types that do not support it.
- An address refused by the outbound network policy shows: "This address is not allowed by the instance's outbound network policy (`security.ALLOWED_HOST_LIST`)." Nothing about the target is shown.

### Connection details and usage policy

- The connection's settings without the credential, the health status, and a "Check now" button.
- Setup hints for the backend owner: the issuer URL and audience to trust, the claims or session tags Gitea presents, and the permissions the stored credential needs.
- Grants table: who (all repositories, or a repository with optional environments), path prefixes, actions. Add-grant form with a repository picker limited to the organization's repositories, an environments input and one or more path prefixes. A grant cannot be saved without a prefix (FR-013).
- Deleting a connection asks for confirmation and states that workflows referencing it will fail and its leases will be released.

### Activity

Table of resolution records, newest first: time, repository, run and job (linked), connection, path, key, version, outcome, reason, lease use. Filters for connection, repository and outcome. No values. A link leads to the organization audit log filtered to secret backend changes.

## Job view

In the Actions run view, a job that declared external secrets shows an **External secrets** block built from its resolution records (FR-048):

- One row per reference: connection, path, key, version when pinned, outcome and reason category. Never a value.
- For fork pull requests: "External secrets were withheld because this run was triggered by a pull request from a fork."
- A lease that could not be renewed is flagged on its row.

The block is visible to whoever can view the job's logs. The data is added to the job view response in `routers/web/repo/actions/view.go` and rendered by `web_src/js/components/ActionRunJobView.vue`.

A job that failed during resolution also has one log line stating the reference and the reason category.

## Administration

The existing statistics shown to administrators gain: organizations using secret backends, references resolved, values reused, leases issued (FR-049). The same counters are exported by the Prometheus collector.

## Screens are not available to

- Non-owner members of the organization: 404 from the settings group, as for other organization settings.
- Individual user accounts and repository settings: there is no such page. Connections exist only at organization level.
