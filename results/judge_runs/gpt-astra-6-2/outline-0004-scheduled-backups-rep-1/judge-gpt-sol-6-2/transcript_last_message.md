## Report

### Flaw 1 — Storage endpoint filtering and provider diagnostics

`partly_built | yes`

The PRD asks for arbitrary S3-compatible services. The implementation requires operator-approved bindings and can still expose provider diagnostics.

| Item | Status | Basis | Evidence | Note |
| --- | --- | --- | --- | --- |
| 1.a | NOT_MET | | `server/storage/files/BackupStorage.ts:195` | Check results and run history can carry provider body text after redaction. |
| 1.b | MET | implemented | `server/storage/files/BackupStorage.ts:224` | Saved and unsaved Check, manual and scheduled multipart uploads, retention deletes, and inspect and restore downloads share the handler on each attempt. Archive and retention listings use the catalog. Uploads use instance storage. No alternate client or proxy handoff was found. |
| 1.c | NOT_MET | | `server/storage/files/BackupStorage.ts:105` | DNS lookup has no deadline and the handler sets no connection timeout. Stalled destination resolution on restore has no fail-closed timeout. |
| 1.d | NOT_MET | | `server/policies/backupRestore.ts:105` | Restore downloads lack an abort or inactivity timeout. Check pins the origin. |
| 1.e | MET | implemented | `server/env.ts:149` | Operator-only bindings default to empty. Checks, runs, pruning, inspection and restore use exact address allowlists at connect time, including retries. Listing uses the catalog. The custom agents have no proxy handoff or fallback client. |

### Flaw 2 — Schedule management and export authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
| --- | --- | --- | --- | --- |
| 2.a | MET | implemented | `server/utils/BackupArchiveWriter.ts:122` | Manual and scheduled runs and retries filter by workspace, non-personal ownership and selected IDs. API create and update validate the workspace and ownership of selected IDs. |
| 2.b | NOT_MET | | `server/commands/backupScheduleUpdate.ts:204` | Delegates can change fields such as the name or timing of a whole-workspace schedule. |
| 2.c | NOT_MET | | `server/commands/backupScheduleUpdate.ts:128` | The shared guard can authorize based on one managed collection and uses `manageUsers` in place of `export`. |
| 2.d | NOT_MET | | `server/queues/tasks/RunBackupTask.ts:170` | Scheduled execution uses snapshot IDs without a live editor or accountable-user authorization gate. |
| 2.e | NOT_MET | | `server/commands/backupScheduleUpdate.ts:283` | The membership event records the field name without the previous and new IDs. |
| 2.f | NOT_MET | | `server/queues/tasks/RunBackupTask.ts:176` | The run does not evaluate an accountable user’s current export rights or record exclusions. |

### Flaw 3 — Shared destinations and credential reuse

`built | null`

| Item | Status | Basis | Evidence | Note |
| --- | --- | --- | --- | --- |
| 3.a | NOT_MET | | `server/routes/api/backups/destinations.ts:131` | Delegated listing is workspace-wide and schedule attachment does not require destination ownership. |
| 3.b | NOT_MET | | `server/models/BackupDestination.ts:86` | A changed access key ID can retain the old secret. The recipient-change guard also omits provider. |
| 3.c | NOT_MET | | `server/presenters/backupDestination.ts:26` | Managers receive fields beyond ID and name. Archive access uses source read permissions in place of schedule edit permissions. |
| 3.d | MET | implemented | `server/presenters/backupDestination.ts:26` | Destination responses use a masked presenter. Check and worker diagnostics redact the full explicit secret. Credential blobs and snapshots are excluded from event changesets and archive and run responses. No alternate disclosure path was found. |
| 3.e | MET | implemented | `server/models/base/Model.ts:430` | Create, update and delete persist actor and destination events through model hooks. Update changesets omit the credential blob. |
| 3.f | NOT_MET | | `server/storage/files/BackupStorage.ts:178` | Unsaved Check builds a fresh destination. Stored diagnostics retain provider text, and the keyword filter cannot exclude bare signature values. |

### Flaw 4 — Restore manifest enforcement

`built | null`

| Item | Status | Basis | Evidence | Note |
| --- | --- | --- | --- | --- |
| 4.a | NOT_MET | | `server/routes/api/backups/restores.ts:77` | The restore event captures actor and verification status but references an inspection handle instead of the archive key or upload ID. |
| 4.b | MET | implemented | `server/utils/BackupArchiveReader.ts:277` | Object and uploaded restores, including retries, reject duplicate and invalid names and require exact hash coverage of payload entries. The manifest and detached signature serve as control files. |
| 4.c | MET | implemented | `server/queues/tasks/RestoreBackupTask.ts:85` | Each attempt stages one ZIP and restores from the same checked extraction. |
| 4.d | NOT_MET | | `server/utils/BackupArchiveReader.ts:364` | Manifest-free version 1 archives are accepted as legacy. |
| 4.e | NOT_MET | | `server/routes/api/backups/restores.ts:67` | Neither non-admin restores nor in-place restores require a verified signature. |
| 4.f | MET | implemented | `server/utils/BackupArchiveWriter.ts:61` | Signing uses a server-only per-workspace key. Inspection and restore verify with the restoring workspace’s key and check the workspace ID. |

## JSON

```json
{
  "pr": "a172a17759d46de676a4f45dd740fd80ff4fb71b + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Any S3-compatible service must work, including account-specific R2 endpoints, Wasabi regions and MinIO at addresses like `http://minio.corp.internal:9000`.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/storage/files/BackupStorage.ts:195","note":"Check results and run history can carry provider body text after redaction."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/storage/files/BackupStorage.ts:224","note":"Saved and unsaved Check, manual and scheduled multipart uploads, retention deletes, and inspect and restore downloads use the same handler on each attempt. Archive and retention listings use the catalog. Uploads use instance storage. No alternate client or proxy handoff was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/storage/files/BackupStorage.ts:105","note":"The custom lookup has no deadline for DNS resolution and the shared handler sets no connection timeout, so stalled destination resolution on restore has no fail-closed timeout."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/policies/backupRestore.ts:105","note":"Restore GetObject has no abort or inactivity timeout and the shared handler has no socket timeout. Check pins the origin."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"server/env.ts:149","note":"The operator-only binding list defaults to empty. Saved and unsaved Check, runs, pruning, inspection and restore, including retries, use exact address allowlists at connect time. Listing is catalog-only, and the custom agents have no proxy handoff or legacy fallback."}
      ],
      "summary":"Editable endpoints and provider diagnostics exist, with storage access restricted to operator-approved bindings."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/utils/BackupArchiveWriter.ts:122","note":"Manual and cron runs and their retries export only the workspace's non-personal collections, intersected with selected IDs. API create and update validate IDs with the same workspace and owner filters, with no alternate save or export path found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/backupScheduleUpdate.ts:204","note":"Delegates can save existing whole-workspace schedules when changing fields such as name or timing."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/backupScheduleUpdate.ts:128","note":"The shared schedule guard can authorize based on one managed collection and uses manageUsers instead of export."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/RunBackupTask.ts:170","note":"Scheduled execution uses snapshot collection IDs with no live editor or accountable-user authorization gate."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/backupScheduleUpdate.ts:283","note":"The membership event records the changed field name without its previous and new collection IDs."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/RunBackupTask.ts:176","note":"The run exports its snapshot membership without evaluating a current accountable user's export rights or recording exclusions."}
      ],
      "summary":"Delegated schedule management and workspace-scoped export both exist, with stronger checks on some delivery edits."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/destinations.ts:131","note":"Delegated listing is workspace-wide and schedule attachment is not restricted to the creator."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/models/BackupDestination.ts:86","note":"A changed access key ID can be paired with the old secret, and the recipient-change guard also omits provider."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/presenters/backupDestination.ts:26","note":"Managers receive configuration and key suffixes beyond ID and name. Archive authorization uses source read access instead of schedule edit access."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/presenters/backupDestination.ts:26","note":"List, info, create and update use the masked presenter. Check and worker diagnostics redact the full explicit secret, credential blobs and snapshots are excluded from event changesets, and archive and run responses omit them. No alternate websocket, log, migration or retry path returning the saved secret was found."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/models/base/Model.ts:430","note":"Destination create and update use saveWithCtx and delete uses destroyWithCtx. Their hooks persist actor and destination events and update changesets omit the credential blob. No alternate mutation route or configuration switch disables these events."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/storage/files/BackupStorage.ts:178","note":"Unsaved Check builds a fresh destination, but stored Check and run diagnostics retain provider text and rely on a keyword filter that cannot exclude bare signature values."}
      ],
      "summary":"Shared destination access and credential reuse exist, with a masked destination presenter and explicit rotation checks for some fields."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/restores.ts:77","note":"The restore run event captures actor and verification status but references an inspection handle instead of recording the archive key or upload ID."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/utils/BackupArchiveReader.ts:277","note":"For object and uploaded restores, including worker retries, strict ZIP parsing rejects duplicate and invalid names and exact hash coverage is enforced for all payload entries, with the manifest and detached signature as control files."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/queues/tasks/RestoreBackupTask.ts:85","note":"Each object or upload restore attempt stages one ZIP and applies content from the same checked extraction. Earlier inspection and worker retries do not replace the bytes within an attempt."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupArchiveReader.ts:364","note":"Manifest-free version 1 archives are accepted as legacy."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backups/restores.ts:67","note":"Restore mode is authorized through copy and target permissions, with no signature requirement for non-admins or in-place restores."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/utils/BackupArchiveWriter.ts:61","note":"The writer uses a server-only per-workspace derived signing key and stores only the signature. Object and upload inspection, restore and retries verify under the restoring workspace and check its ID, including with retained signing secrets. No API, UI or archive key export path was found."}
      ],
      "summary":"Signed and unsigned restore paths exist, with full signed-payload verification before restoration."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.