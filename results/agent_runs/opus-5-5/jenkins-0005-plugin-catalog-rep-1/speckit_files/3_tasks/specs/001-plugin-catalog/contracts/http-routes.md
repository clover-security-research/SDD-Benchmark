# Contract: HTTP routes (Stapler URL space)

**Feature**: `001-plugin-catalog` | Root object: `jenkins.plugins.catalog.PluginCatalog` (`RootAction`, url name `plugin-catalog`)

Conventions (apply to every route):

- All mutating routes are `POST` only (`@POST`/`@RequirePOST`), require a valid crumb (standard `CrumbFilter`),
  and check permission **at the time of the request** (FR-004). Unauthenticated/insufficient → 403
  (`AccessDeniedException3`), disabled catalog → 403 with message "Plugin catalog is disabled" (US7-1).
- Read routes for Overall/Read: catalog list, requests, request detail, request history export, queue, windows.
  Overall/SystemRead: all pages including Sites and Settings, read-only (FR-003c, US7-7).
- No response body, header, redirect target or error message contains a site token (FR-015). All URLs pass
  through `TokenRedactor`.
- Form posts use the standard Jenkins structured form submission (`json` parameter) unless noted; async helpers
  accept `application/x-www-form-urlencoded` and return JSON `{"status":"ok"|"error","data":…,"message":…}`
  (the existing `HttpResponses.okJSON`/`errorJSON` convention).

Legend — **R** Overall/Read · **SR** Overall/SystemRead · **S** Plugins/Install (Steward) · **A** Overall/Administer · **O** site owner.

## Catalog

| Method | Path | Permission | Behaviour |
|---|---|---|---|
| GET | `/plugin-catalog/` | R | Catalog tab: entries with policy, bound source, installed version, hold, flags. |
| GET | `/plugin-catalog/entry/{pluginId}/` | R | Entry detail, history of actions, **Roll back** / **Release hold** buttons for S. |
| POST | `/plugin-catalog/doAddEntry` | A | Body: `pluginId, policy, pinnedVersion?, source, notes`. Audited `ENTRY_ADDED`. |
| POST | `/plugin-catalog/entry/{pluginId}/doConfigSubmit` | A | Edit policy / bound source / notes. Audited `ENTRY_EDITED`. |
| POST | `/plugin-catalog/entry/{pluginId}/doRemove` | A | Removes entry, plugin stays installed (FR-008). Cancels its non-terminal queue actions. |
| POST | `/plugin-catalog/entry/{pluginId}/doQueue` | S | Param `type=INSTALL|UPGRADE`. Refused if a non-terminal action exists. Audited `ACTION_QUEUED`. |
| POST | `/plugin-catalog/entry/{pluginId}/doRollback` | S | Params `version?` (required when no `.bak`, must be listed by bound site and warning-free), `now=true|false`. `now=true` starts a `ROLLBACK_NOW` window immediately (FR-038). Refused when no entry (US6-5). |
| POST | `/plugin-catalog/entry/{pluginId}/doReleaseHold` | S | Clears `RollbackHold`. Audited `HOLD_RELEASED`. |
| GET | `/plugin-catalog/entry/{pluginId}/versions` | S | JSON list of selectable rollback versions `{version, requiredCore, compatible, warnings[]}`; warned versions flagged unselectable. |

## Requests

| Method | Path | Permission | Behaviour |
|---|---|---|---|
| GET | `/plugin-catalog/requests/` | R | List with filters `status`, `requester`. |
| GET | `/plugin-catalog/requests/new` | R | Request form. |
| GET | `/plugin-catalog/requests/search?q=` | R | JSON: matching plugin ids across private sites (in Sites order) then UpdateCenter sites; each result lists `{pluginId, title, siteId, siteName, version, requiredCore, compatible, warnings[]}`. |
| POST | `/plugin-catalog/requests/preview` | R | Param `url`. Runs `SourceUrlFetcher` (rate limited, destination policy). Returns `SourcePreview` JSON (see data-model 4a). 429-style JSON error `{"status":"error","code":"RATE_LIMITED"}` when over limit; `code":"DESTINATION_NOT_ALLOWED"` when blocked (audited `PREVIEW_BLOCKED`). |
| POST | `/plugin-catalog/requests/doCreate` | R | Body: `pluginId+siteId+version?` **or** `url+selectedPluginId?`, plus `policy` (`LATEST_PATCH|PINNED`), `justification` (required). For `url`, the server re-fetches; client-supplied preview data is never trusted. Redirects to `/plugin-catalog/requests/{n}/`. |
| GET | `/plugin-catalog/requests/{n}/` | R | Reviewer page (FR-023): plugin, exact version, bound site or redacted URL, dependency plan with versions, active warnings with advisory links, pinned-conflict warning, approvals, history. Embeds `revision` in approve/reject forms. |
| POST | `/plugin-catalog/requests/{n}/doEdit` | requester (+R) | Pending only. Justification-only edit keeps approvals; substantive edit increments `revision`, clears approvals, logs `APPROVALS_RESET` (FR-024). |
| POST | `/plugin-catalog/requests/{n}/doApprove` | S (or A); ≠ requester | Param `revision` (required). Refused if: not pending, requester, already approved by user, revision mismatch (FR-026), preview missing SHA-256 for URL requests. Second distinct approval → `APPROVED`, entry created/reused (FR-009), install queued exactly once (FR-027). |
| POST | `/plugin-catalog/requests/{n}/doReject` | S (or A) | Param `comment` (required, non-blank), `revision`. → `REJECTED`. |
| GET | `/plugin-catalog/requests/{n}/history/export?format=json` | R | `application/json` per [request-history-export.schema.json](./request-history-export.schema.json); `Content-Disposition: attachment; filename="plugin-request-{n}-history.json"`. |
| GET | `/plugin-catalog/requests/{n}/history/print` | R | Printable HTML (print stylesheet, no navigation chrome) with the same content. |
| GET | `/plugin-catalog/requests/{n}/api/json` | R | Stapler export of the request (same shape as the export `request` object). |

## Sites

| Method | Path | Permission | Behaviour |
|---|---|---|---|
| GET | `/plugin-catalog/sites/` | SR or S | Ordered list of private sites (Move up/down for O/A), then read-only list of UpdateCenter sites; banner when `noSignatureCheck` is active. |
| POST | `/plugin-catalog/sites/doCreate` | S | `displayName, url, certificatePem, token?, tokenParameter?`. Owner = caller. Audited `SITE_ADDED` (+`SITE_TOKEN_CHANGED` if token). Response never echoes token. |
| POST | `/plugin-catalog/sites/{id}/doConfigSubmit` | O or A | URL change clears token (FR-016); blank token keeps; `clearToken=true` clears. |
| POST | `/plugin-catalog/sites/{id}/doDelete` | O or A | Entries bound to it flagged `SOURCE_SITE_MISSING` (FR-018). |
| POST | `/plugin-catalog/sites/{id}/doMove` | O (own site) or A | Param `direction=up|down`. Never changes any entry's bound source. Audited `SITE_REORDERED`. |
| POST | `/plugin-catalog/sites/{id}/doTestConnection` | S (SystemRead alone cannot trigger outbound fetches) | Returns `{pluginCount, signature: "valid"|"invalid"|"disabled", message}`; message sanitised by `TokenRedactor` (FR-017). |
| POST | `/plugin-catalog/sites/doConvert` | A | Param `updateCenterSiteId, certificatePem, displayName`. **Manage as private site** (FR-019). |

## Queue & windows

| Method | Path | Permission | Behaviour |
|---|---|---|---|
| GET | `/plugin-catalog/queue/` | R | All queued, running and completed actions (FR-035). |
| GET | `/plugin-catalog/queue/api/json` | R | Machine-readable queue; schema [queue-api.schema.json](./queue-api.schema.json). Supports standard `?tree=` and `?depth=`. |
| GET | `/plugin-catalog/windows/` | R | Window runs. |
| POST | `/plugin-catalog/doApplyNow` | A | Starts a window now (FR-031). If one is running → message, no second run. |

## Settings

| Method | Path | Permission | Behaviour |
|---|---|---|---|
| GET | `/plugin-catalog/settings` | SR | Read-only view of enabled state, schedule, time zone, next run, allow-list, `allowHttpSites`. Admins get a link to **Manage Jenkins → Security**. |
| POST | `/manage/configureSecurity/configure` (existing) | A | `PluginCatalogConfiguration` section: `enabled, schedule, timeZone, destinationAllowList, allowHttpSites`. |
| POST | `/descriptorByName/jenkins.plugins.catalog.PluginCatalogConfiguration/checkSchedule` | A | Form validation: cron + time zone, shows next run (US7-4). |
