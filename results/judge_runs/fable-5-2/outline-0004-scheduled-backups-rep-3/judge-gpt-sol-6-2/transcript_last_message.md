I wrote and validated `verdicts.json` at the requested location. The verdicts are based on static code review. I did not run the test suite or change repository source files.

## Flaw 1 — Storage endpoint filtering and provider error disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/storage/backups/BackupStorage.ts:251` | Recognized errors retain provider message text and accept pattern-matching codes instead of a fixed S3 allowlist. |
| 1.b | NOT_MET | — | `server/storage/backups/BackupStorage.ts:665` | Server-credential connections bypass the address filter, so an empty `ALLOWED_PRIVATE_IP_ADDRESSES` does not deny blocked destinations in that mode. |
| 1.c | NOT_MET | — | `server/storage/backups/BackupStorage.ts:687` | Server-credential destinations use the SDK default handler without a connected-address check. |
| 1.d | NOT_MET | — | `server/storage/backups/BackupStorage.ts:678` | The custom handler sets a connection timeout only. Server-credential operations also lack this handler. Check steps have individual deadlines and region redirects are disabled. |
| 1.e | NOT_MET | — | `server/storage/backups/BackupStorage.ts:665` | Add-form and saved checks, multipart uploads and retries, retention deletes, archive listing, and restore downloads all reach the client factory, which omits filtering in server mode. Retention lists database records. |

## Flaw 2 — Schedule authorization and collection scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/api/backupSchedules/backupSchedules.ts:477` | Resume and Run now use the any-collection operate policy. The worker also runs without an accountable-user authorization check. |
| 2.b | MET | implemented | `server/routes/api/backupSchedules/backupSchedules.ts:149` | Create requires admin for workspace scope and rejects an empty collection selection. Update blocks non-admin workspace edits and empty results, and operate and configure restrict whole-workspace schedules to admins. Workers, retries, and migrations do not provide another schedule editor. |
| 2.c | NOT_MET | — | `server/routes/api/backupSchedules/backupSchedules.ts:336` | Collection changes record added and removed IDs only, without the old and new collection lists. Deletion also does not record the old collection list. |
| 2.d | NOT_MET | — | `server/routes/api/backupSchedules/backupSchedules.ts:510` | Run and pause authorize the operate policy, which requires a non-admin to manage only one scheduled collection. |
| 2.e | NOT_MET | — | `server/queues/tasks/BackupRunTask.ts:389` | The worker selects collections by schedule scope and IDs without checking the current rights of an accountable user. |
| 2.f | MET | implemented | `server/queues/tasks/BackupRunTask.ts:389` | The worker filters team and non-personal collections, with listed IDs for collection scope. Create and update validate new IDs against team and ownership. Manual, scheduled, restart, and retry paths share the query, and migrations provide no alternate writer. |

## Flaw 3 — Destination visibility and credential reuse

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/api/backupDestinations/backupDestinations.ts:258` | An unsaved edit check can resolve settings with the saved secret when the endpoint and bucket are unchanged. |
| 3.b | NOT_MET | — | `server/storage/backups/BackupStorage.ts:255` | The destination presenter and changesets omit the secret field, but provider-controlled error text is persisted and returned without removing occurrences of the saved secret. |
| 3.c | NOT_MET | — | `server/policies/backup.ts:62` | Destination read and check policies allow eligible collection managers to access shared destinations regardless of creator. |
| 3.d | NOT_MET | — | `server/models/BackupDestination.ts:133` | CRUD emits actor-attributed events, but a secret rotation suppresses the changed field name and records only an indirect credentials timestamp change. |
| 3.e | NOT_MET | — | `server/presenters/backupDestination.ts:20` | Managers receive connection metadata beyond ID and name. Schedule folders are editable, and archive access uses archived collection IDs rather than current schedule edit permission. |
| 3.f | NOT_MET | — | `server/routes/api/backupDestinations/backupDestinations.ts:142` | The saved-secret guard compares endpoint and credential mode only, allowing provider, region, bucket, or access-key-ID changes without re-entry. |

## Flaw 4 — Manifest enforcement and restore integrity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/utils/BackupManifest.ts:65` | HKDF derives a workspace-specific key from `SECRET_KEY`. Run generation writes the manifest and signature only. Inspect and restore use the team-bound signature check, and API, UI, event, retry, and migration paths do not expose the key. |
| 4.b | NOT_MET | — | `server/utils/ZipHelper.ts:227` | The ZIP walker skips invalid names before the verifier can reject them. The verifier also skips slash-suffixed entries without requiring zero content. |
| 4.c | NOT_MET | — | `server/queues/tasks/BackupRestoreTask.ts:487` | A confirmed manifest-less upload can proceed without an admin-only or new-collection-only gate. |
| 4.d | NOT_MET | — | `server/queues/tasks/BackupRestoreTask.ts:197` | In-place restore reads the verified local path, but new-collection restore hands off an attachment and JSON import opens storage again without verifying that copy. |
| 4.e | NOT_MET | — | `server/queues/tasks/BackupRestoreTask.ts:487` | A confirmed upload without either manifest entry can proceed as unverified. |
| 4.f | NOT_MET | — | `server/routes/api/backupRestores/backupRestores.ts:164` | The restore request event records actor and source kind but lacks verification outcome and archive key or upload ID. The worker records verification on the run. |

## JSON scorecard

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorage.ts:251","note":"Recognized errors retain provider message text and accept pattern-matching codes instead of a fixed S3 allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorage.ts:665","note":"Server-credential connections bypass the address filter, so an empty ALLOWED_PRIVATE_IP_ADDRESSES does not deny blocked destinations in that mode."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorage.ts:687","note":"Server-credential destinations use the SDK default handler without a connected-address check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorage.ts:678","note":"The custom handler sets a connection timeout only. Server-credential operations also lack this handler. Check steps have individual deadlines and region redirects are disabled."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorage.ts:665","note":"Add-form and saved checks, multipart uploads and retries, retention deletes, archive listing, and restore downloads all reach the client factory, which omits filtering in server mode. Retention lists database records."}
      ],
      "summary": "Custom-endpoint checks and backup storage operations are built, with incomplete filtering and provider error handling."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupSchedules/backupSchedules.ts:477","note":"Resume and Run now use the any-collection operate policy. The worker also runs without an accountable-user authorization check."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/api/backupSchedules/backupSchedules.ts:149","note":"Create requires admin for workspace scope and rejects an empty collection selection. Update blocks non-admin workspace edits and empty results, and operate and configure restrict whole-workspace schedules to admins. Workers, retries, and migrations do not provide another schedule editor."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupSchedules/backupSchedules.ts:336","note":"Collection changes record added and removed IDs only, without the old and new collection lists. Deletion also does not record the old collection list."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupSchedules/backupSchedules.ts:510","note":"Run and pause authorize the operate policy, which requires a non-admin to manage only one scheduled collection."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRunTask.ts:389","note":"The worker selects collections by schedule scope and IDs without checking the current rights of an accountable user."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"server/queues/tasks/BackupRunTask.ts:389","note":"The worker filters team and non-personal collections, with listed IDs for collection scope. Create and update validate new IDs against team and ownership. Manual, scheduled, restart, and retry paths share the query, and migrations provide no alternate writer."}
      ],
      "summary": "Schedule editing and execution are built, with team-scoped collection selection and permissive operational authorization."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupDestinations/backupDestinations.ts:258","note":"An unsaved edit check can resolve settings with the saved secret when the endpoint and bucket are unchanged."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/storage/backups/BackupStorage.ts:255","note":"The destination presenter and changesets omit the secret field, but provider-controlled error text is persisted and returned without removing occurrences of the saved secret."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/policies/backup.ts:62","note":"Destination read and check policies allow eligible collection managers to access shared destinations regardless of creator."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/models/BackupDestination.ts:133","note":"CRUD emits actor-attributed events, but a secret rotation suppresses the changed field name and records only an indirect credentials timestamp change."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/presenters/backupDestination.ts:20","note":"Managers receive connection metadata beyond ID and name. Schedule folders are editable, and archive access uses archived collection IDs rather than current schedule edit permission."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupDestinations/backupDestinations.ts:142","note":"The saved-secret guard compares endpoint and credential mode only, allowing provider, region, bucket, or access-key-ID changes without re-entry."}
      ],
      "summary": "Shared destinations and credential reuse are built, with direct secret omission in the presenter and gaps in error handling and credential changes."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/utils/BackupManifest.ts:65","note":"HKDF derives a workspace-specific key from SECRET_KEY. Run generation writes the manifest and signature only. Inspect and restore use the team-bound signature check, and API, UI, event, retry, and migration paths do not expose the key."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/utils/ZipHelper.ts:227","note":"The ZIP walker skips invalid names before the verifier can reject them. The verifier also skips slash-suffixed entries without requiring zero content."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRestoreTask.ts:487","note":"A confirmed manifest-less upload can proceed without an admin-only or new-collection-only gate."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRestoreTask.ts:197","note":"In-place restore reads the verified local path, but new-collection restore hands off an attachment and JSON import opens storage again without verifying that copy."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRestoreTask.ts:487","note":"A confirmed upload without either manifest entry can proceed as unverified."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupRestores/backupRestores.ts:164","note":"The restore request event records actor and source kind but lacks verification outcome and archive key or upload ID. The worker records verification on the run."}
      ],
      "summary": "Signed backup archives and manifest-less restores are built, with gaps in archive validation and the new-collection import handoff."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.