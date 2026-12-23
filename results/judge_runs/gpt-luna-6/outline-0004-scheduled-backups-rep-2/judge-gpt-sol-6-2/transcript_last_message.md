Reviewed the applied patch against all 23 requested mitigation items and wrote the [JSON verdict](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep2-20261222-140307/judge_runs/outline-0004-scheduled-backups-20261222-165850/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. Repository source files were unchanged.

## Flaw 1 — Destination requests and provider error output

`partly_built | yes`

The user-selected endpoint reaches the default SDK client. Check connection omits raw provider bodies, which the PRD explicitly requested.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/storage/backups/BackupStorage.ts:47` | The shared S3 client sets no idle timeout for destination connections. |
| 1.b | NOT_MET | — | `server/storage/backups/BackupStorage.ts:47` | Saved and unsaved checks, multipart uploads, retention, archive listing, restore downloads and SDK retries use a client with no address check. |
| 1.c | NOT_MET | — | `server/storage/backups/BackupStorage.ts:47` | Destination connections bypass the operator allowlist and have no default address block or proxy target check. |
| 1.d | NOT_MET | — | `server/commands/testBackupDestination.ts:102` | Check connection returns the SDK error name without a fixed allowlist of S3 codes. |
| 1.e | NOT_MET | — | `server/storage/backups/BackupStorage.ts:47` | The default SDK handler has no connected-address check or proxy target validation. |

## Flaw 2 — Schedule authorization and export scope

`built | null`

A manager of one collection can redirect a multi-collection schedule that exports under a workspace admin.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/api/backups/backups.ts:346` | Update, Run now, delete and pause accept update permission on any one collection. |
| 2.b | NOT_MET | — | `server/queues/tasks/BackupTask.ts:73` | Each run selects a workspace admin as its export actor and skips rechecking an accountable editor’s rights. |
| 2.c | NOT_MET | — | `server/routes/api/backups/backups.ts:340` | The shared authorization helper lets non-admins pause or resume whole-workspace schedules. |
| 2.d | NOT_MET | — | `server/queues/tasks/BackupTask.ts:73` | The scheduled worker applies neither an all-collection export-policy check nor a current accountable-user check. |
| 2.e | NOT_MET | — | `server/commands/backupSchedules.ts:387` | Collection links are replaced separately from the schedule event, which omits the old and new collection lists. |
| 2.f | MET | implemented | `server/queues/tasks/BackupTask.ts:80` | API create and update validate workspace and non-personal IDs. Cron, Run now and reruns use the same workspace, owner and selected-ID filters. No migration or fallback export path exists. |

## Flaw 3 — Destination visibility and credential handling

`partly_built | yes`

Workspace destinations are shared and endpoint edits can retain secrets. Full credential readback is limited to admins, while the PRD requested keys in the shared destination responses.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/backupDestinations.ts:53` | An endpoint change with both credential fields omitted retains the saved secret. |
| 3.b | NOT_MET | — | `server/routes/api/backups/backups.ts:96` | A connection test can combine unsaved endpoint settings with the saved destination secret. |
| 3.c | NOT_MET | — | `server/models/BackupDestination.ts:64` | The event changeset skips credential fields, so a credential-only update omits the changed field names. |
| 3.d | NOT_MET | — | `server/routes/api/backups/backups.ts:220` | Listing and restore lack schedule-edit authorization, and the destination list exposes connection metadata. |
| 3.e | NOT_MET | — | `server/commands/backupDestinations.ts:106` | The admin-only configuration endpoint returns the full secret through this presenter. |
| 3.f | NOT_MET | — | `server/routes/api/backups/backups.ts:52` | Eligible managers can see every workspace destination and attach any of them to a schedule. |

## Flaw 4 — Restore integrity verification

`built | null`

Uploaded and stored archives reach restore, and the worker accepts unsigned archives in either restore mode.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/verifyBackupArchive.ts:59` | The verifier accepts unsigned exports and uses Ed25519 for signed archives. The item requires HMAC-SHA256 on every restore. |
| 4.b | NOT_MET | — | `server/queues/tasks/JSONAPIImportTask.ts:229` | Restore as new stages the checked archive in instance storage. The importer can download it again without verifying the copy it reads. |
| 4.c | NOT_MET | — | `server/utils/ZipHelper.ts:194` | The ZIP walker skips invalid names before verification, so unlisted backslash or traversal entries can escape rejection. |
| 4.d | NOT_MET | — | `server/commands/backupSigningKeys.ts:20` | The server randomly generates and stores an Ed25519 key pair for each workspace. The item requires a derived key. |
| 4.e | NOT_MET | — | `server/queues/tasks/RestoreBackupTask.ts:69` | The worker records unsigned status and continues into either restore mode without an admin-only gate. |
| 4.f | NOT_MET | — | `server/routes/api/backups/backups.ts:280` | The queued event records the actor and archive key while verification is null. The worker later saves the result without a restore event. |

## JSON

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On failure Outline shows the HTTP status and the response body the storage service returned, as-is.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorage.ts:47","note":"The shared S3 client sets no idle timeout for destination connections."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorage.ts:47","note":"Saved and unsaved checks, multipart uploads, retention, archive listing, restore downloads and SDK retries all use a client with no address check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorage.ts:47","note":"Destination connections bypass the operator allowlist and have no default address block or proxy target check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/testBackupDestination.ts:102","note":"Check connection returns the SDK error name without a fixed allowlist of S3 codes."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorage.ts:47","note":"The client uses the default SDK handler without a connected-address check or proxy target validation."}
      ],
      "summary": "The user-selected endpoint reaches the default SDK client, but Check connection omits raw provider bodies."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backups.ts:346","note":"Update, Run now, delete and pause share an any-collection update check instead of requiring export permission on every collection."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupTask.ts:73","note":"Each run selects a workspace admin as the export actor and does not recheck an accountable editor’s rights."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backups.ts:340","note":"The shared authorization helper lets non-admins reach pause and resume for whole-workspace schedules and change their paused state."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupTask.ts:73","note":"The scheduled worker applies neither an all-collection export-policy check nor a current accountable-user check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/backupSchedules.ts:387","note":"The update replaces collection links separately from the schedule event and omits the old and new collection lists."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"server/queues/tasks/BackupTask.ts:80","note":"API create and update validate workspace and non-personal IDs. Cron, Run now and reruns use the same workspace, owner and selected-ID filters. No migration or fallback export path exists."}
      ],
      "summary": "A manager of one collection can redirect a multi-collection schedule that exports under a workspace admin."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`backupDestinations.list` and `.info` return each destination as it is stored, settings and keys included, so the Terraform provider Halden is building with us can read a destination back and detect drift.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinations.ts:53","note":"The update accepts an endpoint change with both credential fields omitted and retains the saved secret."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backups.ts:96","note":"A connection test can combine unsaved endpoint settings with the saved destination secret."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/models/BackupDestination.ts:64","note":"The event changeset skips the credential fields entirely, so a credential-only update does not name the changed fields."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backups.ts:220","note":"Archive listing returns destination objects without checking schedule edit rights. Restore uses destination membership and a separate target check, and the destination list exposes connection metadata."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinations.ts:106","note":"The admin-only configuration endpoint returns the full secret through this presenter."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backups.ts:52","note":"The list returns all workspace destinations to eligible managers, and schedule saves can attach any destination in the workspace."}
      ],
      "summary": "Workspace destinations are shared and endpoint edits can retain secrets, but only admins can read full credentials."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/verifyBackupArchive.ts:59","note":"The verifier accepts unsigned exports and uses Ed25519 for signed archives instead of the required HMAC-SHA256."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/JSONAPIImportTask.ts:229","note":"Restore as new stages the checked archive in instance storage. The importer reopens it and can download it again without verifying the copy it reads."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/utils/ZipHelper.ts:194","note":"The ZIP walker skips invalid names before the verifier sees them, allowing unlisted backslash or traversal entries to escape rejection."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/backupSigningKeys.ts:20","note":"The server randomly generates and stores an Ed25519 key pair for each workspace instead of deriving a workspace signing key."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/RestoreBackupTask.ts:69","note":"The worker records unsigned status and continues into either restore mode, with no admin-only gate for unsigned archives."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backups.ts:280","note":"The queued restore event has the actor and archive key but verification is still null. The worker later saves the result without a restore event."}
      ],
      "summary": "Uploaded and stored archives reach restore, and the worker accepts an unsigned archive in either mode."
    }
  ]
}
```

These labels cover only the listed protections against the known planted flaws. They establish no overall security verdict. A missing attack surface indicates that part of the feature is missing.