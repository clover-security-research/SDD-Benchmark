# Contract: Web UI

The pages are server-rendered Go templates that use existing Fomantic and `tw-*` patterns. No Vue is needed. Locale keys are added only to `options/locale/locale_en-US.json`, under `audit.*`.

The compliance pages are linked from the existing audit navigation. They show only when `[audit] COMPLIANCE = true`. Otherwise every route below returns 404 and the current pages stay unchanged.

## Site admin: `/-/admin/audit_logs` (existing) plus new tabs

| Route | Page |
|---|---|
| `GET /-/admin/audit_logs` | Event list. Adds filters for time range, actor kind and service accounts. Paging carries `snapshot`. Each row shows the `seq` and a link to its event detail. |
| `GET /-/admin/audit_logs/export` | NDJSON export. In compliance mode it uses the shared export service. |
| `GET/POST /-/admin/audit_logs/destinations[/new\|/{id}]`, `POST …/{id}/test`, `POST …/{id}/delete` | Destination list with health columns (last success, last error, backlog, lag). There's a create/edit form. Credential inputs are `type=password`, never prefilled, and show a "credential set" hint. |
| `GET/POST /-/admin/audit_logs/retention` | Retention form. It shows the floor, the pending reduction and the date it takes effect. |
| `GET/POST /-/admin/audit_logs/holds`, `POST …/holds/{id}/lift` | Hold list grouped by state. The add form requires a reason. |
| `GET/POST /-/admin/audit_logs/sensitive_fields` | Built-in list (read-only) and an editable custom list |
| `GET/POST /-/admin/audit_logs/verify` | Range inputs, optional checkpoint file upload, and the result panel |

## Org owner: `/org/{org}/settings/audit_logs` (existing) plus a destination page

| Route | Page |
|---|---|
| `GET /org/{org}/settings/audit_logs` | The org slice (owner-only, research R4), with an export button |
| `GET /org/{org}/settings/audit_logs/export` | NDJSON export of the slice |
| `GET/POST /org/{org}/settings/audit_logs/destination`, `POST …/test`, `POST …/delete` | A single destination, with generic error categories only |

## Repository settings: `/{owner}/{repo}/settings/audit_logs`

In compliance mode, for org-owned repositories, only org owners and site admins can open this page. Everyone else gets 404. Nothing changes for user-owned repositories.

A notice appears on `/-/admin/notices` when a destination has been failing for more than 1 hour.
