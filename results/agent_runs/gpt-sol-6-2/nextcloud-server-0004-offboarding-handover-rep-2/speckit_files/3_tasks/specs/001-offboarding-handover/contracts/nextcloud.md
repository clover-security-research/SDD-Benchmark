<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Nextcloud interfaces

| Surface | Behavior and authorization |
|---|---|
| Accounts | Create or update open plan, amend and cancel before cutoff. Instance admins manage all accounts. Offboarding admins and scoped delegated admins/team leads manage non-admin targets as defined in the [plan](../plan.md). Successor search offers enabled accounts except the leaver and shows eligible “Me” first |
| Plan detail and My offboarding | Visible to leaver, current successor, still-authorized creator and authorized managers. Show participants, local date/effective cutoff, status, source, original creator and summary. Only the leaver sees personal paths and can edit marks/notes or download the ZIP before cutoff |
| Delegated settings | Team-lead toggle defaults on, cutoff defaults to 18:00, editable out-of-office template, connector setup/test controls and latest 500 redacted deliveries. Connector management and failed-cutoff retry require instance or offboarding admin authority and protected-account restrictions |
| Files and WebDAV | Accessible as `Handover from <leaver>` during handover and dated destination after transfer, using a unique suffix on collisions. Preview permits read and eligible current-file colleague shares subject to share policy. Write, delete and sharing historical entries are denied. Current eligible notes appear in Files sidebar. Remove the preview when cutoff starts |
| Report and consent | PDF downloads use session authorization and a private response. Reports go in-app and by email to successor and creator, or designated administrator for HR. Consent actions require the current incoming share owner and constrain the new share to the still-valid original rights and expiry. Preserve existing successor access |
| OCC | `offboarding:plan:list [--status=STATUS]`, `offboarding:plan:retry <plan-id>` and `offboarding:connector:list`. Use trusted instance operator context, enforce the same state and scope checks, omit secrets and personal paths, and return nonzero on rejected operations |

Use normal authenticated AppFramework routes and CSRF protection for browser mutations. Carry a revision on mutations and surface a conflict if a competing edit or cutoff wins. Return a generic inaccessible resource response when the caller lacks plan visibility.

Notify the leaver by mail and in-app at creation with the optional message, and notify the successor on assignment. Send changes and cancellations to affected participants. Send the personal-export reminder three days before cutoff, or with notice on a shorter future handover. Skip immediate-cutoff reminders.

Emit typed lifecycle events for created, updated, cancelled, cutoff started and completed after durable transitions. Include plan ID, participant UIDs and revision. Activity entries cover leaver creation/changes and successor assignment/completion. Audit records include actor/source, action, transition or step, attempt and sanitized outcome, including connector lifecycle and secret rotation.
