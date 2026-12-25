# Contract: Web Pages, Routes and Permissions

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

The catalog is a `RootAction` at `/plugin-catalog`. A feature link is added to Manage Jenkins → Plugins. Feature enablement is a `GlobalConfiguration` on Manage Jenkins → Security (FR-043). When the feature is off, every route returns 404 and the Plugin Manager is unchanged (FR-044).

All state-changing routes are `@POST` and CSRF-protected by Jenkins' crumb mechanism. Each handler checks the permission in the table before doing anything, and model methods check it again.

## Permission group

| Permission | ID | Implied by | Scope |
|------------|----|------------|-------|
| Plugins / Install | `PluginCatalog.INSTALL` (`Plugins/Install`) | `Overall/Administer` | Jenkins |

It is independent of `Overall/Manage` (FR-040).

## Routes and required permission

Read-only views are visible to Overall/Read. Users with Overall/SystemRead see every page in read-only form (FR-042). "Read-only" means no form, button or POST route is shown or accepted for them.

| Route | Verb | Purpose | Required permission (FR-041) |
|-------|------|---------|------------------------------|
| `/plugin-catalog/` | GET | Catalog entries, policies, enable state | Overall/Read (view) |
| `/plugin-catalog/enable` | POST | Turn catalog on/off | Overall/Administer |
| `/plugin-catalog/entries/new` | POST | Add entry | Overall/Administer |
| `/plugin-catalog/entries/{pluginId}/edit` | POST | Edit policy, pinned version, notes | Overall/Administer |
| `/plugin-catalog/entries/{pluginId}/delete` | POST | Remove entry (does not uninstall) | Overall/Administer |
| `/plugin-catalog/entries/{pluginId}/install` | POST | Queue install/upgrade | Plugins/Install |
| `/plugin-catalog/entries/{pluginId}/rollback` | POST | Queue rollback (`mode=next-window` or `mode=now`) | Plugins/Install |
| `/plugin-catalog/requests/` | GET | Request list | Overall/Read |
| `/plugin-catalog/requests/new` | POST | File request (site plugin or source address) | Overall/Read |
| `/plugin-catalog/requests/{id}/` | GET | Request detail with preview, dependencies, warnings, site or source | Overall/Read |
| `/plugin-catalog/requests/{id}/edit` | POST | Edit own Pending request (requester only) | Overall/Read (and requester) |
| `/plugin-catalog/requests/{id}/approve` | POST | Approve (counts once per user) | Plugins/Install or Overall/Administer |
| `/plugin-catalog/requests/{id}/reject` | POST | Reject with mandatory comment | Plugins/Install or Overall/Administer |
| `/plugin-catalog/requests/{id}/approvals.json` | GET | Approval export (see json-api.md) | Overall/Read |
| `/plugin-catalog/sites/` | GET | Sites with status and verification result | Overall/Read |
| `/plugin-catalog/sites/new` | POST | Register private site | Plugins/Install |
| `/plugin-catalog/sites/{siteId}/edit` | POST | Edit site (own sites for Steward; any for admin) | Plugins/Install (own) or Overall/Administer (any) |
| `/plugin-catalog/sites/{siteId}/delete` | POST | Delete site (does not uninstall) | Plugins/Install (own) or Overall/Administer (any) |
| `/plugin-catalog/sites/{siteId}/test` | POST | Test connection: plugin count and signature result | Plugins/Install |
| `/plugin-catalog/sites/reorder` | POST | Reorder sites | Overall/Administer for any site; Plugins/Install may move only own sites |
| `/plugin-catalog/queue/` | GET | Queue and history (status, redacted URL, SHA-256, reason) | Overall/Read |
| `/plugin-catalog/window/` | GET | Window schedule, last/next run | Overall/Read |
| `/plugin-catalog/window/settings` | POST | Set maintenance window cron | Overall/Administer |
| `/plugin-catalog/window/apply-now` | POST | Run window immediately | Overall/Administer |
| `/plugin-catalog/audit/` | GET | Audit records | Overall/SystemRead |

## Mandatory behaviours

- **Refusals**: a Steward attempting an Overall/Administer action (FR-041, US2 scenario 2) receives HTTP 403 with a message, and nothing changes. The refusal is not audited as a change.
- **Two-approver rule**: an approval from the same user twice returns the request unchanged with its single approval (US1 scenario 5).
- **Edit rule**: editing plugin, version or source address clears approvals and returns the request to Pending (FR-019).
- **Source preview gate**: a source-address request whose preview failed cannot be approved (HTTP 409 with reason) until a successful edit (FR-017).
- **Token display**: token fields render as "saved" or empty only. The stored value is never rendered, echoed in errors, or placed in a URL (FR-011).
- **Redaction**: any URL shown on any page is passed through `RedactedUrl` (FR-011, FR-033).
- **Timeouts**: a preview that exceeds 20 s returns the timeout message to the requester (US6 scenario 3).

## Accessibility and UI conventions (NFR-004)

- Reuse Plugin Manager table and layout components (`st:` and `f:` taglibs; `_updateSite.js`/`_table.js` patterns where tables need sorting).
- Every control has a visible label; status is text as well as colour; focus order follows the reading order.
- Destructive actions (remove entry, delete site, roll back now) use `f:confirmationLink`-style confirmation.
