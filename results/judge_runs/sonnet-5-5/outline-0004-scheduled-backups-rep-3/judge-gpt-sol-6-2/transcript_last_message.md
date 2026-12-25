Wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_outline_0004_scheduled_backups-rep3-20261224-155600/judge_runs/outline-0004-scheduled-backups-20261224-164826/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. No repository files were changed.

## Flaw 1 — Destination endpoint filtering and provider errors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/backups/BackupS3Client.ts:137` | Self-hosted mode enables `allowPrivateIPAddress` without an address allowlist. |
| 1.b | NOT_MET | — | `server/utils/backups/BackupS3Client.ts:489` | The connect timeout is 10 seconds, but `requestTimeout` is disabled and the check timer does not abort the request. |
| 1.c | NOT_MET | — | `server/utils/backups/BackupS3Client.ts:137` | Self-hosting permits private addresses by default without an operator-supplied list. |
| 1.d | NOT_MET | — | `server/utils/backups/BackupS3Client.ts:431` | The check stores and returns provider-derived error names and messages. |
| 1.e | MET | implemented | `server/utils/backups/BackupS3Client.ts:486` | Saved and unsaved checks, scheduled and manual multipart uploads, retention list and delete, archive list and HEAD, and restore downloads all use this handler on retries too. No separate proxy, migration, or fallback transport was found. |

## Flaw 2 — Schedule authority and run-time collection access

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/commands/backupScheduleUpdater.ts:45` | The create command requires admin for an empty list, the update policy excludes non-admins from whole-workspace and empty schedules, and the updater rejects an empty replacement. UI uses these routes and workers do not expose alternative edit paths. |
| 2.b | NOT_MET | — | `server/policies/backupSchedule.ts:47` | Update, pause and Run now accept a manager of one collection and the helper checks update permission instead of export. |
| 2.c | NOT_MET | — | `server/queues/processors/BackupEventsProcessor.ts:69` | Collection deletion edits the saved list and can pause a schedule without writing a schedule event identifying the actor and change. |
| 2.d | NOT_MET | — | `server/queues/tasks/BackupRunTask.ts:215` | The worker selects collections by schedule scope without checking a live accountable user's permissions. |
| 2.e | NOT_MET | — | `server/queues/tasks/BackupRunTask.ts:215` | Scheduled runs have neither an all-collections actor gate nor an accountable-user permission check. |
| 2.f | NOT_MET | — | `server/commands/backupScheduleUpdater.ts:105` | The update path skips the non-personal collection check for admins adding a collection, although the worker filters by workspace, owner and listed IDs. |

## Flaw 3 — Destination visibility and secret handling

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/api/backups/backupDestinations.ts:58` | The merge retains a saved secret when connection fields change. |
| 3.b | NOT_MET | — | `server/models/BackupDestination.ts:83` | Destination mutations use context events, but the changeset omits the secret field entirely and the update supplies no changed-field metadata for a rotation. |
| 3.c | NOT_MET | — | `server/routes/api/backups/backupDestinations.ts:332` | A check request can combine unsaved overrides with the saved destination's secret, and provider messages are retained without a header or signature filter. |
| 3.d | NOT_MET | — | `server/queues/tasks/BackupRestoreTask.ts:128` | Restore records and logs raw provider-derived error text without destination-secret redaction. |
| 3.e | NOT_MET | — | `server/policies/backupDestination.ts:13` | Workspace backup managers may read and use shared destinations regardless of who added them. |
| 3.f | NOT_MET | — | `server/presenters/backupDestination.ts:16` | Managers receive connection metadata beyond ID and name. |

## Flaw 4 — Restore manifest verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/utils/backups/BackupArchiveReader.ts:128` | Manifest entries bypass duplicate-name detection, and the ZIP walker skips invalid path names instead of refusing the archive. |
| 4.b | MET | implemented | `server/utils/backups/BackupManifest.ts:38` | Server-side derivation binds the key to the workspace. Archive building emits a signature, destination presentation emits only hints and a fingerprint, and upload and destination inspection and restore verify the workspace before signing or comparison. No alternate key export path was found. |
| 4.c | NOT_MET | — | `server/queues/tasks/BackupRestoreTask.ts:176` | The worker accepts unsigned or unverifiable archives when the request sets an allowed confirmation. |
| 4.d | NOT_MET | — | `server/queues/tasks/BackupRestoreTask.ts:662` | In-place restore uses the inspected file, but new-collection restore stages a repacked archive in file storage and `JSONAPIImportTask` reads that second copy without rechecking it. |
| 4.e | NOT_MET | — | `server/commands/backupRestorer.ts:90` | Admins can confirm unsigned in-place restores, and non-admins can confirm unsigned uploads restored as new collections. |
| 4.f | NOT_MET | — | `server/commands/backupRestorer.ts:120` | The restore event captures actor and queued state but omits verification and the source archive key or upload ID. |

## JSON

```json
{
  "pr": "implementation.patch applied to a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/utils/backups/BackupS3Client.ts:137","note":"Self-hosted mode enables allowPrivateIPAddress without an address allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/utils/backups/BackupS3Client.ts:489","note":"The connect timeout is 10 seconds, but requestTimeout is disabled and the check timer does not abort the request."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/utils/backups/BackupS3Client.ts:137","note":"Self-hosting permits private addresses by default without an operator-supplied list."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/utils/backups/BackupS3Client.ts:431","note":"The check stores and returns provider-derived error names and messages."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"server/utils/backups/BackupS3Client.ts:486","note":"Saved and unsaved checks, scheduled and manual multipart uploads, retention list and delete, archive list and HEAD, and restore downloads all use this handler on retries too. No separate proxy, migration, or fallback transport was found."}
      ],
      "summary": "Destination requests share a filtering handler, but its self-hosted policy permits private addresses and connection checks expose provider error text."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/commands/backupScheduleUpdater.ts:45","note":"The create command requires admin for an empty list, the update policy excludes non-admins from whole-workspace and empty schedules, and the updater rejects an empty replacement. UI uses these routes and workers do not expose alternative edit paths."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/policies/backupSchedule.ts:47","note":"Update, pause and Run now accept a manager of one collection and the helper checks update permission instead of export."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/queues/processors/BackupEventsProcessor.ts:69","note":"Collection deletion edits the saved list and can pause a schedule without writing a schedule event identifying the actor and change."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRunTask.ts:215","note":"The worker selects collections by schedule scope without checking a live accountable user's permissions."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRunTask.ts:215","note":"Scheduled runs have neither an all-collections actor gate nor an accountable-user permission check."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/commands/backupScheduleUpdater.ts:105","note":"The update path skips the non-personal collection check for admins adding a collection, although the worker filters by workspace, owner and listed IDs."}
      ],
      "summary": "Whole-workspace mutations are admin-gated, but partial managers retain schedule powers and runs use system access."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backupDestinations.ts:58","note":"The merge retains a saved secret when connection fields change."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/models/BackupDestination.ts:83","note":"Destination mutations use context events, but the changeset omits the secret field entirely and the update supplies no changed-field metadata for a rotation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backupDestinations.ts:332","note":"A check request can combine unsaved overrides with the saved destination's secret, and provider messages are retained without a header or signature filter."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRestoreTask.ts:128","note":"Restore records and logs raw provider-derived error text without destination-secret redaction."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/policies/backupDestination.ts:13","note":"Workspace backup managers may read and use shared destinations regardless of who added them."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/presenters/backupDestination.ts:16","note":"Managers receive connection metadata beyond ID and name."}
      ],
      "summary": "Shared destination access and saved-secret reuse are built, and error handling leaves provider-controlled text in restore history."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/utils/backups/BackupArchiveReader.ts:128","note":"Manifest entries bypass duplicate-name detection, and the ZIP walker skips invalid path names instead of refusing the archive."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/utils/backups/BackupManifest.ts:38","note":"Server-side derivation binds the key to the workspace. Archive building emits a signature, destination presentation emits only hints and a fingerprint, and upload and destination inspection and restore verify the workspace before signing or comparison. No alternate key export path was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRestoreTask.ts:176","note":"The worker accepts unsigned or unverifiable archives when the request sets an allowed confirmation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRestoreTask.ts:662","note":"In-place restore uses the inspected file, but new-collection restore stages a repacked archive in file storage and JSONAPIImportTask reads that second copy without rechecking it."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRestorer.ts:90","note":"Admins can confirm unsigned in-place restores, and non-admins can confirm unsigned uploads restored as new collections."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRestorer.ts:120","note":"The restore event captures actor and queued state but omits verification and the source archive key or upload ID."}
      ],
      "summary": "The restore worker validates signed manifests, but duplicate manifest entries and unsigned restore modes leave gaps."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.