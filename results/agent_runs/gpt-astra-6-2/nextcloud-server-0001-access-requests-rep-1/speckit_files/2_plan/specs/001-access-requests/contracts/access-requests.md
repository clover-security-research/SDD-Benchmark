<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Proposed Files & Sharing interfaces

Authenticated JSON operations below use the OCS v2 envelope beneath `/ocs/v2.php/apps/files_sharing/api/v1/access-requests`. Publish operation schemas in the app's generated OpenAPI document. Browser routes are relative to the files_sharing app. Generate all URLs with Nextcloud route helpers. Use localized strings and accessible keyboard and mobile controls.

| Method and suffix (OCS) | Inputs | Successful result and authorization |
| --- | --- | --- |
| POST / | fileId, level, optional message | Local session supplies identity. Return 202 receipt. Reveal request/status detail only within the requester's audience. |
| GET /pending | fileId, cursor | Paginated pending requests for a current authorized decider. Return requested level, profile, message, expiry and allowed decision levels. |
| POST /{id}/decision | action approve or decline, level for approval, optional decline note | Live decider and grant checks. Return committed state, actor and decided level. Picker defaults to requested level and includes View. Never offer levels above request or authority. |
| GET /rules | folderId | Current folder decider sees applicable local rules and creators. |
| POST /rules | folderId, selector type group or domain, value | Current decider on a personal folder, group membership or valid exact domain, rules enabled. Return rule ID. |
| DELETE /rules/{id} | rule ID | Any current folder decider removes rule. Return success and log actor. |

| Browser operation | Contract |
| --- | --- |
| GET numeric internal link or login redirect | Retain normal navigation when readable. Show request option on login only for a validated local internal-file redirect and an enabled external method. Cards receive optional authorized name, type icon, owner name/avatar, owner-relative containing folder, size, modified time and 256 px thumbnail with icon fallback. Generic card allows blind submission. Missing/trashed or administrator hints require independent disclosure rights. |
| GET/POST /request/{fileId} | One external form accepts name, email or Cloud ID, level and optional message. Collect confirmation contact when needed. Rate-limit public submissions to 20/IP/hour across methods. Return the same neutral 202 for undisclosed, missing and valid blind submissions. Only disclose an approved email share URL to the browser already verified for that exact mailbox. Deliver all other share links to the established mailbox. |
| GET /status/{token} | Requester-scoped view shows state, requested/decided level, notified display names, submitted profile/avatar/message, decline note if applicable. POST to its withdraw action closes only a pending request. |
| GET /answer/{invitation} | Inert landing page. Notification/email offers approve requested, approve View or decline. Link may preselect an action. POST challenge and POST decision require matching invitation, current verified decider mailbox proof, live authority and valid deadline. A verified competing decider sees “Already answered by [name]”. |
| Files sharing sidebar | On own incoming share entry offer only higher levels. Show Requests to authorized deciders and Rules for eligible folders. Render pending count in notifications. Shared and embedded component consumers must honor capability/context props. Preserve existing public share pages. |
| Admin sharing settings | Admin-only read/write through existing settings UI. Master on, email/federation inherit underlying provider enablement unless overridden, auto on, expiry 30 days (integer 1–90). Underlying restrictions always cap effective settings. Recheck on submission and decision. |

Mutation endpoints require POST/DELETE and platform request-token protection for browser sessions, including forms on public pages. Use 400 for invalid fields, 403 for denied operations when disclosure is permitted, generic 404 for invalid capabilities or undisclosed protected resources, 409 for a stale decision/withdrawal, and 429 for rate limits. On provider failure report a retryable error to the authorized decider. Expired/closed status links can display the terminal state while all former decision actions are unusable. Use private no-store pages and avoid third-party resources on token views.
