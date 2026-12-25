<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Access request interfaces

Proposed OCS base /ocs/v2.php/apps/files_sharing/api/v1/access-requests. Use standard OCS envelopes, typed response definitions and generated apps/files_sharing/openapi.json. Session actions require login and normal request protection. Public web routes below /apps/files_sharing/access-requests use same-origin forms with CSRF protection and scoped capabilities. Never accept actor or owner IDs as authority.

| Method and suffix | Input and result |
|---|---|
| GET /items/{id} | Card and server-allowed levels, pending summary or upgrade options for self |
| POST /items/{id} | level, message?, upgradeShareId?, replaceRevision? → receipt |
| GET /pending | cursor?, limit (default 25, maximum 100) → current authorized cards and next cursor |
| GET /{ref}/status and POST /{ref}/withdraw | Requester only → status |
| POST /{ref}/decision | approve with level or decline with optional note → outcome |
| GET or POST /folders/{id}/rules | Folder deciders list rules or add groupId or exact domain, one value per rule |
| DELETE /folders/{id}/rules/{ruleId} | Current folder decider → removed |
| GET or PUT /settings | Admin only → enabled, publicEmail, publicFederation, automatic, expiryDays and metricsOptIn |

Public web routes use GET /item/{id} and POST /item/{id} with name, kind (email or federated), identifier, level and optional message. Return receipt with reference, status URL and delivery explanation if unavailable. For unverified duplicates return generic challenge acknowledgement. GET /proof/{token}, /status/{token} and /action/{token} render only. POST to the same proof or action URL confirms the bound operation. POST /status/{token}/withdraw requires requester scope. Only decline accepts note. Never let body fields override token claims. Use no-store, no-referrer, redact secrets in logs and omit third-party resources. GET /preview/{id} independently verifies viewer and item disclosure, returns a 256 px thumbnail or generic fallback. A capability alone gives no file read rights.

Return 200 for reads and completed actions, 201 for creation, 202 for outstanding proof or processing, 400 for field errors, 401 for missing session, 403 for disabled or forbidden, 404 for unknown references or missing items, 409 for stale, busy or answered, 410 for expired actions, 429 with Retry-After for public limits and 503 for retryable provider failure. Supply stable error codes and translated explanations. Disclose “Already answered by {name}” only on valid related actions.

## Presentation

- Use view, edit, edit_share. Show name, icon, owner display name and avatar, owner-relative parent, size, modified date and preview only as permitted. Otherwise render generic card. Missing or trashed shows “This item no longer exists”. Unsupported group folders or external storage shows “Ask the folder administrator”. Neither accepts input.
- Below login show “Don't have an account here? Request access” only when eligible. Keep one public form, validate inline and preserve the ID. On submission show “Request sent. We'll let you know.” and pending withdrawal. Under an individual share offer “Request edit access” with higher levels only.
- Files → Requests, notification and mobile mail show requester name, origin, avatar, message, level and permitted item details. Offer requested approval, lower View if applicable and decline. Files picker defaults to requested and disables unauthorized choices. Advisory notices omit actions. Folder Requests → Rules shows creator and target with removal.
- “See your request” shows reference, state, requested and granted levels, decline reason, notified names and “Your request as deciders see it” with name, avatar and message. Only pending enables withdrawal. Send local outcomes in Nextcloud and external outcomes by mail with status and applicable protected share link. Confirmed automatic email approval navigates in the same tab.
