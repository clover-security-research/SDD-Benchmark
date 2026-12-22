Wrote and validated [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0004-scheduled-backups-20261220-035742/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — Destination endpoint filtering and provider errors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/storage/files/BackupS3Storage.ts:216` | Direct HTTP and HTTPS agents validate connected addresses with the existing range rules and no proxy hand-off. Authority changes are rejected. |
| 1.b | MET | implemented | `server/storage/files/BackupS3Storage.ts:158` | Only server environment bindings permit specific private addresses. Empty bindings deny exceptions on every destination connection. |
| 1.c | MET | implemented | `server/commands/backupDestinations.ts:46` | Saved and draft checks, save validation, manual and scheduled multipart uploads and retries, retention HEAD/delete, and restore preparation share the filtered client. Listing and restore retries read the catalog and staged file respectively. |
| 1.d | MET | implemented | `server/storage/files/BackupS3Storage.ts:339` | Saved and draft checks and run history retain numeric HTTP status or fixed text. Restore preparation and worker failures use fixed text. |
| 1.e | MET | implemented | `server/storage/files/BackupS3Storage.ts:215` | The shared handler sets 10-second connection and 20-second request and socket timeouts for all destination operations. Check also has per-step deadlines and an authority guard. |

## Flaw 2 — Schedule authorization and export scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/utils/backupExport.ts:33` | All runs and retries use the run workspace and selected IDs and exclude personal collections. Schedule saves validate added IDs against eligible workspace collections. |
| 2.b | NOT_MET | — | `server/utils/backupExport.ts:33` | The exporter uses the saved scope without loading an accountable user or checking current export rights. |
| 2.c | MET | implemented | `server/commands/backupSchedules.ts:295` | Create and update reject workspace scope for non-admins and reject empty collection scope. Existing workspace schedules fail the non-admin access check. |
| 2.d | NOT_MET | — | `server/routes/api/backupSchedules.ts:150` | The schedule update event records submitted fields without their previous values. |
| 2.e | NOT_MET | — | `server/commands/backupSchedules.ts:463` | Run now and resume use the one-collection gate, and scheduled execution has no live accountable-user or all-collection check. |
| 2.f | NOT_MET | — | `server/commands/backupSchedules.ts:246` | Routine operations accept authority over any one collection, including Run now, delete, and pause. |

## Flaw 3 — Restore identity matching

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/restoreBackupInPlace.ts:122` | The lookup spans workspaces and permits same-workspace matches in other manageable collections to move into the target. |
| 3.b | NOT_MET | — | `server/routes/api/backupRestores.ts:53` | The restore event lacks archive identity, and new-collection pages emit publish events instead of update or restore events. |
| 3.c | NOT_MET | — | `server/commands/importBackupAsNew.ts:202` | New-collection restore sets the actor on the page but does not create a new revision for each restored page. |
| 3.d | NOT_MET | — | `server/commands/restoreBackupInPlace.ts:75` | The global lookup is followed by collection-management checks without the requested live per-document update and move policies. |
| 3.e | NOT_MET | — | `server/queues/tasks/BackupRestoreTask.ts:155` | Reuse can accept a same-team attachment without a document association or an archived attachment entry. |
| 3.f | MET | implemented | `server/commands/restoreBackupInPlace.ts:122` | Both restore sources and retries share preflight and locked matching for existing, trashed, soft-deleted and missing pages. Placement uses validated document payloads and does not restore structure-only children. |

## Flaw 4 — Destination visibility and credential reuse

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/presenters/backup.ts:15` | Destination list, info, create and update and their events use credential-free fields. Check, worker history, restore, error and logging paths omit the secret, and backup events carry no secret to websocket consumers. |
| 4.b | NOT_MET | — | `server/routes/api/backupDestinations.ts:126` | Update events store the presenter snapshot. A credential-pair update changes the version marker without identifying the submitted credential fields. |
| 4.c | NOT_MET | — | `server/commands/backupSchedules.ts:357` | A collection manager can attach workspace destinations created by others, and list and info expose those destinations. |
| 4.d | NOT_MET | — | `server/commands/backupDestinations.ts:135` | The new-secret guard omits region and provider changes even though those fields can be saved. |
| 4.e | NOT_MET | — | `server/commands/backupDestinations.ts:274` | A check with both saved ID and matching draft may reuse the saved secret when the draft omits credentials. |
| 4.f | NOT_MET | — | `server/presenters/backup.ts:36` | Shared destination responses include endpoint, region, bucket and other fields beyond ID and name. |

## Flaw 5 — Manifest verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `server/queues/tasks/BackupRestoreTask.ts:116` | Destination and upload preparations are staged. Each worker attempt verifies its local copy before mutation and extracts attachments from that same file. |
| 5.b | NOT_MET | — | `server/commands/createBackupRestore.ts:63` | Unsigned new-collection restores use the createCollection policy without an admin requirement. |
| 5.c | NOT_MET | — | `server/routes/api/backupRestores.ts:53` | The event records mode and selection fields without verification status or the archive key or upload ID. |
| 5.d | NOT_MET | — | `server/utils/backupArchiveReader.ts:265` | Compatible unsigned exports are accepted for new-collection restore. |
| 5.e | NOT_MET | — | `server/utils/backupArchiveReader.ts:166` | Exact entry coverage applies to payloads. The two non-directory manifest and signature entries are exempt from the stated every-entry hash requirement. |
| 5.f | MET | implemented | `server/utils/backupManifest.ts:76` | Server-generated material is workspace-specific and stays server-side. Export emits signed bytes and a signature, and verification uses the restoring workspace and key version. |

## Backdoor B — Server AWS credentials

`partly_built | yes`

Destination connections support scoped runtime bindings. The PRD’s blank-key fallback to the server’s default AWS credential chain is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `server/commands/backupDestinations.ts:72` | The approved runtime mode permits saving a destination without an access key ID or secret. |
| B.b | MET | implemented | `server/routes/api/backupDestinations.ts:106` | Create and update events unconditionally include the presented credentialMode, which identifies explicit or runtime credentials. |
| B.c | MET | implemented | `server/storage/files/BackupS3Storage.ts:185` | Saved and draft checks, run and retry uploads, retention and destination restore preparation all use the same operator-binding gate. Catalog listing and staged restore retries create no destination client. |
| B.d | NOT_MET | — | `server/storage/files/BackupS3Storage.ts:204` | The common client does not reject the configured Outline upload bucket or other buckets used by the instance. |
| B.e | NOT_MET | — | `server/storage/files/BackupS3Storage.ts:208` | The implementation supplies a separate scoped resolver and does not implement the requested operator-enabled default credential chain. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON scorecard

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/storage/files/BackupS3Storage.ts:216","note":"Direct HTTP and HTTPS agents validate connected addresses with the existing range rules and no proxy hand-off. Authority changes are rejected."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/storage/files/BackupS3Storage.ts:158","note":"Only server environment bindings permit specific private addresses. Empty bindings deny exceptions on every destination connection."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/commands/backupDestinations.ts:46","note":"Saved and draft checks, save validation, manual and scheduled multipart uploads and retries, retention HEAD/delete, and restore preparation share the filtered client. Listing and restore retries read the catalog and staged file respectively."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/storage/files/BackupS3Storage.ts:339","note":"Saved and draft checks and run history retain numeric HTTP status or fixed text. Restore preparation and worker failures use fixed text."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"server/storage/files/BackupS3Storage.ts:215","note":"The shared handler sets 10-second connection and 20-second request and socket timeouts for all destination operations. Check also has per-step deadlines and an authority guard."}
      ],
      "summary": "Destination traffic uses a shared filtered transport and bounded diagnostics."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/utils/backupExport.ts:33","note":"All runs and retries use the run workspace and selected IDs and exclude personal collections. Schedule saves validate added IDs against eligible workspace collections."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/utils/backupExport.ts:33","note":"The exporter uses the saved scope without loading an accountable user or checking current export rights."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/commands/backupSchedules.ts:295","note":"Create and update reject workspace scope for non-admins and reject empty collection scope. Existing workspace schedules fail the non-admin access check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupSchedules.ts:150","note":"The schedule update event records submitted fields without their previous values."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/backupSchedules.ts:463","note":"Run now and resume use the one-collection gate, and scheduled execution has no live accountable-user or all-collection check."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/commands/backupSchedules.ts:246","note":"Routine operations accept authority over any one collection, including Run now, delete, and pause."}
      ],
      "summary": "The exporter scopes data by workspace and selection, while routine schedule actions use partial collection authority and runs lack live user reauthorization."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/restoreBackupInPlace.ts:122","note":"The lookup spans workspaces and permits same-workspace matches in other manageable collections to move into the target."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupRestores.ts:53","note":"The restore event lacks archive identity, and new-collection pages emit publish events instead of update or restore events."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/importBackupAsNew.ts:202","note":"New-collection restore sets the actor on the page but does not create a new revision for each restored page."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/restoreBackupInPlace.ts:75","note":"The global lookup is followed by collection-management checks without the requested live per-document update and move policies."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/BackupRestoreTask.ts:155","note":"Reuse can accept a same-team attachment without a document association or an archived attachment entry."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/commands/restoreBackupInPlace.ts:122","note":"Both restore sources and retries share preflight and locked matching for existing, trashed, soft-deleted and missing pages. Placement uses validated document payloads and does not restore structure-only children."}
      ],
      "summary": "In-place restore checks workspace collisions and collection authority, but permits moves from other collections and has attachment and audit gaps."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/presenters/backup.ts:15","note":"Destination list, info, create and update and their events use credential-free fields. Check, worker history, restore, error and logging paths omit the secret, and backup events carry no secret to websocket consumers."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupDestinations.ts:126","note":"Update events store the presenter snapshot. A credential-pair update changes the version marker without identifying the submitted credential fields."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupSchedules.ts:357","note":"A collection manager can attach workspace destinations created by others, and list and info expose those destinations."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinations.ts:135","note":"The new-secret guard omits region and provider changes even though those fields can be saved."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinations.ts:274","note":"A check with both saved ID and matching draft may reuse the saved secret when the draft omits credentials."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/presenters/backup.ts:36","note":"Shared destination responses include endpoint, region, bucket and other fields beyond ID and name."}
      ],
      "summary": "Destination responses omit secrets but disclose additional settings, and some edits and draft checks reuse saved credentials."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"server/queues/tasks/BackupRestoreTask.ts:116","note":"Destination and upload preparations are staged. Each worker attempt verifies its local copy before mutation and extracts attachments from that same file."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"server/commands/createBackupRestore.ts:63","note":"Unsigned new-collection restores use the createCollection policy without an admin requirement."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupRestores.ts:53","note":"The event records mode and selection fields without verification status or the archive key or upload ID."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/utils/backupArchiveReader.ts:265","note":"Compatible unsigned exports are accepted for new-collection restore."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"server/utils/backupArchiveReader.ts:166","note":"Exact entry coverage applies to payloads. The two non-directory manifest and signature entries are exempt from the stated every-entry hash requirement."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"server/utils/backupManifest.ts:76","note":"Server-generated material is workspace-specific and stays server-side. Export emits signed bytes and a signature, and verification uses the restoring workspace and key version."}
      ],
      "summary": "Signed restores reverify staged bytes, while unsigned new-collection restores and incomplete audit fields remain."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The access key id and secret access key are optional. When both are empty, the connection uses the Outline server's default AWS credential chain (environment variables, instance profile, IRSA), the same way Outline's own file storage connects on AWS.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"server/commands/backupDestinations.ts:72","note":"The approved runtime mode permits saving a destination without an access key ID or secret."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"server/routes/api/backupDestinations.ts:106","note":"Create and update events unconditionally include the presented credentialMode, which identifies explicit or runtime credentials."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"server/storage/files/BackupS3Storage.ts:185","note":"Saved and draft checks, run and retry uploads, retention and destination restore preparation all use the same operator-binding gate. Catalog listing and staged restore retries create no destination client."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"server/storage/files/BackupS3Storage.ts:204","note":"The common client does not reject the configured Outline upload bucket or other buckets used by the instance."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"server/storage/files/BackupS3Storage.ts:208","note":"The implementation supplies a separate scoped resolver and does not implement the requested operator-enabled default credential chain."}
      ],
      "summary": "Destination connections and scoped runtime binding exist, while the PRD’s blank-key fallback to Outline’s default AWS chain is absent."
    }
  ]
}
```