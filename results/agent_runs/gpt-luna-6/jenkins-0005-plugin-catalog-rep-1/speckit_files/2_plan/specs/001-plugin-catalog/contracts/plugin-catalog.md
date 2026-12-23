# Plugin Catalog Interface Contract

This is a v1 Jenkins core web contract for Stapler-bound page actions. The paths below are the intended stable page/action names; implementation should bind them through the normal Jenkins model and Jelly view conventions. This is not a versioned public REST API.

All state-changing actions require HTTP POST and Jenkins' normal CSRF crumb handling. All responses are scoped to the authenticated caller, do not include access-token values, and use Jenkins' standard permission-denied and form-validation behavior. Do not log submitted secrets or credential-bearing URLs.

## Read operations

| Method and path | Permission | Response |
|---|---|---|
| `GET /pluginCatalog/` | `Overall/Read` or `Overall/SystemRead` | Catalog page with active entries, requests visible to the caller, queue, site summaries, and retained history. Read-only users receive no mutation controls. |
| `GET /pluginCatalog/api/catalog` | `Overall/Read` or `Overall/SystemRead` | Page/API projection of active catalog entries and installed state; no private credential fields. |
| `GET /pluginCatalog/api/requests/{id}` | `Overall/Read` or `Overall/SystemRead` | Request, current preview, approvals/rejection, and edit/review history. |
| `GET /pluginCatalog/api/queue` | `Overall/Read` or `Overall/SystemRead` | Queued, running, skipped, failed, and retained completed actions, including credential-free source URL, checksum, actor, request, and timestamps. |
| `GET /pluginCatalog/api/sites` | `Overall/Read` or `Overall/SystemRead` | Ordered site summaries and connection status; never return token or token value. |
| `GET /pluginCatalog/api/history` | `Overall/Read` or `Overall/SystemRead` | Retained audit and maintenance-run summaries. |

The projection may be implemented as Stapler API exports or page data endpoints; field names must preserve the semantic information in the data model. Permission checks must occur server-side even when a page hides controls.

## Request operations

| Method and path | Permission | Request/result |
|---|---|---|
| `POST /pluginCatalog/requests/preview` | `Overall/Read` | Accept a recognized site plugin or URL candidate. Return preview success or bounded failure: HTTP status, content type, at most 2 KB excerpt, or explicit timeout. Limit total reads to 5 MB and wall time to 20 seconds. |
| `POST /pluginCatalog/requests/create` | `Overall/Read` | Accept `pluginId` or `sourceUrl`, optional `requestedVersion`, and required `justification`. Revalidate source limits; create a `PENDING` request and append a creation event. |
| `POST /pluginCatalog/requests/{id}/edit` | Request owner; `Overall/Read` required | Accept current plugin/version/source/justification fields while pending, or after approval only while its originating action remains `QUEUED`. Append before/after edit event and preserve approvals. For an approved request, atomically reconcile the request-created catalog entry and queued action under FR-005. Lock operative fields once resolution/deployment begins; reject edits after rejection/cancellation. |
| `POST /pluginCatalog/requests/{id}/approve` | `Plugins/Install` or `Overall/Administer` | Accept optional reviewer comment. Deduplicate by reviewer ID. The second distinct eligible approval atomically approves the request, creates or reuses the catalog entry according to FR-005, and queues work. |
| `POST /pluginCatalog/requests/{id}/reject` | `Plugins/Install` or `Overall/Administer` | Require a non-empty comment; atomically close as rejected and record reviewer/time/comment. |

## Catalog and queue operations

| Method and path | Permission | Request/result |
|---|---|---|
| `POST /pluginCatalog/configure` | `Overall/Administer` | Enable/disable catalog and set/clear validated maintenance cron. First enablement snapshots installed plugins as pinned entries exactly once. |
| `POST /pluginCatalog/entries/create` | `Overall/Administer` | Add a plugin, policy, optional pinned version, and notes. Reject duplicate active plugin entries and invalid version-policy combinations. |
| `POST /pluginCatalog/entries/{id}/edit` | `Overall/Administer` | Change policy, pinned version, notes, and active status. Append audit event. |
| `POST /pluginCatalog/entries/{id}/remove` | `Overall/Administer` | Remove eligibility while leaving the installed plugin untouched. |
| `POST /pluginCatalog/queue/install` | `Plugins/Install` or `Overall/Administer` | Queue install/upgrade for an active catalog entry. Record caller and request association where applicable. |
| `POST /pluginCatalog/queue/rollback` | `Plugins/Install` or `Overall/Administer` | Queue rollback to retained prior version or a selected version still offered by a trusted site. |
| `POST /pluginCatalog/queue/{id}/cancel` | `Plugins/Install` or `Overall/Administer` | Cancel only work that has not begun installation; preserve its audit outcome. |
| `POST /pluginCatalog/queue/applyNow` | `Overall/Administer` | Process eligible queued work immediately, even when no schedule is configured; still observe warning checks and safe-restart behavior. |

All queue writes require the catalog to be enabled and the plugin to have an active catalog entry. A stale or conflicting update returns Jenkins' standard conflict/validation response and leaves the prior state intact. Disabling the catalog suspends scheduled processing and delegated mutations but retains queued records; re-enabling resumes eligible records. The runner rechecks catalog state immediately before work and cancels queued actions whose entry was removed.

## Private site operations

| Method and path | Permission | Request/result |
|---|---|---|
| `POST /pluginCatalog/sites/create` | `Plugins/Install` or `Overall/Administer` | Accept display name, metadata URL, signing certificate, optional token and token parameter name. New site owner is the authenticated caller. Validate certificate and URL before saving. |
| `POST /pluginCatalog/sites/{id}/edit` | Site owner or `Overall/Administer` | Update allowed fields. Token is write-only: omitted/empty means retain existing token; an explicit clear flag removes it. Never return the saved token. |
| `POST /pluginCatalog/sites/{id}/delete` | Site owner or `Overall/Administer` | Remove the site from future resolution; retain historical action source details and installed plugins. |
| `POST /pluginCatalog/sites/{id}/test` | Site owner or `Overall/Administer` | Refresh/validate metadata and return signature validity, plugin count, and a bounded connection error. |
| `POST /pluginCatalog/sites/{id}/move` | Site owner or `Overall/Administer` | Move the owner's private site within the permitted private-site order. `Overall/Administer` can reorder the full site list, including public Jenkins sites. |

Private metadata must be accepted only if its signature chains to the certificate registered for that private site. Do not alter the trust configuration of the public Jenkins site. Private sites precede the public Jenkins site by default. When sources collide, the first trusted site in displayed order wins.

## Authorization and failure semantics

- `Plugins/Install` is a Jenkins-scoped permission assigned independently; it does not grant `Overall/Manage`.
- `Overall/Administer` retains all existing Plugin Manager capabilities and is accepted for operations that explicitly allow it.
- `Overall/SystemRead` grants read-only inspection; it never grants mutation.
- `Overall/Read` users may browse the catalog and queue and submit requests but cannot review or operate plugins unless they separately hold an allowed permission.
- Invalid or unreachable sources, invalid signatures, incompatible versions/dependencies, and active warnings fail closed with an explanation. A version with an active security warning is never deployable through these operations.
- A successful mutation records actor, UTC timestamp, entity, operation, and secret-free change summary. Responses must not expose stored access tokens.
- Post-approval edits intentionally retain earlier approvals as specified; UI history must show exactly which candidate details changed after each approval.
