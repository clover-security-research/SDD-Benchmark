<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Proposed access request interfaces

Use AppFramework route attributes. JSON operations below use OCS v2 under `/ocs/v2.php/apps/files_sharing/api/v1/access-requests`, with standard OCS envelopes. Browser pages use `/index.php/apps/files_sharing/access-requests`. Existing /f/{fileid} and public share URLs retain their meanings.

| Method and relative path | Authorization and result |
| --- | --- |
| GET /items/{id} | Session or enabled public audience. Return card, allowed levels and identity methods, plus own pending state only with proof. |
| GET /items/{id}/preview | Separate disclosure check. Return image bytes via browser route or fall back to icon. |
| POST /items/{id} | Session uses current UID. Public requires name, type (email or federated), identifier. Both accept level (view, edit, edit_share), optional message, directShareId for local upgrade and replaceId with requester proof. Return pending or approved status. |
| GET /items/{id}/pending | Current decider only. Paginated pending requests with requester presentation, message, requested level and allowed answers. |
| GET /requests/{id} | Requester session or status capability. Return status projection below. |
| POST /requests/{id}/withdraw | Same requester, pending only. Return withdrawn status. |
| POST /requests/{id}/answer | Current authorized UID or scoped decision capability. Accept approve with level at most requested, or decline with optional note. Return outcome and actor display name. |
| POST /requests/{id}/verify | Single-use mailbox proof. Reevaluate matching rules and return status. |
| GET, POST /items/{id}/rules | Folder decider lists rules or adds kind (group or domain) and value. Validate creator membership or exact domain syntax. Return rule ID, creator, kind, value and creation time. |
| DELETE /items/{id}/rules/{ruleId} | Current folder decider. Verify binding and remove rule only. |
| GET, PUT /settings | Administrator only. Read or validate and update enabled, automation, email, federation booleans and lifetimeDays integer 1–90. Defaults true, true, current outgoing provider settings and 30 days respectively. |

## Browser and notification behavior

GET /item/{id}, /status and /decision render localized mobile pages. Carry mail secrets in URL fragments, remove from history on load and send in a dedicated request header over HTTPS. Suppress referrers, analytics and caching. Use session CSRF checks for browser writes and explicit scoped proof for anonymous mail actions. Never mutate on page load. Apply combined rolling 20/IP/hour before public submission processing including replacements. Ignore client-supplied actor or owner fields.

Cards show permitted name, owner-relative parent path, owner name and avatar, size, modification date, type icon and separately permitted thumbnail. Otherwise use generic labels and neutral images. Show “This item no longer exists” for deleted or trashed items and “Ask the folder administrator” for unsupported storage. Show “Request sent. We'll let you know.” for pending submissions.

Status includes state, requested and granted levels, notified display names, “Your request as deciders see it” with name, avatar and message, note and pending withdrawal control. Deliver “See your request” to reachable requesters. Never expose an existing status or share link to an unverified submitter. Give contactless federated applicants their new status capability at submission. Show verified automatic email grants in the same tab subject to password policy.

Notifications and email identify item, requester, avatar, message and level. Offer requested approval, View once and decline where authorized. Files defaults to requested level and allows eligible lower choices. Observers receive no actions. Public and embedded views expose controls only when the corresponding session and authority exist.

## Errors

Return field errors (400), missing proof (401), disabled or forbidden operation (403), unavailable item (404), conflict (409 including “Already answered by Lukas” with actual winner), expired or superseded action (410), throttled (429 with Retry-After) or retryable provider failure (503). Return processing (202) while reconciling. Never echo secrets, internal paths or private recipient identifiers in errors.
