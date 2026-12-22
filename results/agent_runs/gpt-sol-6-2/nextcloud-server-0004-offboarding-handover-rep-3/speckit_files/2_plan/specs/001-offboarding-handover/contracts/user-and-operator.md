<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# User and operator contract

| Entry point | Behavior |
| --- | --- |
| Accounts → Schedule offboarding | Authorized managers provide successor UID, local last working day, optional local cutoff time and leaver message. Search lists enabled successors other than the leaver with eligible Me first. Save returns plan ID, revision, cutoff and state. Repeated create updates the editable plan. Explicit edits/cancellations carry the observed revision. Stale revisions or a claimed cutoff yield a conflict. |
| My offboarding | Leaver, current successor, authorized creator and in-scope managers see current plan, origin, schedule and state. Authorization failure yields the same inaccessible response as a missing plan. Only the leaver can change personal designations and notes or download the personal ZIP. Other viewers receive aggregate personal count and size only. Optional successor acceptance records acknowledgement without affecting schedule. |
| Files and WebDAV | The future preview has a recognizable root, live current content, scoped recoverable history, and folder notes in the web sidebar. The successor may issue read-only colleague grants within existing share policy. Mutation through the preview or derived grants fails. Old successor, cancellation, cutoff and personal designations invalidate access on subsequent requests, including direct downloads and historical endpoints. Eligible grants continue on the final content. |
| Report and notifications | Notify affected audiences on plan creation, changes and cancellation, and remind the leaver three days before cutoff. Creator and successor receive the privacy-filtered report in app and email including an authenticated PDF download. Connector-origin plans use connector status for the creator. A re-share action rechecks the original sharer's current authority before creating a grant. |
| Administration | Default enabled, delegated Offboarding setting, team-lead toggle on, configurable cutoff and reply. Instance admin and Offboarding delegate may retry failed cutoff. Preflight-only successor correction is allowed to those roles before retry. |
| OCC | `offboarding:plans:list [--status=STATE] [--output=json]`, `offboarding:connectors:list [--output=json]`, `offboarding:plans:retry PLAN_ID`. Lists are paginated or streamed and exclude secret and personal content. Retry reports accepted or a nonzero failure for invalid ID or state and uses the same claim service as web. |

Use authenticated AppFramework routes and normal CSRF controls for mutations. Audit actor or connector, cutoff start and ordered outcomes. Notify external apps of creation, update, cancellation, cutoff start and completion through typed events with plan ID and leaver and successor UIDs, emitted after commit. Consumers should deduplicate on event type and plan revision.
