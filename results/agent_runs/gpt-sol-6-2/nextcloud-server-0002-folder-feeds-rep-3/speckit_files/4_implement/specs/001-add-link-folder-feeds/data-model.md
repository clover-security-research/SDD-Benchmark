<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->


# Data Model

| Entity | Fields and relationships | Invariants |
| --- | --- | --- |
| Folder membership | Folder identity, acting UID, current mount and permissions | Resolve through the actor's current filesystem view. Upload is required for each management request. Feed folders must be ordinary home-backed storage, including shares of it |
| Feed | ID, folder storage identity and file ID, creator UID, display name, source URL and canonical origin, credential mode and ciphertext, saved filename, optional managed file ID, schedule and local slot, next UTC due time, pause reason, failure streak, last result/time/size, configuration revision | Folder moves and renames retain identity. Preserve creator UID as a historical reference after deletion. Unique managed file association. Validate names with Files validators and validate cadence against policy |
| Trigger | Feed ID, token lookup digest, encrypted copyable token, signing mode and encrypted secret, rotation generation | Only trigger feeds have a token. Invalidate immediately on rotation, deletion or schedule conversion. Signing secret is write-only and provisioned by an eligible editor |
| Import | ID, requester UID, destination folder identity, source, optional encrypted credentials, filename preference, progress and terminal status | Private to requester. Clear secrets and source overrides on terminal completion. Expire terminal records |
| Run | ID, optional feed or import reference, origin, initiator UID or trigger IP, charge UID, generation, optional scheduled slot and run overrides, state, lease/fence, attempts, bytes, outcome, timestamps | Queue records are durable. Unique scheduled slot per feed. Serialize execution per feed and protect publication against stale workers. Keep actor distinct from charged account |
| Transfer usage | UID and UTC day composite key, consumed and reserved bytes, reservation ownership by run | Atomic conditional accounting across workers. Release unused reservation and preserve received bytes, including partial and unchanged runs. Retain daily details seven days |
| Managed file | Existing Nextcloud node associated by storage identity and file ID | Storage ownership, shares, favourites and versions stay with the node. Delete removes feed. Feed deletion preserves file |
| Reporting aggregates | Daily imports and run counts, schedule counts, size distribution, unchanged count and large-file repeat counters | Publish only through opt-in reporting. Keep any folder/name correlation local with a 48-hour expiry |

## State transitions

- Feed starts active and queues an initial run. Manual pause, creator access loss, five consecutive failures or an incompatible interval can pause it. Successful changed or unchanged runs reset the streak. Budget skips leave it unchanged.
- An eligible member may resume a compliant feed. Access-loss resume assigns that member as creator and resets failures. Failure resume resets failures and retains the creator. Folder or managed-file deletion removes the feed and invalidates queued work.
- Runs progress from queued to claimed, staging and publishing, then changed, unchanged, failed, budget-skipped or cancelled. A disabled feature, stale definition, revoked authorization or deleted destination cancels publication. Terminal progress and notification events use the run ID for deduplication.
- Claim work, advance due slots and settle charges with conditional updates and portable transactions. Hold the feed publication guard through final state and access checks and the file operation. Reconcile interrupted runs against persisted publication evidence and current file identity before retrying any write.
