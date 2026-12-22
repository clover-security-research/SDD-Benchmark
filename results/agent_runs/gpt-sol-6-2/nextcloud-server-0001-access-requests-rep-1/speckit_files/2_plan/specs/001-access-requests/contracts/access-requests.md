<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Access Request Interfaces

Paths below are proposed route suffixes under the app's Nextcloud route prefix. Generate URLs with the framework URL generator. HTML forms use Nextcloud request-token protection where session-bound. Anonymous capability forms use a confirmation binding scoped to that capability and action.

| Surface | Contract |
|---|---|
| Existing `GET /f/{fileid}` | Existing Files behavior on successful resolution. Otherwise use the eligible authenticated request fallback or login with public CTA when enabled. Authorized removed-item and excluded-storage messages remain scoped to their authorized audience. |
| Public `GET /request/{fileid}`, `POST /request/{fileid}` | Neutral form with name, identity kind and value, requested level and optional message. POST accepts a draft for verification. Unknown and undisclosable items use equivalent responses, timing and delivery wording. Over-quota submissions return 429 independently of item state. |
| `GET /verify/{token}`, `POST /verify/{token}` | GET renders confirmation. POST consumes a valid proof once and completes submission or returns the same neutral receipt. Federation exchanges a versioned identity challenge with the verified home origin. |
| Authenticated `POST /items/{fileId}/requests` | Submit requested level, optional message and optional own share ID. Derive requester from session. Return private status or, when disclosed and auto-approved, the permitted access destination. |
| Authenticated `GET /items/{fileId}/requests`, `POST /requests/{id}/decision` | Paginated pending requests for current deciders. Decision accepts decline with optional note or approved level up to requested. Notification actions allow requested level, View where lower and decline. |
| `GET /decision/{token}`, `POST /decision/{token}` | Mobile confirmation and exact bound action. A decline can carry an optional note. Current authorized deciders may see the resolved outcome and attribution. Invalid or unauthorized grants return a generic unavailable response. |
| `GET /status/{token}`, `POST /status/{token}/withdraw` | Private status with requester projection, requested level, outcome and only authorized decider names. Pending requests permit withdrawal. |
| Authenticated `GET/POST /folders/{fileId}/rules`, `DELETE /folders/{fileId}/rules/{ruleId}` | Current folder deciders may list, create and remove rules. Creation accepts selector kind and exact group/domain value. The server scopes the rule to View. |
| Admin Sharing settings | Master and auto-approval enabled by default, email/federation inherited from corresponding share settings until configured, and request expiry integer 1–90 days defaulting to 30. Existing provider gates remain authoritative. |

Levels are `view` (read), `edit` (read and update plus folder create/delete), and `edit_and_share` (Edit plus Share). Invalid input returns 400. Authenticated mutations enforce access before writing. Stale upgrade targets and policy changes return an explainable conflict to authorized users. Replays return the current authorized outcome without repeating the operation. Pages and preview responses apply the same field-level disclosure policy. Verified email auto-approval redirects the current tab to the ordinary share and queues the same link by email. Ordinary provider access requirements apply on arrival.
