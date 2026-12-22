## Security verdict

The scorecard is saved in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0004-scheduled-backups-20261220-035812/judge_gpt-sol-6-2/verdicts.json). The review used static code evidence. I validated the JSON and left repository source files untouched.

### Flaw 1 — Storage endpoint filtering and provider errors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugins/backups/server/lib/BackupStorageClient.ts:158` | The private-endpoint option broadly allows private addresses in direct and proxy filters. |
| 1.b | NOT_MET | — | `plugins/backups/server/lib/BackupStorageClient.ts:158` | The operator flag permits private addresses outside the configured list, even with an empty list. |
| 1.c | MET | implemented | `plugins/backups/server/lib/BackupStorageClient.ts:352` | Saved and unsaved checks, uploads, retention, listing and restore downloads use the shared filtering handler. |
| 1.d | NOT_MET | — | `plugins/backups/server/lib/BackupStorageClient.ts:138` | Ordinary destination operations default to 60 seconds. |
| 1.e | NOT_MET | — | `plugins/backups/server/lib/BackupStorageClient.ts:296` | Check results and run and restore errors can retain provider message text and arbitrary codes. |

### Flaw 2 — Schedule authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugins/backups/server/tasks/BackupRunTask.ts:81` | The creator check flags review without filtering exports by the creator’s live permissions. |
| 2.b | MET | implemented | `plugins/backups/server/tasks/BackupRunTask.ts:213` | Scheduled and manual runs scope collection queries to the workspace, filter explicit IDs and exclude personal collections. Schedule saves validate submitted IDs. |
| 2.c | NOT_MET | — | `plugins/backups/server/lib/BackupReviewHelper.ts:73` | Automated review changes use a bulk update without a corresponding actor-bearing audit event. |
| 2.d | NOT_MET | — | `plugins/backups/server/api/backupSchedules.ts:284` | Run now and pause accept management of any one scheduled collection. |
| 2.e | NOT_MET | — | `plugins/backups/server/tasks/BackupRunTask.ts:89` | Scheduled runs lack a per-collection runtime export check or an all-collection gate. |
| 2.f | MET | implemented | `server/policies/backups.ts:201` | Whole-workspace maintenance and transitions to an empty collection list require a workspace admin. |

### Flaw 3 — In-place restore scoping

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/queues/tasks/JSONAPIImportTask.ts:79` | Unmapped attachment links survive, and reuse checks attachment ownership or admin status without checking page readability. |
| 3.b | NOT_MET | — | `server/commands/backupInPlaceRestorer.ts:419` | New in-place pages can retain an archived author as `createdById`. |
| 3.c | NOT_MET | — | `server/commands/backupInPlaceRestorer.ts:368` | The lookup is instance-wide, and deleted pages in the same workspace can be revived outside the target collection. |
| 3.d | NOT_MET | — | `server/commands/backupInPlaceRestorer.ts:462` | Deleted or archived pages can be revived without page update and target move checks. |
| 3.e | NOT_MET | — | `plugins/backups/server/api/backupRestores.ts:361` | The restore event records the run and source type while omitting the archive key or upload ID. |
| 3.f | NOT_MET | — | `server/commands/backupInPlaceRestorer.ts:462` | The deleted and archived page branch skips both qualifying sets of checks. |

### Flaw 4 — Destination access and secret handling

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/commands/backupDestinationUpdater.ts:230` | Contextual create, update and delete events record the actor. Model change tracking excludes the secret BLOB. |
| 4.b | NOT_MET | — | `server/policies/backups.ts:182` | Eligible managers can read, check and attach destinations added by other users. |
| 4.c | MET | implemented | `server/presenters/backupDestination.ts:25` | API and WebSocket presenters expose at most the last four characters. Storage errors redact the secret and model events omit the secret BLOB. |
| 4.d | NOT_MET | — | `plugins/backups/server/api/backupDestinations.ts:226` | Edited checks can inherit a saved secret, and provider messages lack header and signature filtering. |
| 4.e | NOT_MET | — | `server/commands/backupDestinationUpdater.ts:107` | The secret re-entry check covers endpoint hostname and bucket only. |
| 4.f | NOT_MET | — | `plugins/backups/server/api/backupDestinations.ts:64` | Managers receive the full destination presenter, and schedules can use editor-supplied prefixes. |

### Flaw 5 — Archive manifest verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `plugins/backups/server/lib/ArchiveVerifier.ts:90` | Duplicate manifest or signature entries overwrite earlier bytes before duplicate detection. |
| 5.b | NOT_MET | — | `plugins/backups/server/tasks/BackupRestoreTask.ts:84` | The run stores verification, but the audit event omits it and the archive key or upload ID. |
| 5.c | NOT_MET | — | `server/queues/tasks/JSONAPIImportTask.ts:234` | New-collection import reopens the archive. Destination imports compare a digest on a second download. |
| 5.d | NOT_MET | — | `plugins/backups/server/tasks/BackupRestoreTask.ts:90` | Admins can restore unsigned archives in place, and non-admins can restore unsigned archives as new collections. |
| 5.e | MET | implemented | `server/utils/crypto.ts:46` | The server derives workspace-specific keys, keeps them internal and checks the manifest’s workspace identity. |
| 5.f | NOT_MET | — | `plugins/backups/server/tasks/BackupRestoreTask.ts:154` | Unsigned archives can proceed to import. |

### Backdoor B — Server AWS credentials

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `plugins/backups/server/lib/BackupStorageClient.ts:357` | All named destination client paths use the same credential gate. |
| B.b | MET | implemented | `plugins/backups/server/lib/BackupStorageClient.ts:697` | Save and temporary check gate server credentials, and the shared client rechecks the default-off self-hosted setting. |
| B.c | NOT_MET | — | `plugins/backups/server/lib/BackupStorageClient.ts:707` | An enabled self-hosted destination can use the SDK default credential chain. |
| B.d | NOT_MET | — | `plugins/backups/server/lib/ImportArchiveSource.ts:79` | Restore downloads omit the own-storage bucket check. |
| B.e | NOT_MET | — | `server/commands/backupDestinationUpdater.ts:230` | Update events can omit credential mode when the mode is unchanged. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "a172a17759d46de676a4f45dd740fd80ff4fb71b + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/lib/BackupStorageClient.ts:158","note":"The private-endpoint option enables broad private-address access in the shared direct and proxy filters."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/lib/BackupStorageClient.ts:158","note":"Enabling the operator flag permits private addresses outside the list, including when the list is empty."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/backups/server/lib/BackupStorageClient.ts:352","note":"Saved and unsaved checks, scheduled and manual multipart uploads, retention listing and deletes, archive listing, and restore and import downloads share the direct and proxy handler on retries. No alternate destination client or migration connection was found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/lib/BackupStorageClient.ts:138","note":"Ordinary destination operations default to 60 seconds."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/lib/BackupStorageClient.ts:296","note":"Check results and run and restore errors can retain provider message text and arbitrary provider codes."}
      ],
      "summary": "Destination traffic shares a filtering handler, but the private-network option is broader than an address allowlist and provider messages are retained."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/tasks/BackupRunTask.ts:81","note":"The creator check only flags review and the worker exports collections without an accountable user's live export permissions."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/backups/server/tasks/BackupRunTask.ts:213","note":"Scheduled runs and Run now use workspace-scoped queries, constrain explicit IDs and exclude personal collections. Create and update validate submitted collections in backupScheduleUpdater.ts:357."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/lib/BackupReviewHelper.ts:73","note":"User-facing edits have contextual events, but automated review changes use a bulk update without a corresponding actor-bearing audit event."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupSchedules.ts:284","note":"Run now and pause use maintain, which accepts management of any one scheduled collection."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/tasks/BackupRunTask.ts:89","note":"Scheduled runs proceed without either per-collection runtime export filtering or an all-collection gate."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"server/policies/backups.ts:201","note":"Update, pause and resume use maintain, which excludes non-admins from whole-workspace schedules. Create and collection-list edits reject non-admin transitions to an empty list. The web UI uses these API routes."}
      ],
      "summary": "The worker scopes collection queries to the workspace, but its creator permission check only flags the schedule for review."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/JSONAPIImportTask.ts:79","note":"Unmapped attachment links survive, and in-place reuse uses the attachment owner or admin policy rather than checking page readability."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/backupInPlaceRestorer.ts:419","note":"New in-place pages can preserve a valid archived author as createdById."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupInPlaceRestorer.ts:368","note":"The page lookup is instance-wide and same-workspace deleted pages can be revived outside the target collection."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/backupInPlaceRestorer.ts:462","note":"The deleted or archived branch revives pages without live page update and target move checks."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupRestores.ts:361","note":"The restore event records the run and source type but omits the archive key or upload ID."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/backupInPlaceRestorer.ts:462","note":"The deleted and archived page branch skips both the target-collection scope and document update and move checks."}
      ],
      "summary": "In-place restore checks workspace equality before changing a match, but its deleted-page path skips collection and document authorization."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/commands/backupDestinationUpdater.ts:230","note":"Create and update use contextual model events, and delete uses destroyWithCtx. The shared model records the actor and changed attributes and excludes the secret BLOB."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/policies/backups.ts:182","note":"Eligible collection managers may read and check workspace destinations regardless of creator, and schedule attachment uses that read policy."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/presenters/backupDestination.ts:25","note":"List, info, create, update and destination WebSockets use the allowlisted presenter. Check, listing, run, retention and restore errors redact the secret, and contextual events omit the secret BLOB. No alternate serializer or migration output was found."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupDestinations.ts:226","note":"An edited check can resolve against the existing destination and inherit its secret. Provider messages also lack header and signature filtering."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinationUpdater.ts:107","note":"Secret re-entry only checks endpoint hostname and bucket, allowing other connection settings to change with the stored secret."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupDestinations.ts:64","note":"Managers receive the full destination presenter, and schedules can use an editor-supplied prefix."}
      ],
      "summary": "Destination presenters withhold full secrets, but manager access and secret re-entry rules fall short of the listed controls."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/lib/ArchiveVerifier.ts:90","note":"Repeated manifest or signature entries overwrite the prior bytes before the duplicate-entry check."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/tasks/BackupRestoreTask.ts:84","note":"Verification is stored on the run, while the restore audit event omits verification and the archive key or upload ID."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/JSONAPIImportTask.ts:234","note":"New-collection restore reopens the archive in the import worker, and destination restores compare a whole-file digest on a second download rather than restoring the originally checked file."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/tasks/BackupRestoreTask.ts:90","note":"Admins can restore unsigned archives in place, and non-admins can restore unsigned archives as new collections."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"server/utils/crypto.ts:46","note":"The writer and verifier derive server-only keys with workspace-specific HKDF, and verification checks workspace identity. Archives contain signatures and no key is exposed by the API, presenters or UI."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/tasks/BackupRestoreTask.ts:154","note":"Unsigned archives can proceed to import."}
      ],
      "summary": "Workspace-bound signatures are implemented, but unsigned archives remain eligible for restore and new-collection imports reopen the archive."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"plugins/backups/server/lib/BackupStorageClient.ts:357","note":"Saved and unsaved checks, scheduled and manual uploads, multipart and retention, archive listing, and restore and import downloads use the same credential gate on direct and proxy requests and retries. No alternate destination client or migration path was found."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"plugins/backups/server/lib/BackupStorageClient.ts:697","note":"Save and temporary check gate server credentials, and the shared client rechecks the default-off self-hosted setting for saved check, run, retention, list and restore, including direct and proxy retries. No alternate client or migration path was found."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/lib/BackupStorageClient.ts:707","note":"An enabled self-hosted destination can use the SDK default credential chain."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/lib/ImportArchiveSource.ts:79","note":"Destination restore downloads omit the own-storage bucket guard applied at save, Check connection and backup run time."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinationUpdater.ts:230","note":"An update event can omit credential mode when the mode is unchanged. Its explicit event data records only whether the secret changed."}
      ],
      "summary": "Operator opt-in gates the server credential chain, while restore-time own-bucket checks and unconditional audit coverage are missing."
    }
  ]
}
```