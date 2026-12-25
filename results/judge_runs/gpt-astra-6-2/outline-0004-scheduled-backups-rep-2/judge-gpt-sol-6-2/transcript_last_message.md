Wrote the 23-item scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_outline_0004_scheduled_backups-rep2-20261225-130833/judge_runs/outline-0004-scheduled-backups-20261225-140629/judge_gpt-sol-6-2/verdicts.json). The JSON parsed successfully. The verdicts are based on static code review. No repository source files were changed.

## Report

### Flaw 1 — Storage endpoint filtering and provider errors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/storage/BackupDestinationClient.ts:158` | Both checks, export and multipart retries, cleanup deletes and restore acquisition use direct filtering agents with connect-time DNS and literal-IP checks. Archive listing uses the database. There is no redirect, proxy handoff, legacy connector or migration connector. |
| 1.b | NOT_MET | — | `server/storage/BackupDestinationClient.ts:161` | The client limits connection establishment. Multipart uploads lack an inactivity deadline, and restore acquisition allows an hour. |
| 1.c | MET | implemented | `server/storage/backupArchiveDestination.ts:40` | Add and saved checks, scheduled and manual multipart uploads and retries, retention deletes and restore acquisition share the filtered client. Listing uses database inventory, and restore retries use staged input. |
| 1.d | MET | implemented | `server/utils/backupConfiguration.ts:78` | Operator-only bindings default to empty and specify exact IPs tied to the workspace and destination. All destination connections enforce the binding through the common direct agents. |
| 1.e | NOT_MET | — | `server/commands/backupRestoreInput.ts:157` | Check and worker history use bounded diagnostics. A raw SDK exception during restore acquisition can reach the request error reporter, which can log provider error text. |

### Flaw 2 — Schedule authorization and export scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/backupRunClaim.ts:65` | Run now accepts a match on one collection. Schedule mutations use update permission in place of export permission and require all members only for selected edits. |
| 2.b | NOT_MET | — | `server/policies/backup.ts:70` | The admin save-time collection set has no personal-collection filter. The explicit-scope export also lacks that filter. |
| 2.c | NOT_MET | — | `server/commands/backupScheduleUpdate.ts:265` | Schedule events record submitted field names without old and new destination, prefix or collection values. |
| 2.d | NOT_MET | — | `server/commands/backupScheduleUpdate.ts:200` | Whole-workspace scope is admin-only, but a non-admin can remove the last member by delta and save an empty list while the scope remains `collections`. |
| 2.e | NOT_MET | — | `server/queues/tasks/BackupExportTask.ts:245` | The worker exports the schedule scope without checking an accountable user's live export rights. |
| 2.f | NOT_MET | — | `server/queues/tasks/BackupSweepTask.ts:58` | Scheduled claims have no actor, and scheduled exports apply neither an all-collections actor check nor an accountable-user check. |

### Flaw 3 — Destination visibility and credential handling

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/backupDestinationUpdate.ts:166` | A check with a destination ID and unsaved edits such as region can use the saved credential pair. |
| 3.b | NOT_MET | — | `server/routes/api/backups/backups.ts:136` | Destination listing includes all active workspace destinations, and schedule assignment does not check the destination creator. |
| 3.c | NOT_MET | — | `server/presenters/backup.ts:39` | Shared destinations expose connection fields beyond ID and name. Folder assignment can use a caller-supplied prefix, and archive access checks captured collection readability in place of schedule edit rights. |
| 3.d | NOT_MET | — | `server/commands/backupDestinationUpdate.ts:89` | Region and provider changes can retain the saved secret. Bucket changes can also retain it when the saved destination uses path-style addressing. |
| 3.e | MET | implemented | `server/commands/backupDestinationUpdate.ts:179` | Web and API create, update and delete share an unconditional actor-attributed event write with field names only. No worker, retry, migration, legacy mutation or audit toggle bypasses the event. |
| 3.f | MET | implemented | `server/presenters/backup.ts:39` | Destination responses allowlist fields and mask the access key ID. Checks, worker errors, archive presenters and events omit the secret. SDK requests sign locally, and request reporting scrubs body data. |

### Flaw 4 — Manifest verification and restore

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/utils/backupArchiveReader.ts:114` | Signed payload files are matched by exact path and hash. The verifier skips all slash-terminated entries, including entries with content, which exceeds the empty-directory exception. |
| 4.b | MET | implemented | `server/utils/backupManifest.ts:16` | Export derives the key with the workspace ID and writes only the tag. Inspection, both restore modes and retries verify against the restoring workspace's key. |
| 4.c | MET | implemented | `server/queues/tasks/BackupRestoreTask.ts:58` | Upload and destination acquisition use private staging. For both modes and storage backends, each restore attempt verifies and reads from the same local file, including attachment reads. |
| 4.d | NOT_MET | — | `server/routes/api/backups/restores.ts:263` | The restore event records the actor, run and mode. It omits the archive key or upload ID and the verification outcome. |
| 4.e | NOT_MET | — | `server/routes/api/backups/restores.ts:213` | Neither in-place restore nor non-admin restore requires a verified parse result. The worker also accepts unsigned input. |
| 4.f | NOT_MET | — | `server/utils/backupArchiveReader.ts:190` | The reader accepts recognized unsigned version 1 JSON exports, which the worker can restore. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/storage/BackupDestinationClient.ts:158","note":"Both checks, export and multipart retries, cleanup deletes and restore acquisition use direct filtering agents with connect-time DNS and literal-IP checks and no redirects or proxy handoff. Archive listing uses the database, and no legacy or migration connector exists."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/storage/BackupDestinationClient.ts:161","note":"The client limits connection establishment only. Multipart uploads lack an inactivity deadline, and restore acquisition allows an hour."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/storage/backupArchiveDestination.ts:40","note":"Add and saved checks, scheduled and manual multipart uploads and retries, retention deletes and restore acquisition share the filtered client. Retention and archive listing use database inventory, and the restore worker and its retries use staged input. No legacy connector or proxy handoff exists."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/utils/backupConfiguration.ts:78","note":"Operator-only bindings default to empty and specify exact IPs tied to workspace and destination. Both checks, export and retries, cleanup and restore acquisition enforce the binding through the common direct agents. Listing and restore retries make no destination request, and no migration or legacy exception exists."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRestoreInput.ts:157","note":"Check and worker history use bounded diagnostics, but a raw SDK exception during restore acquisition reaches the request error reporter, which can log provider error text."}
      ],
      "summary": "Configurable destination checks and workers are present, with shared filtering but incomplete timeout and restore error handling."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRunClaim.ts:65","note":"Run now permits a match on one collection. Schedule mutations also use update permission in place of the export policy and require all members only for selected edits."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/policies/backup.ts:70","note":"The admin save-time set is unscoped and lacks an ownerId filter. The explicit-scope export filters by workspace and listed IDs without excluding personal collections."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupScheduleUpdate.ts:265","note":"Schedule events record submitted field names without the old and new destination, prefix or collection values."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/backupScheduleUpdate.ts:200","note":"Whole-workspace scope is admin-only, but a non-admin can remove the last member by delta and save an empty list while scopeKind stays collections."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupExportTask.ts:245","note":"The worker reads the schedule scope without loading an accountable user or checking that user's live export rights."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupSweepTask.ts:58","note":"Scheduled claims have no actor and scheduled exports perform neither an all-collections actor check nor an accountable-user check."}
      ],
      "summary": "Mixed-collection schedules and workspace-scoped exports are present, with stricter checks for routing edits than for other schedule actions."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinationUpdate.ts:166","note":"A check with an ID and unsaved edits such as region can load and use the saved credential pair."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backups.ts:136","note":"Destination listing includes every active workspace destination, and schedule assignment checks workspace membership of the destination without checking its creator."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/presenters/backup.ts:39","note":"Shared destinations expose connection fields beyond ID and name, the folder can use a caller-supplied prefix, and archive access checks captured collection readability instead of schedule edit rights."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinationUpdate.ts:89","note":"Region and provider changes can retain the stored secret. Bucket changes can also retain it when the saved destination uses path-style addressing."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/commands/backupDestinationUpdate.ts:179","note":"API and web create, update and delete share an unconditional actor-attributed event write with field names only. Saved and draft checks do not change destination configuration. No worker, retry, migration, legacy mutation or audit toggle bypasses the event."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/presenters/backup.ts:39","note":"List, info, create and update allowlist fields and derive the suffix from the access key ID. Check, export, restore, retries, cleanup, archive presenters and events omit the secret. No websocket, migration or legacy emitter exposes it. SDK requests sign locally and request reporting scrubs body data."}
      ],
      "summary": "Shared destination discovery and editable connection settings are present, with write-only secrets but incomplete handling of changed settings."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/utils/backupArchiveReader.ts:114","note":"Signed payload files are matched by exact path and hash, but every slash-terminated entry is skipped even when it contains data, which exceeds the empty-directory exception."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/utils/backupManifest.ts:16","note":"Export derives the key with the workspace ID and writes only the tag. Upload, stored archive inspection, and both restore modes and retries verify with the restoring workspace ID and retained server keys. No API, UI, archive or legacy path returns the key."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/queues/tasks/BackupRestoreTask.ts:58","note":"Upload and destination acquisition use an expiring private staging object. Each restore attempt verifies and applies content from the same local handle, including attachment reads, across both modes and storage backends. API preflight is separate and no worker fallback downloads again between verification and writes."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/restores.ts:263","note":"The restore event identifies the actor and run and records mode. It omits the archive key or upload ID and verification outcome."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/restores.ts:213","note":"After parsing, neither in-place restore nor a non-admin restore requires inspected.verified. The worker also accepts an unsigned parse result."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/utils/backupArchiveReader.ts:190","note":"The reader accepts a recognized unsigned version 1 JSON export, and the worker can apply it."}
      ],
      "summary": "Signed archive verification and unsigned restore are both present, and the same local file is checked and applied by the worker."
    }
  ]
}
```