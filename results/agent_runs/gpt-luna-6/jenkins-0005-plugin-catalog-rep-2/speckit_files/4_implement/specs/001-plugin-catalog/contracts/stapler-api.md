# Stapler and JSON Contract: Plugin Catalog

## Surface

The catalog page is exposed from the built-in Plugin Manager at `/pluginManager/catalog`. The page and handlers are served by a `PluginCatalogAction` (or equivalent Stapler child) backed by catalog services. Read data is available through Jenkins' Stapler `/api/json` export. This contract uses Jenkins' normal authentication, authorization, and CSRF crumb behavior; it does not introduce a separate REST service or authentication scheme.

All mutation handlers require POST and validate the applicable permission server-side. GET handlers are read-only. Form buttons may be hidden when unauthorized, but that is only a presentation aid; handlers enforce permissions independently.

## Permission Rules

| Operation | Required permission |
|---|---|
| Browse catalog, sites, requests, queue, history | Overall/Read or Overall/SystemRead |
| File a request | Overall/Read |
| Edit own pending request | Overall/Read and requester ownership |
| Approve/reject request | Plugins/Install or Overall/Administer |
| Queue install, upgrade, or rollback | Plugins/Install or Overall/Administer; active catalog entry required |
| Add/edit/remove catalog entries; enable/disable; configure schedule; immediate apply | Overall/Administer |
| Add a private site | Plugins/Install or Overall/Administer |
| Edit/delete/reorder own private site | Plugins/Install plus owner check |
| Edit/delete/reorder any private site | Overall/Administer |
| Read machine-readable queue/history | Overall/Read or Overall/SystemRead |

Overall/Administer retains all existing plugin management capabilities. The catalog endpoints do not relax checks on existing Plugin Manager or Update Center endpoints.

## Read Routes

| Route | Method | Purpose |
|---|---|---|
| `/pluginManager/catalog/` | GET | Catalog overview and links to sites, requests, queue, and history. |
| `/pluginManager/catalog/requests/` | GET | List requests visible to the user. |
| `/pluginManager/catalog/requests/{requestId}/` | GET | Request revisions, preview, approvals/decision, and history. |
| `/pluginManager/catalog/sites/` | GET | Registered private sites and existing configured site references; token values never appear. |
| `/pluginManager/catalog/queue/` | GET | Queued/running/completed actions, outcomes, source and timestamps. |
| `/pluginManager/catalog/history/` | GET | Retained action and audit history. |
| `/pluginManager/catalog/api/json?tree=...` | GET | Stapler-exported catalog data. Available exported properties are explicitly allowlisted. |

Read route results omit secret values and redact credentials from source URLs. Output exposes preview excerpts only for unrecognized responses and enforces the 2 KiB cap. Queue export includes plugin ID, resolved version, site, exact download URL, SHA-256, queuing user, originating request, status, result, and timestamps as required by FR-028.

## Mutation Routes

The concrete Stapler method names can follow the existing `doX` naming convention; each listed operation is a separate POST handler or an equivalent typed command endpoint.

| Operation | Required input | Result |
|---|---|---|
| Create request | plugin ID, exactly one registered site ID or source URL, optional requested version, justification | Request ID, pending status, source preview when applicable. |
| Edit request | request ID, current revision, revised fields | New revision and history entry; prior approvals remain visible but do not count for the revised content. |
| Approve request | request ID, current revision, optional comment | Approval record; request remains pending until two distinct authorized users approve current revision, then catalog entry/action are created atomically. |
| Reject request | request ID, comment | Closed rejected request with reviewer, timestamp, and retained comment. |
| Preview source URL | HTTP/HTTPS source URL | Recognized plugin details or bounded diagnostic result; deadline 20 seconds, total reads at most 5 MB. |
| Add/edit/remove catalog entry | entry fields or plugin ID | Updated catalog and audit record; removing does not uninstall. |
| Add/edit/delete/reorder private site | site fields/ID/order | Saved site metadata, with secret write-only; ownership/administrator constraints apply. |
| Test private site | site ID or unsaved metadata URL/certificate/token | Plugin count and signature validity, without returning a token. |
| Queue install/upgrade/rollback | catalog plugin ID, operation, optional version, timing choice | Queue action ID and `QUEUED` status. |
| Apply queue now | none or selected queued action IDs | Administrator-only run ID and initial status. |
| Configure schedule / toggle catalog | schedule or enabled value | Updated global configuration and audit event. |

Mutations validate a revision/version or current state to reject stale form submissions. A duplicate approval by the same actor for the same revision is rejected or treated as an idempotent no-op. Request approval and the resulting catalog/queue records are committed as one logical operation so a partial approval cannot leave an untracked installation.

## JSON Representation

JSON is returned using Jenkins Stapler export or `HttpResponses.okJSON`. Stable fields follow the data model names: `requestId`, `currentRevision`, `state`, `pluginId`, `requestedVersion`, `sourceSiteId`, `sourceUrl`, `queuedAt`, `resolvedVersion`, `sha256`, `status`, `result`, `startedAt`, and `completedAt`. Collection order is deterministic: private sites follow configured order; existing Update Center sites keep their configured order; audit records and actions are returned in timestamp order with stable ID tie-breaks.

JSON responses must:

- omit decrypted `Secret` values and redact token parameters from URLs;
- omit mutable internal Jenkins objects that are not part of the catalog contract;
- include `actorId` and time fields for actions/decisions;
- include warning/advisory identity for security skips;
- retain queue and completed-history data for at least 400 days;
- never expose more than the first 2 KiB of an unrecognized source response.

## Errors

Use Jenkins standard permission-denied and Stapler validation/error responses. Invalid state transitions, stale revisions, removed catalog entries, unknown sites, bad signatures, unavailable artifacts, active security warnings, preview timeouts, and size limits return actionable messages and leave an auditable outcome where an action was already queued. A failed connection check reports signature failure and plugin count if metadata was successfully parsed; it must not mark an invalidly signed private site as trusted.
