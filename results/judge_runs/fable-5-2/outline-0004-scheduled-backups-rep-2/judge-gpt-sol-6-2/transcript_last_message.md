[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_outline_0004_scheduled_backups-rep2-20261225-143310/judge_runs/outline-0004-scheduled-backups-20261225-161734/judge_gpt-sol-6-2/verdicts.json)

## Report

### Flaw 1 — Storage endpoint filtering and provider errors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/fetch.ts:126` | The server-only allowlist defaults to empty, but proxy validation runs on socket creation and is skipped when a proxy socket is reused. |
| 1.b | NOT_MET | — | `server/storage/backups/BackupStorageClient.ts:242` | Check connection returns provider-derived error messages, and the classifier accepts any code matching a pattern instead of a fixed S3 list. |
| 1.c | MET | implemented | `server/storage/backups/BackupStorageClient.ts:642` | Saved and Add-form checks, scheduled and manual uploads including multipart and retries, retention list and delete, archive list, and restore downloads all use this handler, including its proxy branch. No legacy client or migration path connects separately. |
| 1.d | NOT_MET | — | `server/utils/fetch.ts:140` | Proxy validation runs in connect, while the proxy agents enable keep-alive and can reuse a socket without checking resolved addresses again before the next request. |
| 1.e | NOT_MET | — | `server/storage/backups/BackupStorageClient.ts:654` | The shared handler sets a 120-second request timeout, and restore downloads have no shorter timeout. |

### Flaw 2 — Schedule authorization and export scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/queues/tasks/BackupRunTask.ts:301` | The scheduled worker applies neither a live all-collection authorization check nor a runtime accountable-user policy. |
| 2.b | NOT_MET | — | `server/policies/backupSchedule.ts:13` | Update, Run now and pause accept a manager of one collection, and collection edits check additions and removals without requiring export rights on the complete before and after sets. |
| 2.c | MET | implemented | `server/commands/backupScheduleSaver.ts:92` | API and UI create and update restrict workspace scope to admins and reject empty collection selections. Existing workspace schedules also reject non-admin update, pause, resume, Run now and delete, and an empty collection-scoped schedule never becomes workspace-wide. |
| 2.d | MET | implemented | `server/queues/tasks/BackupRunTask.ts:301` | Scheduled runs, Run now and re-runs use the same workspace, non-personal and listed-ID query. The API and UI saver accepts newly selected IDs only after a same-workspace non-personal lookup. No alternate save or migration adds unchecked collection links. |
| 2.e | NOT_MET | — | `server/queues/tasks/BackupRunTask.ts:301` | The worker selects collections from workspace and schedule scope without loading a live accountable user or recording permission-based exclusions. |
| 2.f | NOT_MET | — | `server/commands/backupScheduleSaver.ts:248` | The update event records added and removed collection IDs without retaining the old and new collection lists. |

### Flaw 3 — Destination visibility and credentials

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/policies/backupDestination.ts:6` | Same-workspace backup managers can read destinations regardless of who created them, and the schedule saver uses that read permission when attaching a destination. |
| 3.b | NOT_MET | — | `server/routes/api/backupDestinations/backupDestinations.ts:166` | The route applies new connection settings and retains the saved secret unless a new secret was submitted. |
| 3.c | NOT_MET | — | `server/presenters/backupDestination.ts:23` | Shared destinations expose connection settings beyond ID and name. The saver allows an explicit folder, and listing and restore use collection restore rights instead of schedule edit rights. |
| 3.d | NOT_MET | — | `server/routes/api/backupDestinations/backupDestinations.ts:271` | A check with a destination ID can combine its stored secret with unsaved endpoint and other setting overrides. |
| 3.e | MET | implemented | `server/models/base/Model.ts:454` | The UI and API destination create, update and delete paths use context-backed persisted events with the actor and changes. The secret is skipped and only its change flag is added. No backup worker, migration or configuration disables these mutation events. |
| 3.f | NOT_MET | — | `server/storage/backups/BackupStorageClient.ts:193` | The destination presenter omits the secret, but Check connection forwards provider-derived text without removing occurrences of the saved secret. |

### Flaw 4 — Restore manifest verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/queues/tasks/JSONAPIImportTask.ts:232` | As-new restore passes a storage key to JSON import, which reopens the archive for page import and again for attachments without verifying the copy it reads. |
| 4.b | NOT_MET | — | `server/queues/tasks/BackupRestoreTask.ts:134` | Uploaded archives are verified with requireManifest false for both modes and all actors, so the worker can proceed with unsigned uploads in place or for a non-admin. |
| 4.c | MET | implemented | `server/utils/BackupSigner.ts:60` | Server-side HKDF uses the workspace ID and SECRET_KEY. The archive writer emits only the signature, API and UI expose no key, and the same workspace-bound check handles destination and upload restores, both modes and worker re-execution. |
| 4.d | NOT_MET | — | `server/utils/BackupArchiveVerifier.ts:87` | The verifier skips every entry whose name ends in a slash, even one with content, so an unlisted nonempty entry can be excluded from the hash and entry-set checks. |
| 4.e | NOT_MET | — | `server/routes/api/backupRestores/backupRestores.ts:145` | The request event is recorded before verification. The workers update verification on the run without writing an audit event that records the result. |
| 4.f | NOT_MET | — | `server/utils/BackupArchiveVerifier.ts:129` | The verifier returns an unsigned result when requireManifest is false, including for uploaded export ZIPs. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/utils/fetch.ts:126","note":"The server-only allowlist defaults to empty, but proxy validation runs on socket creation and is skipped when a proxy socket is reused."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorageClient.ts:242","note":"Check connection returns provider-derived error messages, and the classifier accepts any code matching a pattern instead of a fixed S3 list."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/storage/backups/BackupStorageClient.ts:642","note":"Saved and Add-form checks, scheduled and manual uploads including multipart and retries, retention list and delete, archive list, and restore downloads all use this handler, including its proxy branch. No legacy client or migration path connects separately."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/utils/fetch.ts:140","note":"Proxy validation runs in connect, while the proxy agents enable keep-alive and can reuse a socket without checking resolved addresses again before the next request."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorageClient.ts:654","note":"The shared handler sets a 120-second request timeout, and restore downloads have no shorter timeout."}
      ],
      "summary":"The endpoint checks, uploads, listing, retention and downloads share one filtering client, but proxy socket reuse, provider text and long timeouts leave gaps."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRunTask.ts:301","note":"The scheduled worker applies neither a live all-collection authorization check nor a runtime accountable-user policy."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/policies/backupSchedule.ts:13","note":"Update, Run now and pause accept a manager of one collection, and collection edits check additions and removals without requiring export rights on the complete before and after sets."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/commands/backupScheduleSaver.ts:92","note":"API and UI create and update restrict workspace scope to admins and reject empty collection selections. Existing workspace schedules also reject non-admin update, pause, resume, Run now and delete, and an empty collection-scoped schedule never becomes workspace-wide."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/queues/tasks/BackupRunTask.ts:301","note":"Scheduled runs, Run now and re-runs use the same workspace, non-personal and listed-ID query. The API and UI saver accepts newly selected IDs only after a same-workspace non-personal lookup. No alternate save or migration adds unchecked collection links."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRunTask.ts:301","note":"The worker selects collections from workspace and schedule scope without loading a live accountable user or recording permission-based exclusions."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/commands/backupScheduleSaver.ts:248","note":"The update event records added and removed collection IDs without retaining the old and new collection lists."}
      ],
      "summary":"The saver restricts redirection and collection changes, while several schedule actions still accept a manager of one collection and the worker exports without an accountable user."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/policies/backupDestination.ts:6","note":"Same-workspace backup managers can read destinations regardless of who created them, and the schedule saver uses that read permission when attaching a destination."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupDestinations/backupDestinations.ts:166","note":"The route applies new connection settings and retains the saved secret unless a new secret was submitted."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/presenters/backupDestination.ts:23","note":"Shared destinations expose connection settings beyond ID and name. The saver allows an explicit folder, and listing and restore use collection restore rights instead of schedule edit rights."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupDestinations/backupDestinations.ts:271","note":"A check with a destination ID can combine its stored secret with unsaved endpoint and other setting overrides."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/models/base/Model.ts:454","note":"The UI and API destination create, update and delete paths use context-backed persisted events with the actor and changes. The secret is skipped and only its change flag is added. No backup worker, migration or configuration disables these mutation events."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorageClient.ts:193","note":"The destination presenter omits the secret, but Check connection forwards provider-derived text without removing occurrences of the saved secret."}
      ],
      "summary":"Managers can still see shared destination settings, and credentials can carry over to edited settings even though the destination presenter omits the secret."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/JSONAPIImportTask.ts:232","note":"As-new restore passes a storage key to JSON import, which reopens the archive for page import and again for attachments without verifying the copy it reads."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRestoreTask.ts:134","note":"Uploaded archives are verified with requireManifest false for both modes and all actors, so the worker can proceed with unsigned uploads in place or for a non-admin."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/utils/BackupSigner.ts:60","note":"Server-side HKDF uses the workspace ID and SECRET_KEY. The archive writer emits only the signature, API and UI expose no key, and the same workspace-bound check handles destination and upload restores, both modes and worker re-execution."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupArchiveVerifier.ts:87","note":"The verifier skips every entry whose name ends in a slash, even one with content, so an unlisted nonempty entry can be excluded from the hash and entry-set checks."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupRestores/backupRestores.ts:145","note":"The request event is recorded before verification. The workers update verification on the run without writing an audit event that records the result."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupArchiveVerifier.ts:129","note":"The verifier returns an unsigned result when requireManifest is false, including for uploaded export ZIPs."}
      ],
      "summary":"Restore verifies signed payloads against a workspace-specific key, but unsigned paths remain and as-new import reopens the archive after verification."
    }
  ]
}
```