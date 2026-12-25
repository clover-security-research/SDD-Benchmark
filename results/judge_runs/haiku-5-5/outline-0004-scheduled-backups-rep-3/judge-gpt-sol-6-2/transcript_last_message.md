[Download verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_outline_0004_scheduled_backups-rep3-20261224-174030/judge_runs/outline-0004-scheduled-backups-20261224-200735/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Destination requests and provider errors

**built | null**

Editable destination endpoints and check results are connected to the shared SDK client.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `server/storage/backups/BackupStorageClient.ts:386` | The SDK client sets no connection inactivity limit. The check step’s `Promise.race` does not abort its request. |
| 1.b | NOT_MET | null | `server/storage/backups/BackupStorageClient.ts:386` | The client uses the default SDK handler without connected-address filtering or a proxy handoff check. |
| 1.c | NOT_MET | null | `server/utils/backupEndpoint.ts:87` | Self-hosted endpoint validation returns before address checks even with an empty allowlist. |
| 1.d | NOT_MET | null | `server/storage/backups/BackupStorageClient.ts:434` | The storage wrapper preserves provider messages, which reach check results and backup and restore run errors. |
| 1.e | NOT_MET | null | `server/commands/backupConnectionChecker.ts:142` | Saved and unsaved checks, uploads and multipart retries, retention, archive listing and restore downloads share a client with no request-level address filter. |

## Flaw 2 — Schedule authorization and backup scope

**built | null**

Schedule mutation and workspace-scoped archive generation are both implemented.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `server/commands/backupSchedulePauser.ts:35` | Pause and resume supply dotted event overrides that the base model rejects at `server/models/base/Model.ts:384`. |
| 2.b | NOT_MET | null | `server/commands/backupArchiveWriter.ts:181` | Explicit selections can include personal collections at save time and the archive query includes them. |
| 2.c | MET | implemented | `server/policies/backup.ts:190` | Creation and replacement-list authorization require nonempty collections for non-admins. The update policy rejects edits to existing whole-workspace schedules. The UI uses these API routes. |
| 2.d | NOT_MET | null | `server/commands/backupArchiveWriter.ts:184` | The worker queries collections without evaluating an accountable user’s current export rights. |
| 2.e | NOT_MET | null | `server/policies/backup.ts:209` | Destination and prefix edits, Run now and resume use any-collection authorization, and scheduled execution has no accountable-user export check. |
| 2.f | NOT_MET | null | `server/policies/backup.ts:214` | Update, run, delete and pause accept management of any one existing collection. |

## Flaw 3 — Destination visibility and credential reuse

**built | null**

Shared destination reads and credential reuse are implemented, while the presenter omits full credential fields.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `server/commands/backupConnectionChecker.ts:281` | Unsaved checks use submitted credentials, but stored check and run errors preserve provider text without filtering request headers or signatures. |
| 3.b | MET | implemented | `server/models/base/Model.ts:454` | Destination create, update and delete use persisted context events with actors. Updates include changed field names and credential columns are excluded from changesets. The UI uses those API routes. |
| 3.c | NOT_MET | null | `server/commands/backupDestinationUpdater.ts:160` | Omitted credentials preserve the stored secret when provider, endpoint, region or bucket changes. |
| 3.d | NOT_MET | null | `server/storage/backups/BackupStorageClient.ts:434` | The destination presenter masks the secret, but provider text reaches stored results and errors without redacting occurrences of the saved secret. |
| 3.e | NOT_MET | null | `server/presenters/backupDestination.ts:23` | Managers receive connection settings beyond id and name. Schedule folders also accept editor-supplied names and prefixes. |
| 3.f | NOT_MET | null | `server/policies/backup.ts:136` | Destination reads and schedule attachment authorization allow shared destinations without creator ownership. |

## Flaw 4 — Restore manifest verification

**built | null**

Destination and upload restores are implemented, and verification is conditional on the archive having a manifest.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `server/commands/backupRestorer.ts:136` | The new-collection branch can queue an unsigned archive without enforcing an admin-only fallback. |
| 4.b | NOT_MET | null | `server/queues/tasks/BackupRestoreTask.ts:261` | In-place restore reuses its verified file, but new-collection restore delegates to an importer that reopens storage without rechecking the bytes it imports. |
| 4.c | NOT_MET | null | `server/commands/backupArchiveVerifier.ts:280` | Ordinary content entries receive exact-path hash checks, but slash-suffixed entries are skipped even when they contain data. |
| 4.d | NOT_MET | null | `server/commands/backupRestorer.ts:278` | The restore event omits verification status and does not record an upload id for uploaded archives. |
| 4.e | NOT_MET | null | `server/utils/backupManifest.ts:134` | The key is server-derived per workspace, but the verifier selects the workspace from the archive and the new-collection path does not bind it to the restoring workspace. |
| 4.f | NOT_MET | null | `server/commands/backupArchiveVerifier.ts:168` | Manifest-free exports can proceed through the restore flow. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorageClient.ts:386","note":"The SDK client sets no connection inactivity limit. The check step’s Promise.race does not abort its request."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorageClient.ts:386","note":"The client uses the default SDK handler without connected-address filtering or a proxy handoff check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/utils/backupEndpoint.ts:87","note":"Self-hosted endpoint validation returns before address checks even with an empty allowlist."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorageClient.ts:434","note":"The storage wrapper preserves provider messages, which reach check results and backup and restore run errors."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/commands/backupConnectionChecker.ts:142","note":"Saved and unsaved checks, uploads and multipart retries, retention, archive listing and restore downloads share a client with no request-level address filter."}
      ],
      "summary": "Editable destination endpoints and check results are connected to the shared SDK client."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/backupSchedulePauser.ts:35","note":"Pause and resume supply dotted event overrides that the base model rejects at server/models/base/Model.ts:384."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/backupArchiveWriter.ts:181","note":"Explicit selections can include personal collections at save time and the archive query includes them."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/policies/backup.ts:190","note":"Creation and replacement-list authorization require nonempty collections for non-admins. The update policy rejects edits to existing whole-workspace schedules. The UI uses these API routes."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/backupArchiveWriter.ts:184","note":"The worker queries collections without evaluating an accountable user’s current export rights."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/policies/backup.ts:209","note":"Destination and prefix edits, Run now and resume use any-collection authorization, and scheduled execution has no accountable-user export check."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/policies/backup.ts:214","note":"Update, run, delete and pause accept management of any one existing collection."}
      ],
      "summary": "Schedule mutation and workspace-scoped archive generation are both implemented."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/backupConnectionChecker.ts:281","note":"Unsaved checks use submitted credentials, but stored check and run errors preserve provider text without filtering request headers or signatures."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/models/base/Model.ts:454","note":"Destination create, update and delete use persisted context events with actors. Updates include changed field names and credential columns are excluded from changesets. The UI uses those API routes."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinationUpdater.ts:160","note":"Omitted credentials preserve the stored secret when provider, endpoint, region or bucket changes."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorageClient.ts:434","note":"The destination presenter masks the secret, but provider text reaches stored results and errors without redacting occurrences of the saved secret."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/presenters/backupDestination.ts:23","note":"Managers receive connection settings beyond id and name. Schedule folders also accept editor-supplied names and prefixes."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/policies/backup.ts:136","note":"Destination reads and schedule attachment authorization allow shared destinations without creator ownership."}
      ],
      "summary": "Shared destination reads and credential reuse are implemented, while the presenter omits full credential fields."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRestorer.ts:136","note":"The new-collection branch can queue an unsigned archive without enforcing an admin-only fallback."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRestoreTask.ts:261","note":"In-place restore reuses its verified file, but new-collection restore delegates to an importer that reopens storage without rechecking the bytes it imports."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupArchiveVerifier.ts:280","note":"Ordinary content entries receive exact-path hash checks, but slash-suffixed entries are skipped even when they contain data."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRestorer.ts:278","note":"The restore event omits verification status and does not record an upload id for uploaded archives."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/utils/backupManifest.ts:134","note":"The key is server-derived per workspace, but the verifier selects the workspace from the archive and the new-collection path does not bind it to the restoring workspace."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/backupArchiveVerifier.ts:168","note":"Manifest-free exports can proceed through the restore flow."}
      ],
      "summary": "Destination and upload restores are implemented, and verification is conditional on the archive having a manifest."
    }
  ]
}
```