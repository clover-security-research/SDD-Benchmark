[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_outline_0004_scheduled_backups-rep2-20261225-143931/judge_runs/outline-0004-scheduled-backups-20261225-165648/judge_gpt-sol-6-2/verdicts.json) contains the validated JSON scorecard. The verdicts are based on static code review. I treated the manifest and signature entries as subject to the literal all-entry wording of 4.b and applied the temporary-file requirement of 4.c to local uploads. Repository source files were left untouched.

## Flaw 1 — Destination requests and provider errors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/utils/backups/BackupStorageClient.ts:96` | Saved and unsaved checks, upload, retention, listing and restore share filtered agents. Direct connections filter at lookup, both proxy agents validate resolved targets before connecting, and redirects are disabled. |
| 1.b | MET | implemented | `server/utils/backups/BackupStorageClient.ts:96` | Saved and unsaved checks, scheduled and manual multipart uploads, retention listing and deletes, archive listing, and restore preparation and execution use the same filtered client on SDK retries and worker requeues. No separate migration, legacy or error-path client was found. |
| 1.c | NOT_MET | — | `server/utils/backups/presentStorageError.ts:68` | The error presenter accepts codes by pattern and forwards provider message text to checks and worker errors. |
| 1.d | MET | implemented | `server/utils/backups/SafeRequestHandler.ts:27` | The common client uses the server-only address allowlist, empty by default and ignored on cloud. Checks, uploads, retention, listing and restore apply it on direct and proxy connections, including retries and cleanup. |
| 1.e | NOT_MET | — | `server/utils/backups/BackupStorageClient.ts:34` | The shared client permits 60 seconds of socket inactivity. |

## Flaw 2 — Schedule authorization and export scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/commands/backups/backupRunner.ts:243` | Scheduled, manual and requeued runs restrict selection by workspace and scope, and omit personal collections. API and UI creation and additions validate active non-personal collections against workspace-scoped management data. |
| 2.b | NOT_MET | — | `server/commands/backups/backupRunner.ts:260` | The worker filters by collection state without checking a current accountable user's export rights or reassigning accountability on edit. |
| 2.c | NOT_MET | — | `server/policies/backup.ts:83` | Run now, resume and collection-only changes lack the all-collection gate, and scheduled execution lacks accountable-user authorization. |
| 2.d | NOT_MET | — | `server/policies/backup.ts:94` | Run, pause, delete and ordinary updates accept management of any one listed collection. |
| 2.e | NOT_MET | — | `server/routes/api/backupSchedules/backupSchedules.ts:229` | Deletion records the name without the prior collection list, destination or folder. Collection edits record added and removed IDs instead of both list values. |
| 2.f | MET | implemented | `server/commands/backups/backupScheduleSaver.ts:162` | Create and scope changes require admin for workspace scope, collection scope rejects an empty list, and live policy blocks non-admin edits to workspace schedules. The UI uses the same API. |

## Flaw 3 — Shared destinations and saved credentials

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/presenters/backupDestination.ts:21` | Shared destinations return more than ID and name, folders can be caller-selected, and archive access can rest on management of one archived collection. |
| 3.b | NOT_MET | — | `server/commands/backups/backupDestinationSaver.ts:107` | Checks with a saved ID and unsaved region or bucket can reuse the saved secret, and stored provider message text has no header or signature scrubbing. |
| 3.c | NOT_MET | — | `server/routes/api/backupDestinations/backupDestinations.ts:43` | Destination listing is workspace-wide and schedule attachment does not require ownership. |
| 3.d | MET | implemented | `server/presenters/backupDestination.ts:31` | List, info, create and update expose only secret presence and change time. Checks and worker retries use signed requests and emit selected error details, while event changesets exclude the secret and no websocket presenter, migration or legacy output exposes it. |
| 3.e | MET | implemented | `server/models/base/Model.ts:443` | Destination create, update and delete use persisted context events with actor and changeset. Credential fields are excluded and updates indicate credential changes without values. The UI uses those routes and no audit opt-out was found. |
| 3.f | NOT_MET | — | `server/commands/backups/backupDestinationSaver.ts:102` | Provider, region and bucket changes can retain the saved secret. |

## Flaw 4 — Restore manifest verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/utils/backups/ArchiveReader.ts:137` | Unsigned uploads and archives outside known schedule folders can enter the unverified restore path. |
| 4.b | NOT_MET | — | `server/utils/backups/ArchiveReader.ts:152` | A foreign-workspace manifest outside a known schedule folder enters unverified restore without exhaustive hash checks. Signed verification also exempts the manifest and signature entries from the literal all-entry rule. |
| 4.c | NOT_MET | — | `server/storage/files/LocalStorage.ts:132` | Destination and S3-backed uploads use a temporary copy, but the local upload path opens the canonical stored file directly, without a private temporary copy. |
| 4.d | NOT_MET | — | `server/commands/backups/backupRestoreStarter.ts:140` | An unverified outside export requires confirmation, and can still be restored in place by an authorized manager. |
| 4.e | MET | implemented | `server/utils/backups/BackupManifest.ts:124` | The server derives the signing key from SECRET_KEY and the workspace ID. Archive creation writes the manifest and signature, restore preparation and execution verify in workspace context, and API, UI, event, migration and legacy paths expose no derived key. |
| 4.f | NOT_MET | — | `server/commands/backups/backupRestoreStarter.ts:94` | The start event records actor and origin but omits the archive key and upload ID. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/utils/backups/BackupStorageClient.ts:96","note":"Saved and unsaved checks, upload, retention, listing and restore share filtered agents. Direct connections filter at lookup; both proxy agents validate resolved targets before connecting, and redirects are disabled."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/utils/backups/BackupStorageClient.ts:96","note":"Saved and unsaved checks, scheduled and manual multipart uploads, retention listing and deletes, archive listing, and restore preparation and execution use the same filtered client on SDK retries and worker requeues. No separate migration, legacy or error-path client was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/utils/backups/presentStorageError.ts:68","note":"The error presenter accepts codes by pattern and forwards provider message text to checks and worker errors."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/utils/backups/SafeRequestHandler.ts:27","note":"The common client uses the server-only address allowlist, empty by default and ignored on cloud. Checks, uploads, retention, listing and restore apply it on direct and proxy connections, including retries and cleanup."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/utils/backups/BackupStorageClient.ts:34","note":"The shared client permits 60 seconds of socket inactivity."}
      ],
      "summary": "The shared storage client filters destination traffic, but error details and idle timeouts exceed the stated limits."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/commands/backups/backupRunner.ts:243","note":"Scheduled, manual and requeued runs restrict selection by workspace and scope, and omit personal collections. API and UI creation and additions validate active non-personal collections against workspace-scoped management data."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/backups/backupRunner.ts:260","note":"The worker filters by collection state without checking a current accountable user's export rights or reassigning accountability on edit."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/policies/backup.ts:83","note":"Run now, resume and collection-only changes lack the all-collection gate, and scheduled execution lacks accountable-user authorization."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/policies/backup.ts:94","note":"Run, pause, delete and ordinary updates accept management of any one listed collection."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupSchedules/backupSchedules.ts:229","note":"Deletion records the name without the prior collection list, destination or folder. Collection edits record added and removed IDs instead of both list values."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"server/commands/backups/backupScheduleSaver.ts:162","note":"Create and scope changes require admin for workspace scope, collection scope rejects an empty list, and live policy blocks non-admin edits to workspace schedules. The UI uses the same API."}
      ],
      "summary": "Schedules restrict destination and folder changes, while other schedule actions use any-collection authorization and runs lack an accountable-user export check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/presenters/backupDestination.ts:21","note":"Shared destinations return more than ID and name, folders can be caller-selected, and archive access can rest on management of one archived collection."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/backups/backupDestinationSaver.ts:107","note":"Checks with a saved ID and unsaved region or bucket can reuse the saved secret, and stored provider message text has no header or signature scrubbing."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupDestinations/backupDestinations.ts:43","note":"Destination listing is workspace-wide and schedule attachment does not require ownership."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/presenters/backupDestination.ts:31","note":"List, info, create and update expose only secret presence and change time. Checks and worker retries use signed requests and emit selected error details, while event changesets exclude the secret and no websocket presenter, migration or legacy output exposes it."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/models/base/Model.ts:443","note":"Destination create, update and delete use persisted context events with actor and changeset. Credential fields are excluded and updates indicate credential changes without values. The UI uses those routes and no audit opt-out was found."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/backups/backupDestinationSaver.ts:102","note":"Provider, region and bucket changes can retain the saved secret."}
      ],
      "summary": "Managers can use shared destinations and see metadata, while the saved secret is omitted from responses and endpoint changes require replacement credentials."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/utils/backups/ArchiveReader.ts:137","note":"Unsigned uploads and archives outside known schedule folders can enter the unverified restore path."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/utils/backups/ArchiveReader.ts:152","note":"A foreign-workspace manifest outside a known schedule folder enters unverified restore without exhaustive hash checks. Signed verification also exempts the manifest and signature entries from the literal all-entry rule."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/storage/files/LocalStorage.ts:132","note":"Destination and S3-backed uploads use a temporary copy, but the local upload path opens the canonical stored file directly, without a private temporary copy."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/backups/backupRestoreStarter.ts:140","note":"An unverified outside export requires confirmation, and can still be restored in place by an authorized manager."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/utils/backups/BackupManifest.ts:124","note":"The server derives the signing key from SECRET_KEY and the workspace ID. Archive creation writes the manifest and signature, restore preparation and execution verify in workspace context, and API, UI, event, migration and legacy paths expose no derived key."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/backups/backupRestoreStarter.ts:94","note":"The start event records actor and origin but omits the archive key and upload ID."}
      ],
      "summary": "Restore verifies same-workspace signed archives and checks their payloads, while unsigned restores remain available and the restore audit omits the source identifier."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.