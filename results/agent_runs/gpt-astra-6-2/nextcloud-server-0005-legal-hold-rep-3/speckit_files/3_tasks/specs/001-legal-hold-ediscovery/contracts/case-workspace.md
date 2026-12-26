<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Case workspace contract

Proposed authenticated AppFramework routes use the app base `/apps/legal_hold`. The table abbreviates `/cases/{caseId}` as C. Browser mutations require the session's CSRF token. The server derives actor identity and privileges. Every nested resource lookup includes its parent case.

| Action | Route and input | Result and authority |
|---|---|---|
| List or open cases | GET or POST /cases. Create with name, matterNumber, description, defaultHoldType | List only accessible cases. Admin or delegated manager creates an open case and becomes owner. |
| Inspect or close | GET C, POST C/close, DELETE C | Team reads status, owner and dates. Owner or admin closes atomically or explicitly deletes an already closed case. Administrative audit survives deletion. |
| Manage team | POST C/members with local user ID, DELETE C/members/{memberId}, PUT C/owner with manager ID | Owner or admin, open case only. Transfer and access changes take effect together. |
| Select accounts | GET C/accounts with query and page cursor | Open case team searches ID, email and display name including disabled accounts. Return only selection identity. |
| Manage custodians | GET or POST C/custodians, PATCH or DELETE C/custodians/{assignmentId} | Open team assigns with case default or explicit notified/silent mode, changes mode, or releases. Return activation, mode, channel outcomes and acknowledgement to team. |
| Read and acknowledge notice | GET /notices/{noticeId}, POST /notices/{noticeId}/acknowledge | Only the authenticated addressed custodian with current notified assignment. Repeat acknowledgement is idempotent. Response contains case name, matter number, notice text and acknowledgement time. |
| Discover providers and collect | GET C/providers, POST C/searches with custodian IDs or all, provider IDs, typed filter tree and selected properties | Open team. Validate fields, types and operations against each selected provider. Return 202 and result-set ID. |
| Inspect snapshots | GET C/searches/{id}, GET C/searches/{id}/results with custodian and cursor | Team reads status, coverage by custodian/provider, reasons, counts and paged snapshots. POST rerun under C/searches/{id}/rerun creates an independent set. DELETE removes the set. Both mutations require open case. |
| Review original | GET C/items/{itemRef}, with sibling suffixes /original, /preview and /versions | Open team. Detail page uses current selectable and detail-only data, case tags, available versions and preview support. A preserved deletion copy is explicitly identified. Each associated byte or metadata request repeats the item authorization. |
| Tag | GET or POST C/tags, PUT or DELETE C/items/{itemRef}/tags/{tagId} | Team reads case labels. Open team defines and applies labels, ensuring both item and tag belong to case. |
| Export and deliver | POST C/exports, GET C/exports/{id}, GET C/exports/{id}/download, POST C/exports/{id}/deliveries with destinationId | Open team requests work, receives 202 and job ID. Team can inspect outputs and download unexpired completed ZIPs, including in closed cases. |
| Manage recipients | GET or POST C/destinations, PATCH or DELETE C/destinations/{id}, POST C/destinations/{id}/test | Open team manages case destinations. A test returns the sanitized result or a job ID. Credential fields are write-only. |
| Audit | GET C/log with cursor | Team reads immutable case history. Authorize and audit views and downloads, including reads after closure. |

Unauthenticated requests require login. Unknown and inaccessible case/item identifiers yield indistinguishable 404 responses. An authorized team sees validation errors for malformed input (400) and conflicts with a closed case (409). A released custodian grants access only to already-retained snapshots, log and exports. No live resolution or collection is available through that assignment. Check authority again when consuming a worker queue entry, before each collection page, publishing an output, transferring it and serving a download. Record actor, case, action, subject, time and outcome without adding foreign item details to case-visible errors or history.

## Search and reference semantics

Use the registered `NCU\Search\IAccountScopedSearchProvider` implementations with IDs `files`, `calendar` and `contacts`. Surface `getProperties()` capabilities for the current installation. Search one custodian at a time, paging each provider's stable ordering by limit/offset until exhausted. Persist inspected offset and unique snapshot rows together. Store partial rows and safe reasons for account unavailable, provider gone, explicitly truncated, metadata failures or source errors. A collection with any incomplete pair displays incomplete coverage. Missing optional file content capability is visible during query construction. Never silently weaken a saved filter on rerun.

The external reference is `<provider>:<custodian user ID>:<item ID>`. Escape percent signs and reserved characters in each component reversibly before joining the three fields. For example, the DAV item ID `personal:meeting` becomes `calendar:alice:personal%3Ameeting`. URL builders encode the resulting reference as one route segment. The route first removes the transport encoding, then parses the components exactly once. Keep a structured tuple internally and preserve the provider's opaque ID byte for byte.

Resolve the tuple without consulting the result-set table. Check installed/allowed provider, active assignment and actual source owner and collection/storage scope before exposing properties or reading content. Provider visibility through a share alone is insufficient. Verify a preserved file against its recorded owner, home storage, file ID and applicable hold interval. Use the capture at deletion only for a confirmed deleted file. A missing calendar/contact native stays unavailable. User-facing errors for inaccessible or missing references share one outcome.

## Administration

Instance admins enable the bundled app, configure defaults and the approved internal destination policy, delegate the settings section to groups, and inspect preserved bytes by account. Delegation confers case creation and access to assigned matters only. The three read-only OCC commands are `legal-hold:cases` (ID, matter, owner, status), `legal-hold:custodians <caseId>` (assignments, modes, dates) and `legal-hold:held-accounts` (distinct currently held account, active count, preserved bytes). Use nonzero exit for invalid input. Emit only opt-in aggregate metrics specified in FR-023.
