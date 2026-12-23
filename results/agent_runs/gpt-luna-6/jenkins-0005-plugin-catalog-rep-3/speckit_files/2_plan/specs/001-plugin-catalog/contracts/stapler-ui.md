# Stapler UI Contract: Plugin Catalog

This feature exposes Jenkins-rendered pages and form actions through Stapler. It does not add a stable third-party REST API in this release. All mutations are POST-only, use the normal Jenkins session/crumb protection, return validation feedback or a redirect, and re-check authorization on the server for every request.

The route names below describe the logical surface. Final Java `doX` method names and Jelly form actions should follow Jenkins Stapler conventions.

## Read surface

| Page/action | Required access | Contract |
|---|---|---|
| Catalog landing and entry detail | `Jenkins.READ` or `Jenkins.SYSTEM_READ` | Show enabled state, entries, plugin versions/policies, source, and active warnings. |
| Request list/detail/history | `Jenkins.READ` or `Jenkins.SYSTEM_READ` | Show current status, preview, requester, decisions, edits, comments, and attributable event history. |
| Site list/detail | `Jenkins.READ` or `Jenkins.SYSTEM_READ` | Show URL, ordering, owner, and validation status. Never return credentials or private key material. |
| Queue and action detail | `Jenkins.READ` or `Jenkins.SYSTEM_READ` | Show status, resolved version, source and download location, SHA-256 when available, actor, origin request, timestamps, warning/skip reason. |
| Request approval export | Reviewer/steward or administrator | Download CSV for one request, with fields for approval actor, timestamp, decision, and request event details. Correctly escape CSV content. |

## Mutation surface

| Operation | Logical route | Required access and behavior |
|---|---|---|
| Submit request | `POST /plugin-catalog/requests/submit` | Any Jenkins reader. Accept one plugin, optional version, registered-site selection or URL, and required justification. URL source returns bounded preview/status. |
| Edit pending request | `POST /plugin-catalog/requests/{id}/edit` | Requester while pending. Accept plugin/version/source/justification changes; append event and preserve prior approvals. |
| Approve/reject | `POST /plugin-catalog/requests/{id}/approve` and `/reject` | Steward/reviewer or administrator. Distinct approver identities; rejection requires comment. A requester counts only with reviewer permission. |
| Add/edit/remove/reorder entry; enable/disable; configure schedule; general apply | `POST /plugin-catalog/admin/...` | Administrator only. Enabling performs idempotent bootstrap from installed plugins. |
| Register/test/edit/delete/reorder private site | `POST /plugin-catalog/sites/...` | Steward/reviewer for a new site and owned-site operations; administrator may operate on any site/order. Test reports plugin count and signature result. Credential is accepted only on write and remains masked after save. |
| Queue install/upgrade/rollback | `POST /plugin-catalog/actions/...` | Steward/reviewer or administrator. Queue reflects maintenance schedule; rollback requires prior version or explicit available version. |

## Common behavior

- Form errors retain safe entered values and explain invalid source, timeout, invalid signature, duplicate approval, missing rejection comment, or unauthorized operation.
- Request previews show no more than 2 KB of unrecognized response content and do not read more than 5 MB total. No preview can hold the request open for more than 20 seconds.
- Credentials are never included in page models, responses, browser state, audit event details, exception messages, or exported files.
- All displayed source text, comments, plugin metadata, and diagnostic content are escaped. Forms include explicit labels and accessible validation/announcement behavior.
- Read-only users can inspect queue and history but do not receive mutation controls; server-side permission checks remain authoritative.
- Catalog disabled state blocks catalog scheduling/execution. Existing Plugin Manager routes retain their current `ADMINISTER` checks and behavior.
