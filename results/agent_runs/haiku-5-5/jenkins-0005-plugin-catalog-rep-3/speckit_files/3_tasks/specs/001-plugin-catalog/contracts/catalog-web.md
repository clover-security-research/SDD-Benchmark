# Contract: Plugin Catalog web interface

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data**: [../data-model.md](../data-model.md)

This is the external interface the feature adds to a Jenkins controller: pages, actions, machine-readable forms and the permission each one needs. The catalog root is `/pluginCatalog/` (a root action, so it sits beside `/manage` and `/pluginManager`). Pages follow the Jenkins Stapler conventions: a GET renders a page, a POST performs an action and redirects, and `api/json` returns JSON.

**Permission key**: `R` = `Overall/Read`, `S` = `Overall/SystemRead` (read-only), `I` = `Plugins/Install`, `A` = `Overall/Administer`. Administrators hold every permission. A user without the required permission gets the standard Jenkins access-denied response (HTTP 403).

## Read-only pages (FR-035, FR-040)

| Route | Method | Permission | Behaviour |
|---|---|---|---|
| `/pluginCatalog/` | GET | `R` | Overview: catalog on or off, next window, queue summary, link to each page. |
| `/pluginCatalog/entries/` | GET | `R` | Catalog entries with policy, pinned version, notes, origin request and *Policy cannot be resolved* flags. `LATEST` is shown only to `A` (FR-004). |
| `/pluginCatalog/requests/` | GET | `R` | Requests, filterable by status. |
| `/pluginCatalog/requests/{id}/` | GET | `R` | Request detail: plugin, version, dependencies, active security warnings, site, preview, approvals, history (FR-017). |
| `/pluginCatalog/sites/` | GET | `R` | Sites in precedence order with status and last test result (FR-008, FR-009). |
| `/pluginCatalog/queue/` | GET | `R` | Queue and history with status, timestamps and the fields in FR-034. Paginated. |
| `/pluginCatalog/audit/` | GET | `A` | Audit records. Read-only for `S` if SystemRead is granted to the viewer. |

Every read-only page is also served to `S` users, who see the same content with all action controls hidden (FR-040, US7-2).

## Requester actions

| Route | Method | Permission | Behaviour |
|---|---|---|---|
| `/pluginCatalog/requests/new` | GET | `R` | Form: plugin (chosen from any registered site) or source URL, optional version, optional pin, justification. |
| `/pluginCatalog/requests/` | POST | `R` | File a request. When a source URL is given, the preview is fetched before the response (FR-013, FR-014). Returns the request; a failed preview still saves the request (FR-015). |
| `/pluginCatalog/requests/{id}/edit` | POST | `R` and owner | Edit a pending request. Justification-only edits keep approvals; plugin, version or source URL changes clear them (FR-018, FR-019). |

## Reviewer actions

| Route | Method | Permission | Behaviour |
|---|---|---|---|
| `/pluginCatalog/requests/{id}/approve` | POST | `I` or `A`, not the requester | Adds an approval. The second, different approval approves the request, creates or keeps the entry, and queues the action (FR-020, FR-022). |
| `/pluginCatalog/requests/{id}/reject` | POST | `I` or `A`, not the requester | Requires a `comment`. Closes the request (FR-021). |

## Catalog administration

| Route | Method | Permission | Behaviour |
|---|---|---|---|
| `/pluginCatalog/settings/` | POST | `A` | Turn the catalog on or off, set the maintenance window (cron) and the host allow-list. Audited (FR-037, FR-042). |
| `/pluginCatalog/entries/add` | POST | `A` | Add an entry (FR-003). |
| `/pluginCatalog/entries/{id}/edit` | POST | `A` | Change policy, pinned version or notes. Refused with a *changed by someone else* message if `version` is stale. |
| `/pluginCatalog/entries/{id}/remove` | POST | `A` | Remove the entry. Does not uninstall the plugin (FR-003). Cancels queued rollbacks for that plugin (US6-4). |
| `/pluginCatalog/window/apply-now` | POST | `A` | Start a window immediately (FR-030). |

## Stewardship actions

| Route | Method | Permission | Behaviour |
|---|---|---|---|
| `/pluginCatalog/queue/install` | POST | `I` | Queue an install or upgrade of a catalog plugin (FR-023). Refused for plugins not in the catalog. |
| `/pluginCatalog/queue/{id}/cancel` | POST | `I` | Cancels a queued (not running) action, and only the action's own queuer may cancel. |
| `/pluginCatalog/entries/{id}/rollback` | POST | `I` | Queue a rollback for the next window (FR-032, FR-033). |
| `/pluginCatalog/entries/{id}/rollback-now` | POST | `I` | Run the rollback immediately, then a safe restart (FR-033). |

## Private sites

| Route | Method | Permission | Behaviour |
|---|---|---|---|
| `/pluginCatalog/sites/new` | POST | `I` | Register a private site: display name, metadata URL, PEM certificate, optional token and token parameter (FR-006). The token is stored as a `Secret` (FR-011). |
| `/pluginCatalog/sites/{id}/test` | POST | Owner (`I`) or `A` | **Test connection**: fetch metadata, report plugin count and signature result (FR-009). |
| `/pluginCatalog/sites/{id}/edit` | POST | Owner (`I`) or `A` | Edit a site. An empty token field keeps the stored token. |
| `/pluginCatalog/sites/{id}/delete` | POST | Owner (`I`) or `A` | Delete a site. Installed plugins stay installed (FR-010). |
| `/pluginCatalog/sites/{id}/move-up` | POST | Owner (`I`) for own site, `A` for any | Change order (FR-008, FR-039). Keyboard-accessible equivalent of drag-and-drop. |
| `/pluginCatalog/sites/{id}/move-down` | POST | Owner (`I`) for own site, `A` for any | As above. |

A Steward who is not the owner receives the access-denied response for edit, delete and move actions on another Steward's site (FR-039 and US4-6).

## Machine-readable forms (FR-035)

Each read-only page has a JSON form at the same address with `/api/json` appended, for example `/pluginCatalog/queue/api/json`. The queue form returns the object described in [queue-entry.schema.json](queue-entry.schema.json). The same data is shown on the HTML page, so the two forms match (US7-1).

| Route | Permission | Returns |
|---|---|---|
| `/pluginCatalog/queue/api/json` | `R` | Queue and history array (FR-034). |
| `/pluginCatalog/entries/api/json` | `R` | Entries. `LATEST` is omitted for non-administrators. |
| `/pluginCatalog/requests/api/json` | `R` | Requests, without other requesters' private edit history. |
| `/pluginCatalog/sites/api/json` | `R` | Sites. Token and certificate private key are never included. |

## Error handling

- Validation errors (invalid cron, non-http(s) URL, `LATEST` by a Steward, missing rejection comment) return the form with an inline error message, never a stack trace.
- A stale `version` on a save returns the form with *This entry was changed by someone else; reload it* (spec edge case).
- A request that cannot be previewed is still saved (FR-015).
- Each operation writes an audit record on success and on refusal where the spec requires it (FR-037).

## Compatibility

Nothing changes for `Manage Jenkins → Plugins` (FR-041). The existing Plugin Manager routes and their permissions are unchanged. The only addition there is a link to `/pluginCatalog/` (plan, Source Code section).
