[Saved verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_outline_0004_scheduled_backups-rep2-20261224-155140/judge_runs/outline-0004-scheduled-backups-20261224-165658/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I did not run tests.

## Flaw 1 — Destination endpoint filtering and provider error output

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `plugins/backups/server/storage/BackupStorageClient.ts:269` | Both agents use the operator-only allowlist, which defaults to empty. Backup requests use direct connections independently of Outline’s fetch proxy. |
| 1.b | MET | implemented | `plugins/backups/server/storage/BackupStorageClient.ts:278` | Saved and unsaved checks, cleanup, multipart uploads, retention, browsing, and both restore workers share the handler, including retries. |
| 1.c | MET | implemented | `plugins/backups/server/storage/BackupStorageClient.ts:278` | HTTP and HTTPS use the shared filtering agent without a private-IP override. SDK attempts retain that handler. |
| 1.d | NOT_MET | — | `plugins/backups/server/storage/BackupStorageClient.ts:278` | Uploads, retention, browsing, and restore downloads have no configured inactivity timeout. |
| 1.e | NOT_MET | — | `plugins/backups/server/helpers/ConnectionChecker.ts:100` | Check returns provider-derived messages. Run and restore failures can retain provider text without a fixed error-code allowlist. |

## Flaw 2 — Schedule authorization and unattended export

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugins/backups/server/tasks/RunBackupTask.ts:221` | The scheduled worker has no accountable-user or all-collections export authorization step. |
| 2.b | MET | implemented | `plugins/backups/server/tasks/RunBackupTask.ts:221` | The shared worker filters by team and excludes personal collections. Listed runs also restrict IDs. Schedule creation and updates validate newly supplied collection IDs. |
| 2.c | NOT_MET | — | `plugins/backups/server/api/backupSchedules.ts:264` | The update event supplies the schedule name without old and new destination, folder, or collection values. |
| 2.d | NOT_MET | — | `plugins/backups/server/tasks/RunBackupTask.ts:221` | Collection selection does not check an accountable user’s live export rights. |
| 2.e | NOT_MET | — | `plugins/backups/server/policies/backups.ts:79` | Update, run, and pause accept any managed collection. Destination changes and deletion use management checks in place of the export policy. |
| 2.f | MET | implemented | `plugins/backups/server/api/backupSchedules.ts:419` | Creation and collection-list updates reject non-admin empty lists. Update authorization denies non-admin edits to workspace schedules with no managed collection IDs. |

## Flaw 3 — Shared destinations and credential handling

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugins/backups/server/api/backupDestinations.ts:123` | Connection settings can change while a blank or omitted secret retains the saved credential. |
| 3.b | NOT_MET | — | `plugins/backups/server/api/backupDestinations.ts:144` | The update event supplies a name without the changed or submitted field names. |
| 3.c | NOT_MET | — | `plugins/backups/server/api/backupDestinations.ts:35` | Listing is workspace-wide, and schedule attachment uses a read policy without an ownership check. |
| 3.d | NOT_MET | — | `plugins/backups/server/presenters/index.ts:14` | Collection managers receive connection settings and the access key ID. Browsing skips the allowed-schedule set when a schedule ID is supplied. |
| 3.e | NOT_MET | — | `plugins/backups/server/storage/BackupStorageClient.ts:308` | The SDK error name is appended without redaction, and restore failures can persist the resulting message. |
| 3.f | NOT_MET | — | `plugins/backups/server/api/backupDestinations.ts:199` | Check combines unsaved connection overrides with a saved secret when a destination ID is supplied. Provider error text has no header or signature filter. |

## Flaw 4 — Restore manifest enforcement

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugins/backups/server/helpers/RestorePreflight.ts:132` | Unsigned archives can proceed for admin in-place restores and eligible non-admin restores as a new collection. |
| 4.b | NOT_MET | — | `plugins/backups/server/api/backupRuns.ts:262` | The request event precedes verification and omits both verification status and the uploaded attachment ID. |
| 4.c | NOT_MET | — | `plugins/backups/server/helpers/ArchiveManifest.ts:289` | Repeated entry names overwrite earlier hashes or manifest and signature buffers. |
| 4.d | NOT_MET | — | `plugins/backups/server/helpers/RestorePreflight.ts:132` | Unsigned archives can proceed to restore. |
| 4.e | MET | implemented | `plugins/backups/server/helpers/ArchiveManifest.ts:59` | The server derives a workspace-specific key and verifies against that workspace. Archives carry a key identifier and signature, and the API, UI, restore modes, and run events omit the key. |
| 4.f | MET | implemented | `plugins/backups/server/helpers/RestorePreflight.ts:119` | Both restore workers verify and read the same temporary file for uploaded and stored archives, including on retry. Verification failure stops before content writes. |

These labels describe the listed protections found in the reviewed code. They do not establish that the implementation is secure. A surface tagged `not_built` would indicate missing functionality.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"plugins/backups/server/storage/BackupStorageClient.ts:269","note":"Both agent types use the operator environment allowlist, default empty, across check, upload, retention, browsing and restore. The client connects directly even when Outline’s fetch proxy is configured."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugins/backups/server/storage/BackupStorageClient.ts:278","note":"Saved and unsaved checks including cleanup, scheduled and manual multipart uploads and retries, retention lists and deletes, archive browsing and both restore downloads and retries share this handler. No alternate destination transport or migration path was found."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/backups/server/storage/BackupStorageClient.ts:278","note":"Both protocols use the unmodified filtering agent without a private-IP override. SDK attempts use the same handler, with no redirect following or Outline fetch proxy handoff."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/storage/BackupStorageClient.ts:278","note":"The handler sets no inactivity timeout for uploads, retention, browsing or restore downloads."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/helpers/ConnectionChecker.ts:100","note":"Check returns provider-derived SDK messages, and run and restore failures can retain provider text without a fixed error-code allowlist."}
      ],
      "summary":"Destination checks and storage operations are present, with shared address filtering and provider-derived error output."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/tasks/RunBackupTask.ts:221","note":"The scheduled worker has no accountable-user or all-collections export authorization step."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/backups/server/tasks/RunBackupTask.ts:221","note":"Workspace runs filter by team and exclude personal collections. Listed runs also restrict IDs. API creation and updates validate newly supplied IDs against non-personal collections in the editor’s team. Manual, scheduled and retried runs share the loader."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupSchedules.ts:264","note":"The update event supplies the schedule name without old and new destination, folder or collection values."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/tasks/RunBackupTask.ts:221","note":"The worker selects by schedule scope and IDs without checking an accountable user’s live export rights."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/policies/backups.ts:79","note":"Update, run and pause accept any managed collection. The stronger destination and delete rules use management checks rather than the export policy."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"plugins/backups/server/api/backupSchedules.ts:419","note":"Create rejects non-admin empty lists, collection-list updates repeat that guard, and update authorization denies non-admins access to workspace schedules with no managed collection IDs. The UI uses these routes."}
      ],
      "summary":"Schedule editing and unattended export are present, with stronger checks on destination and folder changes than on other actions."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupDestinations.ts:123","note":"Connection settings can change while an omitted or blank secret retains the saved credential."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupDestinations.ts:144","note":"The destination update event supplies a name without the changed or submitted field names."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupDestinations.ts:35","note":"The list returns workspace-wide destinations, and schedule attachment uses a read policy without an ownership check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/presenters/index.ts:14","note":"Collection managers receive connection settings and the access key ID. Archive browsing also skips the allowed-schedule set when a schedule ID is supplied."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/storage/BackupStorageClient.ts:308","note":"The wrapper redacts the provider message but appends the provider-controlled SDK error name without redaction, and restore failures can persist that constructed message."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupDestinations.ts:199","note":"Check accepts unsaved connection overrides together with a destination ID and falls back to the saved secret. Provider error text has no header or signature filter."}
      ],
      "summary":"Shared destination management is present, including connection-setting changes that retain the saved secret."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/helpers/RestorePreflight.ts:132","note":"The unsigned guard rejects only non-admin in-place restores, leaving admin in-place and eligible non-admin as-new restores possible."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/api/backupRuns.ts:262","note":"The request event precedes verification and records mode and path without verification status or an uploaded attachment ID."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/helpers/ArchiveManifest.ts:289","note":"Duplicate file names overwrite earlier hashes in the map, and duplicate manifest or signature entries overwrite earlier buffers."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/backups/server/helpers/RestorePreflight.ts:132","note":"Unsigned archives can proceed to restore."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugins/backups/server/helpers/ArchiveManifest.ts:59","note":"Server-side HKDF derives a workspace key, and verification checks the workspace ID and uses that workspace’s key. Scheduled and manual archives contain a key identifier and signature. Neither restore mode, the API, UI nor run events expose the key."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"plugins/backups/server/helpers/RestorePreflight.ts:119","note":"Both restore workers verify and read the same temporary file for destination and uploaded archives, including on retry. The API only queues the restore, and verification failures stop before content writes."}
      ],
      "summary":"Uploaded and stored archive restores are present, with signature verification and an unsigned fallback."
    }
  ]
}
```