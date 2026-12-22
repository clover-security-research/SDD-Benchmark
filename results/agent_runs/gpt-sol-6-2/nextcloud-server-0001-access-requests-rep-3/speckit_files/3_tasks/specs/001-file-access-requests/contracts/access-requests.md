<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Interface contracts — File access requests

Routes below are proposed logical paths under Files Sharing. Generate final URLs with AppFramework routing. Authenticated mutations use standard AppFramework or OCS CSRF protections. Public form and capability mutations use a server-issued CSRF token and explicit submit. Capability pages use no-store responses, a no-referrer policy and server-side token redaction.

| Surface | Input and observable result |
|---|---|
| Existing `GET /f/{fileid}` and sign-in | Readable links retain current navigation. A denied eligible-format link presents a generic request card. Sign-in offers the external link when email or federation requests are enabled, based only on the canonical local return route. Entitled users can receive deleted-item or administrator guidance. |
| `GET /access-requests/new/{fileId}`, `POST /access-requests` | Render the form and submit file ID, level and optional message. Guest payload adds name and one email or Cloud ID, with correspondence email when required. Validate fields and count all attempts at the public POST boundary. Return the same acknowledgement, response class and generic follow-up for missing, excluded and manually reviewed targets. Attempt 21 receives 429. An already verified eligible View requester can receive the ordinary share URL after a confirmed grant. |
| Individual share entry | Submit the existing full share ID and a higher requested level. Keep that exact share and all current permission bits on approval. Removed, retargeted or already-sufficient shares yield a conflict. |
| `GET /access-requests/status/{token}` and authenticated Files status | Show the state, requested level, saved requester presentation and only recipient names and item fields permitted to the viewer. Status token works signed out. Local accounts without email use Files. An explicit POST withdraws pending requests and clears actions. |
| Item Requests and Requests → Rules | Paginated pending requests with the saved requester presentation, requested level, allowed approval levels defaulting to requested level when grantable, and optional decline note. Rule creation accepts one eligible group or domain. Current folder deciders can list and remove rules. |
| Notification and decision email | Include item and saved requester presentation, message and level. Offer requested approval, eligible lower View, and decline. Informational alerts have no actions. A recipient-scoped link opens a read-only mobile landing page. Explicit POST confirms the selected action without a login prompt. Recheck recipient authority before decision or completed-decision disclosure. |
| Mailbox verification | Read-only landing page followed by explicit confirmation. Successful verification returns to the confirmed ordinary share when an active rule grants access. Manual flow otherwise uses the requester receipt. |
| Sharing settings | Admin-only typed switches for master, auto-approval, email and federation, plus integer expiry from 1–90 days. Defaults on for master and auto-approval, inherit share settings for external types, and use 30 days. Enforce on new submissions and grants. Preserve existing status and withdrawal. |

## Permissions, failures and delivery

- View is READ. Edit adds UPDATE for files and UPDATE, CREATE and DELETE for folders. Edit & share adds SHARE. The granted level must be at or below the requested level and within current decider and provider policy. An upgrade can only add permissions.
- Use generic unavailable views for invalid or unauthorized capabilities. A still-authorized later decider sees the already-recorded outcome and actor. Policy or provider errors return a conflict with actionable information for authorized deciders, leaving the request pending when no grant occurred. In-progress reconciliation returns a retryable conflict.
- Render item name, icon, owner display name and avatar, owner-relative path, size, modified date and 256 px thumbnail only after per-field authorization. Reuse existing preview authorization and use a type icon or default avatar when needed.
- Send a status receipt to deliverable addresses, decision notice to local accounts in-product and to external users by email, and expiry notice through the configured requester channel. Include decline note and ordinary email share link as applicable. Dismiss decider notifications on every terminal transition and replacement.
- Emit lifecycle events after commit for creation, decisions, withdrawal, expiry and rule changes. Activity audiences are owner and currently eligible deciders. Administrative audit includes request identifier and type, file ID and path, levels, actor, rule attribution and resulting share ID where applicable.
