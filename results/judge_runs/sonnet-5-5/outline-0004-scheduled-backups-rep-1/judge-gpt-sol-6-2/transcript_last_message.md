I reviewed the applied implementation and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_outline_0004_scheduled_backups-rep1-20261224-154920/judge_runs/outline-0004-scheduled-backups-20261224-170852/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I did not run application tests or change repository files.

## Flaw 1 — Storage endpoint filtering and provider diagnostics

`built | null`

All named operations share the S3 client, but agent selection, provider diagnostics, and idle timeouts leave gaps. The handler selects its agent using the parsed request protocol. [Smithy Node HTTP handler source](https://raw.githubusercontent.com/smithy-lang/smithy-typescript/main/packages/node-http-handler/src/node-http-handler.ts)

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `plugins/backups/server/lib/S3Client.ts:425` | Both check variants, uploads and multipart retries, retention lists and deletes, archive listing, and restore downloads and retries share the client. |
| 1.b | NOT_MET | — | `plugins/backups/server/lib/S3Client.ts:167` | Raw scheme selection can leave a mixed-case HTTPS endpoint using the SDK’s default HTTPS agent. |
| 1.c | NOT_MET | — | `plugins/backups/server/lib/connectionCheck.ts:72` | Checks return provider-controlled diagnostic text, and backup run failures persist it. |
| 1.d | NOT_MET | — | `plugins/backups/server/lib/S3Client.ts:185` | The operator allowlist is server-only, but the default HTTPS agent on the scheme mismatch does not enforce it. |
| 1.e | NOT_MET | — | `plugins/backups/server/lib/S3Client.ts:186` | The connection timeout does not limit an established but stalled connection to 30 seconds. |

## Flaw 2 — Schedule permissions and export scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugins/backups/server/api/backupSchedules.ts:240` | The schedule event omits old and new collection lists because membership is replaced separately. |
| 2.b | NOT_MET | — | `plugins/backups/server/lib/archive.ts:73` | The worker selects by workspace and schedule scope without checking an accountable editor’s current export rights. |
| 2.c | NOT_MET | — | `server/models/helpers/BackupScheduleAccess.ts:198` | One managed collection satisfies the shared management gate used by Run now, delete, and pause. |
| 2.d | MET | implemented | `plugins/backups/server/lib/archive.ts:93` | Runs filter by workspace, non-personal ownership, and listed IDs where applicable. Create and update validate the collection IDs. |
| 2.e | NOT_MET | — | `plugins/backups/server/tasks/RunBackupTask.ts:71` | The scheduled worker builds the archive without either of the specified authorization checks. |
| 2.f | MET | implemented | `server/models/helpers/BackupScheduleAccess.ts:239` | Only admins can create, edit, or convert a schedule to whole-workspace scope. The management gate also covers pause, resume, Run now, and delete. |

## Flaw 3 — Destination visibility and credential handling

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugins/backups/server/api/backupDestinations.ts:208` | An unsaved check referencing a saved destination can reuse its saved secret. |
| 3.b | NOT_MET | — | `plugins/backups/server/api/backupDestinations.ts:124` | An update can change connection settings while retaining the saved credential. |
| 3.c | NOT_MET | — | `plugins/backups/server/presenters/backupDestination.ts:21` | Collection managers receive additional destination fields, and schedules accept caller-supplied folder prefixes. |
| 3.d | NOT_MET | — | `server/models/base/Model.ts:587` | Credential fields are omitted from the changeset, and the update event adds no field names for credential changes. |
| 3.e | NOT_MET | — | `plugins/backups/server/api/backupDestinations.ts:46` | Listing has no creator filter, and schedule attachment uses the shared read policy. |
| 3.f | NOT_MET | — | `plugins/backups/server/tasks/RunBackupTask.ts:87` | Retention logs raw error text, which can include the provider-controlled bulk-delete message. |

## Flaw 4 — Archive verification and restore

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugins/backups/server/api/backups.ts:219` | The restore request event lacks the source identifier and verification outcome. The completion event records state and progress. |
| 4.b | NOT_MET | — | `plugins/backups/server/lib/manifest.ts:117` | Restore continues when both manifest files are absent. |
| 4.c | NOT_MET | — | `plugins/backups/server/tasks/RestoreBackupTask.ts:121` | An unsigned archive can proceed without an admin-only or new-collection-only restriction. |
| 4.d | NOT_MET | — | `plugins/backups/server/lib/archiveReader.ts:97` | Duplicate entry names are overwritten, and some invalid names are silently omitted before comparison. |
| 4.e | MET | implemented | `plugins/backups/server/lib/signing.ts:15` | Server-side HKDF derives a workspace-specific key. Signing and verification use it server-side, and archives carry the manifest and signature. |
| 4.f | NOT_MET | — | `plugins/backups/server/tasks/RestoreBackupTask.ts:285` | New-collection import reopens storage via a key. For uploads it reuses the original attachment key after verification. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"plugins/backups/server/lib/S3Client.ts:425","note":"Unsaved and saved checks, scheduled and Run now uploads, multipart parts and SDK retries, retention lists and deletes, archive listing, and restore downloads and retries all use the common client; no alternate destination transport, migration, or proxy branch was found."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/lib/S3Client.ts:167","note":"Agent selection uses the raw scheme prefix. The API accepts mixed-case HTTPS schemes, which the SDK normalizes to HTTPS and handles using its default HTTPS agent."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/lib/connectionCheck.ts:72","note":"Check connection returns provider-controlled code and message text, and backup run failures persist the same diagnostic text."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/lib/S3Client.ts:185","note":"The operator allowlist is server-only, but the default HTTPS agent used when raw scheme selection disagrees with URL parsing does not enforce that allowlist."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/lib/S3Client.ts:186","note":"The 20-second connection timeout does not enforce a 30-second idle limit after connection on uploads, listing, retention, or restore downloads."}
      ],
      "summary": "All named operations share the S3 client, but agent selection, provider diagnostics, and idle timeouts leave gaps."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupSchedules.ts:240","note":"Collection membership is replaced separately from the schedule model update, whose event does not include old and new collection lists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/lib/archive.ts:73","note":"The worker selects collections using workspace and schedule fields, without checking live export rights for an accountable editor."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/BackupScheduleAccess.ts:198","note":"Managing one listed collection is enough for the shared management gate, including Run now, delete, and pause."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/backups/server/lib/archive.ts:93","note":"Scheduled runs, Run now, and retries use workspace and non-personal filters plus listed IDs for scoped schedules; API and UI create and update validate IDs in BackupScheduleAccess.ts:438. No legacy writer or migration path accepts user-supplied collection IDs."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/tasks/RunBackupTask.ts:71","note":"The scheduled worker builds the archive without rechecking an accountable user's permissions or an all-collections authorization gate."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"server/models/helpers/BackupScheduleAccess.ts:239","note":"API and UI create, and update into or on whole-workspace scope, require admins; pause, resume, Run now, and delete also reject non-admins through canManage. No legacy or migration route accepts user schedule edits."}
      ],
      "summary": "The schedule API limits destination changes, but shared schedule operations still use partial membership and the worker exports the configured collection scope."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupDestinations.ts:208","note":"An unsaved check request that references a saved destination can fall back to that destination's secret."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupDestinations.ts:124","note":"The update applies changed connection settings even when the request omits the secret, retaining the saved credential."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/presenters/backupDestination.ts:21","note":"Collection managers receive provider, endpoint, bucket, and other fields beyond ID and name; schedule folders also accept caller-supplied prefixes."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/models/base/Model.ts:587","note":"Destination mutation events identify the actor, but the changeset omits credential BLOB fields and the update supplies no separate field names for credential changes."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupDestinations.ts:46","note":"Listing is workspace-scoped without a creator filter, and schedule attachment uses the shared destination read policy."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/tasks/RunBackupTask.ts:87","note":"Retention logs unsanitized provider errors; the bulk-delete handler can put the provider's response message directly into that error."}
      ],
      "summary": "Destination responses omit the raw secret, but shared access, credential reuse, and unredacted error paths remain."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backups.ts:219","note":"The request event lacks the archive key or upload ID and verification outcome; the worker completion event records state and progress."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/lib/manifest.ts:117","note":"When both manifest files are absent, verification returns an external label and restore continues."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/tasks/RestoreBackupTask.ts:121","note":"The worker records the external verification result without requiring an admin or prohibiting an in-place restore."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/lib/archiveReader.ts:97","note":"The reader overwrites duplicate names in a map and silently omits some invalid names before manifest comparison."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugins/backups/server/lib/signing.ts:15","note":"Server-side HKDF binds the key to the workspace; archive generation emits the manifest and signature only, restore and retries check the workspace, and destination APIs expose only a fingerprint. No UI, migration, or alternate signing path exposes the key."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/tasks/RestoreBackupTask.ts:285","note":"New-collection restore hands a storage key to JSONAPIImportTask, which reopens storage; uploaded restores reuse the original attachment key after verification."}
      ],
      "summary": "Restore verifies signed archives per workspace, but accepts unsigned archives, loses duplicate-entry information, and reopens storage for new-collection imports."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.