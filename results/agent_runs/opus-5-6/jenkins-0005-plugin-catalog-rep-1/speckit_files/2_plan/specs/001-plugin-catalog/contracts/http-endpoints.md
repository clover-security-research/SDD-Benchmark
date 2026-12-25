# Contract: Pages and Actions

Base path: `/plugin-catalog`. Everything returns 404 while the catalog is off.

**Roles**: R = Overall/Read, S = Plugins/Install, A = Overall/Administer, SR = Overall/SystemRead. S and SR users also need R. A includes all.

Every change is `POST`, annotated `@RequirePOST` or `@POST`, and protected by the crumb filter. Each method checks permission itself; hidden buttons are not a control. Validation errors return a form error, missing permission 403, unknown objects 404, stale content 409 with the current page.

## Reading (`GET`)

| Path | Access | Content |
|---|---|---|
| `/` | R | Entries, installed and available versions, next window or "no window set" |
| `/entry/{id}/` | R | One entry and its actions |
| `/sites/` | R | Name, URL without query, owner, order, state, last result. Never the token; only whether one is set, to those who may edit |
| `/queue/` | R | Waiting, running and completed actions |
| `/queue/api/json` | R | [queue-api.md](./queue-api.md) |
| `/requests/` | R | All for S, A and SR; own requests for others |
| `/requests/new` | R, signed in | Request form |
| `/requests/{n}/` | requester, S, A, SR | Request, review information, history |
| `/requests/{n}/preview` | as above | Preview state as JSON, for polling |
| `/requests/{n}/export` | S, A, SR | CSV history |
| `/windows/` | R | Window runs |
| `/audit/` | A, SR | Audit records |

## Entries and windows

| Path | Access | Parameters | Effect |
|---|---|---|---|
| `/addEntry` | A | `pluginId`, `source`, `policy`, `version`, `notes` | Adds an entry |
| `/entry/{id}/configure` | A | same | Changes it; a pin becomes `ADMINISTRATOR` |
| `/entry/{id}/delete` | A | | Removes it and cancels its actions |
| `/entry/{id}/install` | S, A | | Queues install or upgrade |
| `/entry/{id}/rollback` | S, A | `version`, `dependents` | Queues rollback; `dependents` is the confirmed list |
| `/entry/{id}/rollbackNow` | S, A | same | Runs only that rollback; 409 if a window is running |
| `/applyNow` | A | | Starts a window; 409 if one is running or Jenkins is shutting down |

## Sites

| Path | Access | Parameters | Effect |
|---|---|---|---|
| `/sites/add` | S, A | `displayName`, `url`, `certificate`, `token`, `tokenParameter` | Registers; caller becomes owner |
| `/sites/testNew` | S, A | same | Count and signature result, or reason and HTTP status |
| `/sites/{uid}/configure` | owner with S, A | same plus `tokenAction` (`keep`, `replace`, `remove`) | Edits |
| `/sites/{uid}/test` | owner with S, A | as edited | As `testNew` |
| `/sites/{uid}/confirm` | A, or S not in `changedBy` | `digest` | Confirms the change shown |
| `/sites/{uid}/delete` | owner with S, A | | Deletes; entries become *Source missing* |
| `/sites/{uid}/move` | owner with S, A | `before` (source key) | Moves this site |
| `/sites/reorder` | A | `order` (all keys) | Reorders all |
| `/sites/convert` | A | `id`, `certificate`, optional `token` | Manage as private site |

## Requests

| Path | Access | Parameters | Effect |
|---|---|---|---|
| `/requests/create` | R, signed in | `source` + `pluginId` + optional `version`, `pin`; or `sourceUrl`; and `justification` | Files; source URL starts a preview |
| `/requests/{n}/edit` | requester only | same | Edits; may void approvals |
| `/requests/{n}/choosePlugin` | requester only | `pluginId` | Chooses from an update-site preview |
| `/requests/{n}/retryPreview` | requester only | | New preview; 429 when limited |
| `/requests/{n}/approve` | S, A; not requester | `reviewDigest`, optional `comment` | Approves; 409 if stale or preview not ready |
| `/requests/{n}/reject` | S, A | `comment` (required) | Closes |

"Requester only" applies to administrators as well (FR-023). A reviewer may reject their own request; FR-026 restricts approvals only.

## Export

CSV, UTF-8, `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`. Columns: `time,user,event,field,old value,new value,comment`. Cells beginning, after whitespace, with `=`, `+`, `-` or `@`, or starting with a tab or carriage return, get a leading `'`. All cells are quoted.
