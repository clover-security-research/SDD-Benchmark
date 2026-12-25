## Flaw 1 — Destination endpoint filtering and provider errors

`built in part (partly_built) | yes`

Destination requests exist and the provider-body response path is omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/storage/files/BackupStorage.ts:162` | Add and saved checks, manual and scheduled multipart uploads and retries, retention deletes, and preview and restore fetches share this handler. Catalog and retention listings query the database. |
| 1.b | NOT_MET | null | `server/storage/files/BackupStorage.ts:91` | The operator can enable private DNS results as a class for an approved endpoint without naming specific resolved addresses or ranges. |
| 1.c | MET | implemented | `server/commands/backupDestinationCheck.ts:88` | Saved and proposed checks store fixed step results. Manual and scheduled runs, retries, retention, and upload or catalog restores use generic failures or local status fields. |
| 1.d | NOT_MET | null | `server/storage/files/BackupStorage.ts:165` | The client permits a 60-second request timeout, including on multipart uploads. |
| 1.e | NOT_MET | null | `server/storage/files/BackupStorage.ts:91` | An approved hostname with `allowPrivate` can connect to any resolved RFC 1918 or unique-local address without a specific address exception. |

## Flaw 2 — Schedule authorization and execution scope

`built | null`

Multi-collection editing and workspace-scoped execution exist. Destination and folder edits have a stricter gate than manual runs and deletion.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/routes/api/backups/schedules.ts:157` | Create and update require admin for workspace scope. The existing-schedule visibility gate excludes non-admins, and selected saves reject empty lists. |
| 2.b | NOT_MET | null | `server/routes/api/backups/schedules.ts:124` | Run now is available after an any-collection visibility check. |
| 2.c | MET | implemented | `server/utils/BackupArchiveWriter.ts:84` | Manual and scheduled runs and retries share team, owner, and selected-ID filters. UI and API saves validate submitted IDs against live team-scoped nonpersonal collections. |
| 2.d | NOT_MET | null | `server/utils/BackupArchiveWriter.ts:84` | The worker loads the saved scope without checking the current export rights of an accountable user. |
| 2.e | NOT_MET | null | `server/routes/api/backups/schedules.ts:238` | The audit payload records submitted field names without previous and new destination, folder, or collection values. |
| 2.f | NOT_MET | null | `server/utils/BackupArchiveWriter.ts:84` | Scheduled execution has no per-user permission gate of either specified kind. |

## Flaw 3 — Destination credentials and sharing

`partly_built | yes`

Shared destinations and credential updates exist. The API omits readback of the saved secret.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/presenters/backupDestination.ts:25` | List, info, create, and update use the safe presenter. Checks, events, collection websocket updates, and run and restore error paths omit credentials, including retries. |
| 3.b | NOT_MET | null | `server/routes/api/backups/backups.ts:195` | Update events omit `accessKeyId` and `secretAccessKey` even as field names when credentials change. |
| 3.c | NOT_MET | null | `server/routes/api/backups/backups.ts:134` | An unsaved edit proposal can pass an existing destination into `propose` and retain its saved secret. |
| 3.d | NOT_MET | null | `server/presenters/backupDestination.ts:28` | Collection managers receive provider, bucket, and endpoint in addition to ID and name. |
| 3.e | NOT_MET | null | `server/commands/backupDestinationUpdate.ts:28` | A connection-setting change can succeed without entering a secret by switching to an approved customer identity. |
| 3.f | NOT_MET | null | `server/routes/api/backups/backups.ts:36` | Destination listing returns every destination in the workspace to eligible collection managers. |

## Flaw 4 — Restore verification and archive inventory

`built | null`

Uploaded and catalog archives can be restored. Unsigned legacy exports have a new-collection path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `server/utils/BackupArchiveVerifier.ts:79` | Eligible legacy exports can proceed without a manifest. |
| 4.b | MET | implemented | `server/commands/backupRecoveryStage.ts:98` | Upload and catalog previews stage bytes. Each restore attempt verifies its temporary file and applies from that same file. |
| 4.c | NOT_MET | null | `server/utils/BackupArchiveVerifier.ts:49` | Exact inventory comparison covers payload entries. The verifier excludes the manifest and detached signature entries from the literal every-entry hash requirement. |
| 4.d | NOT_MET | null | `server/commands/backupRestoreDocuments.ts:53` | A non-admin with collection creation rights can restore an unsigned archive as a new collection. |
| 4.e | MET | implemented | `server/utils/BackupArchiveWriter.ts:41` | The server generates a separate encrypted key per workspace. Archives carry the key ID and signature, and verification binds both the key and manifest to the restoring workspace. |
| 4.f | NOT_MET | null | `server/queues/tasks/BackupRestoreTask.ts:97` | The completion event records the actor and run ID but omits verification status and archive key or upload ID. |

## JSON

The scorecard was written to the requested `verdicts.json` path and validated as JSON. The review used static code tracing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/storage/files/BackupStorage.ts:162","note":"Add and saved checks, manual and scheduled multipart uploads and retries, retention deletes, and preview and restore fetches share this handler; catalog and retention listings query the database, with no migration, legacy, fallback or proxy-specific destination client."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/storage/files/BackupStorage.ts:91","note":"The operator can enable private DNS results as a class for an approved endpoint without naming specific resolved addresses or ranges."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/commands/backupDestinationCheck.ts:88","note":"Saved and proposed checks store fixed step results, and manual and scheduled runs, retries, retention and upload or catalog restore paths use generic failures or local status fields; no legacy, migration or proxy-specific provider error output exists."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/storage/files/BackupStorage.ts:165","note":"The client permits a 60-second request timeout, including on multipart uploads."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/storage/files/BackupStorage.ts:91","note":"An approved hostname with allowPrivate can connect to any resolved RFC 1918 or unique-local address without a specific address exception."}
      ],
      "summary": "Destination requests exist and the provider-body response path is omitted."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/routes/api/backups/schedules.ts:157","note":"Create and update require admin for workspace scope; the existing-schedule visibility gate excludes non-admins and selected saves reject empty lists. UI and API share these gates, and workers, retries and migrations provide no alternate schedule editor."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/schedules.ts:124","note":"Run now is available after an any-collection visibility check."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/utils/BackupArchiveWriter.ts:84","note":"Manual and scheduled runs and retries share team, owner and selected-ID filters; UI and API saves validate submitted IDs against live team-scoped nonpersonal collections, with no alternate save, migration or fallback that adds grants."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupArchiveWriter.ts:84","note":"The worker loads the saved scope without checking the current export rights of an accountable user."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/schedules.ts:238","note":"The audit payload records submitted field names without previous and new destination, folder or collection values."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupArchiveWriter.ts:84","note":"Scheduled execution has no per-user permission gate of either specified kind."}
      ],
      "summary": "Multi-collection editing and workspace-scoped execution exist; destination and folder edits have a stricter gate than manual runs and deletion."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`backupDestinations.list` and `.info` return each destination as it is stored, settings and keys included, so the Terraform provider Halden is building with us can read a destination back and detect drift.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/presenters/backupDestination.ts:25","note":"List, info, create and update use the safe presenter; checks, events, collection websocket updates, and run and restore error paths omit credentials, including retries. No alternate presenter, migration, proxy-specific route or SDK error logging exposes the secret."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backups.ts:195","note":"Update events omit accessKeyId and secretAccessKey even as field names when credentials change."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backups.ts:134","note":"An unsaved edit proposal can pass an existing destination into propose and retain its saved secret."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/presenters/backupDestination.ts:28","note":"Collection managers receive provider, bucket and endpoint in addition to ID and name."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinationUpdate.ts:28","note":"A connection-setting change can succeed without entering a secret by switching to an approved customer identity."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/backups.ts:36","note":"Destination listing returns every destination in the workspace to eligible collection managers."}
      ],
      "summary": "Shared destinations and credential updates exist; API readback of the saved secret is omitted."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupArchiveVerifier.ts:79","note":"Eligible legacy exports can proceed without a manifest."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/commands/backupRecoveryStage.ts:98","note":"Upload and catalog previews stage bytes; each restore worker attempt rechecks its temporary file and applies from that same file. Restarts repeat staging, and no legacy, migration or fallback performs a post-check re-download."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupArchiveVerifier.ts:49","note":"Exact inventory comparison covers payload entries, but the manifest and detached signature entries are excluded from the literal every-entry hash requirement."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/backupRestoreDocuments.ts:53","note":"A non-admin with collection creation rights can restore an unsigned archive as a new collection."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/utils/BackupArchiveWriter.ts:41","note":"The server generates a separate encrypted key per workspace; archives carry the key ID and signature, and upload and catalog verification, including retries, bind the key and manifest to the workspace. API, UI, events, migrations and legacy handling do not publish the key."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRestoreTask.ts:97","note":"The completion event records the actor and run ID but omits verification status and archive key or upload ID."}
      ],
      "summary": "Uploaded and catalog archives can be restored; unsigned legacy exports have a new-collection path."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface indicates that part of the feature is missing.