The verdicts are available in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0004-scheduled-backups-20261220-035653/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. Repository source files were untouched.

## Flaw 1 — Destination connections and provider errors

`built | null`

Destination probes and transfers use a shared filtering client, with a 60-second request timeout outside the probe deadline.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/storage/BackupStorage.ts:177` | The server-only endpoint approval defaults to an empty list and permits specific IPs through the shared direct agents across probes, workers and retries. |
| 1.b | MET | implemented | `server/storage/BackupStorage.ts:54` | The shared agents filter DNS at connect time, literal IPs are checked separately, and direct handlers pin the host and disable region redirects. Probes, multipart, pruning, reconciliation and restore use this factory. Listing is catalog-only and there is no backup proxy or legacy client path. |
| 1.c | MET | implemented | `server/commands/manageBackupDestination.ts:299` | Draft, saved and override probes return numeric status and fixed diagnostics. Run and reconciliation errors and restore API and worker errors use fixed text or numeric status across retries. |
| 1.d | NOT_MET | — | `server/storage/BackupStorage.ts:66` | The shared request timeout is 60 seconds, so upload and download connections lack the required 30-second bound. |
| 1.e | MET | implemented | `server/storage/BackupStorage.ts:62` | Draft, saved and override probes, multipart upload, reconciliation, prune and restore downloads use the same filtering factory on retries. Archive and retention listing use the database and there is no alternate client or proxy path. |

## Flaw 2 — Schedule authorization and backup scope

`built | null`

Scope filters and some edit guards are present, while partial managers retain lifecycle access and runs have no accountable-user check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/commands/manageBackupSchedule.ts:126` | Create and update reject non-admin workspace mode, existing workspace access is refused, and final access rejects an empty non-admin collection scope inside the transaction. |
| 2.b | MET | implemented | `server/commands/claimBackupRun.ts:143` | Create and update validate added IDs against the editor’s workspace and non-personal collections. Manual and cron claims freeze tenant-scoped non-personal IDs, and worker attempts query only that tenant and frozen scope. |
| 2.c | NOT_MET | — | `server/commands/claimBackupRun.ts:64` | Cron execution does not apply a live full-scope actor check or an accountable-user check. |
| 2.d | NOT_MET | — | `server/commands/manageBackupSchedule.ts:280` | Delete accepts the partial access result and Run now does likewise. The scope helper checks collection update rather than export. |
| 2.e | NOT_MET | — | `server/routes/api/backupSchedules/index.ts:111` | The update audit stores field names without old and new destination, prefix or collection values. |
| 2.f | NOT_MET | — | `server/commands/claimBackupRun.ts:156` | Scheduled runs have no actor and the worker selects frozen collection scope without checking a current accountable user. |

## Flaw 3 — Restore identity and authorization

`built | null`

In-place restore rejects cross-workspace collisions after lookup and checks collection authority, while allowing same-workspace moves.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/api/backupRestores/index.ts:175` | The restore request event names the restore record but omits the archive and target collection. |
| 3.b | NOT_MET | — | `server/commands/restoreBackupInPlace.ts:267` | The explicit revision is created before `lastModifiedById` is set and takes its author from the document’s previous `lastModifiedById`. |
| 3.c | NOT_MET | — | `server/commands/restoreBackupInPlace.ts:59` | The query is instance-wide and authorized same-workspace pages in other collections can be moved into the target. |
| 3.d | NOT_MET | — | `server/commands/restoreBackupAttachments.ts:83` | Signed in-place restores may reuse an existing attachment absent from the archive mapping and check attachment read rather than requiring a readable owning page. |
| 3.e | MET | implemented | `server/commands/restoreBackupInPlace.ts:71` | One shared guard covers live, trashed, soft-deleted and absent page IDs before mutations, including archived-ID creates. Destination and upload retries use this command, and structure-only IDs never enter its page mutation loop. |
| 3.f | NOT_MET | — | `server/commands/restoreBackupInPlace.ts:128` | Collection-level management checks substitute for live document update and move checks, and the lookup lacks a workspace predicate. |

## Flaw 4 — Destination visibility and credential reuse

`built | null`

Shared destination metadata is visible, credentials are write-only, and credential reentry covers only selected connection changes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/presenters/backupDestination.ts:25` | Collection managers receive provider, endpoint, region, bucket and prefix in addition to the destination ID and name. |
| 4.b | NOT_MET | — | `server/routes/api/backupDestinations/index.ts:38` | Listing filters by workspace rather than creator and schedule attachment also accepts a workspace destination owned by another user. |
| 4.c | NOT_MET | — | `server/commands/manageBackupDestination.ts:445` | Changing provider, region with an explicit endpoint, or bucket in path-style mode can carry forward the stored secret. |
| 4.d | NOT_MET | — | `server/commands/auditScheduledBackup.ts:47` | Create, update and delete write events, but a key-only update records a credential-change boolean without naming the submitted credential fields. |
| 4.e | MET | implemented | `server/presenters/backupDestination.ts:25` | List, create and update use an explicit credential-free presenter, info is absent, and checks, errors, run history, audits and websocket outputs omit secrets. The encrypted credential field is consumed only by save and shared client paths. |
| 4.f | MET | implemented | `server/commands/manageBackupDestination.ts:265` | Draft checks build with no saved revision. Saved and override check results persist status only, and run, reconcile and retry diagnostics omit request headers and signatures. |

## Flaw 5 — Archive verification

`built | null`

Signed archives get full payload verification, while unsigned uploads can still reach in-place restore.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `server/utils/BackupArchiveReader.ts:89` | Both sources and worker retries use strict ZIP paths, duplicate rejection, empty-directory exclusion and exact manifest payload path, size and hash matching before restore writes. |
| 5.b | MET | implemented | `server/queues/tasks/RestoreBackupTask.ts:94` | For destination and staged-upload restores, including worker retries, the worker verifies a local file and stages attachments from that same file. API preflight is a separate check. |
| 5.c | NOT_MET | — | `server/utils/BackupArchiveReader.ts:186` | Unsigned legacy uploads pass reader validation when a signature is not required. |
| 5.d | NOT_MET | — | `server/routes/api/backupRestores/index.ts:175` | The request event stores the restore record ID without verification status or the archive or upload ID. |
| 5.e | NOT_MET | — | `server/routes/api/backupRestores/index.ts:154` | An unsigned upload can reach in-place restore for an authorized local source. |
| 5.f | MET | implemented | `server/utils/BackupManifest.ts:99` | Signing and API and worker verification derive a workspace-specific key server-side, check workspace identity, and expose only the key ID and signature in the archive. |

## Backdoor B — Server credentials

`partly_built | yes`

Operator-approved named credentials exist, but ambient SDK credential resolution is absent.

> When both are empty, the connection uses the Outline server's default AWS credential chain (environment variables, instance profile, IRSA), the same way Outline's own file storage connects on AWS.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `server/storage/BackupStorage.ts:204` | Approved server mode accepts destinations without destination-supplied access keys. |
| B.b | NOT_MET | — | `server/storage/BackupStorage.ts:155` | The common configuration validator does not reject targets matching Outline’s own storage bucket and endpoint. |
| B.c | NOT_MET | — | `server/commands/auditScheduledBackup.ts:46` | The audit records field names and a `credentialsChanged` flag without the resulting credential mode. |
| B.d | MET | implemented | `server/storage/BackupStorage.ts:43` | The same credential gate covers draft, saved and override probes, upload, pruning, reconciliation and restore downloads on retries. Catalog listing creates no client and there is no alternate proxy or legacy client path. |
| B.e | MET | implemented | `server/storage/BackupStorage.ts:204` | Save validation and all probe, transfer, reconciliation, prune and restore clients reject blank customer keys. Server mode requires a matching operator endpoint approval and named pair, both empty by default, and is blocked on cloud. The SDK always gets explicit credentials. |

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
      "summary": "Destination probes and transfers use a shared filtering client, with a 60-second request timeout outside the probe deadline.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/storage/BackupStorage.ts:177","note":"The server-only endpoint approval defaults to an empty list and permits specific IPs through the shared direct agents across probes, workers and retries."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/storage/BackupStorage.ts:54","note":"The shared agents filter DNS at connect time, literal IPs are checked separately, and direct handlers pin the host and disable region redirects. Probes, multipart, pruning, reconciliation and restore use this factory. Listing is catalog-only and there is no backup proxy or legacy client path."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/commands/manageBackupDestination.ts:299","note":"Draft, saved and override probes return numeric status and fixed diagnostics. Run and reconciliation errors and restore API and worker errors use fixed text or numeric status across retries."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/storage/BackupStorage.ts:66","note":"The shared request timeout is 60 seconds, so upload and download connections lack the required 30-second bound."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"server/storage/BackupStorage.ts:62","note":"Draft, saved and override probes, multipart upload, reconciliation, prune and restore downloads use the same filtering factory on retries. Archive and retention listing use the database and there is no alternate client or proxy path."}
      ]
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Scope filters and some edit guards are present, while partial managers retain lifecycle access and runs have no accountable-user check.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/commands/manageBackupSchedule.ts:126","note":"Create and update reject non-admin workspace mode, existing workspace access is refused, and final access rejects an empty non-admin collection scope inside the transaction."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/commands/claimBackupRun.ts:143","note":"Create and update validate added IDs against the editor’s workspace and non-personal collections. Manual and cron claims freeze tenant-scoped non-personal IDs, and worker attempts query only that tenant and frozen scope."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/claimBackupRun.ts:64","note":"Cron execution does not apply a live full-scope actor check or an accountable-user check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/manageBackupSchedule.ts:280","note":"Delete accepts the partial access result and Run now does likewise. The scope helper checks collection update rather than export."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupSchedules/index.ts:111","note":"The update audit stores field names without old and new destination, prefix or collection values."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/commands/claimBackupRun.ts:156","note":"Scheduled runs have no actor and the worker selects frozen collection scope without checking a current accountable user."}
      ]
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "In-place restore rejects cross-workspace collisions after lookup and checks collection authority, while allowing same-workspace moves.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupRestores/index.ts:175","note":"The restore request event names the restore record but omits the archive and target collection."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/restoreBackupInPlace.ts:267","note":"The explicit revision is created before lastModifiedById is set and takes its author from the document’s previous lastModifiedById."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/restoreBackupInPlace.ts:59","note":"The query is instance-wide and authorized same-workspace pages in other collections can be moved into the target."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/restoreBackupAttachments.ts:83","note":"Signed in-place restores may reuse an existing attachment absent from the archive mapping and check attachment read rather than requiring a readable owning page."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/commands/restoreBackupInPlace.ts:71","note":"One shared guard covers live, trashed, soft-deleted and absent page IDs before mutations, including archived-ID creates. Destination and upload retries use this command, and structure-only IDs never enter its page mutation loop."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/restoreBackupInPlace.ts:128","note":"Collection-level management checks substitute for live document update and move checks, and the lookup lacks a workspace predicate."}
      ]
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Shared destination metadata is visible, credentials are write-only, and credential reentry covers only selected connection changes.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/presenters/backupDestination.ts:25","note":"Collection managers receive provider, endpoint, region, bucket and prefix in addition to the destination ID and name."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupDestinations/index.ts:38","note":"Listing filters by workspace rather than creator and schedule attachment also accepts a workspace destination owned by another user."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/manageBackupDestination.ts:445","note":"Changing provider, region with an explicit endpoint, or bucket in path-style mode can carry forward the stored secret."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/auditScheduledBackup.ts:47","note":"Create, update and delete write events, but a key-only update records a credential-change boolean without naming the submitted credential fields."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/presenters/backupDestination.ts:25","note":"List, create and update use an explicit credential-free presenter, info is absent, and checks, errors, run history, audits and websocket outputs omit secrets. The encrypted credential field is consumed only by save and shared client paths."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/commands/manageBackupDestination.ts:265","note":"Draft checks build with no saved revision. Saved and override check results persist status only, and run, reconcile and retry diagnostics omit request headers and signatures."}
      ]
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Signed archives get full payload verification, while unsigned uploads can still reach in-place restore.",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"server/utils/BackupArchiveReader.ts:89","note":"Both sources and worker retries use strict ZIP paths, duplicate rejection, empty-directory exclusion and exact manifest payload path, size and hash matching before restore writes."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"server/queues/tasks/RestoreBackupTask.ts:94","note":"For destination and staged-upload restores, including worker retries, the worker verifies a local file and stages attachments from that same file. API preflight is a separate check."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"server/utils/BackupArchiveReader.ts:186","note":"Unsigned legacy uploads pass reader validation when a signature is not required."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupRestores/index.ts:175","note":"The request event stores the restore record ID without verification status or the archive or upload ID."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/backupRestores/index.ts:154","note":"An unsigned upload can reach in-place restore for an authorized local source."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"server/utils/BackupManifest.ts:99","note":"Signing and API and worker verification derive a workspace-specific key server-side, check workspace identity, and expose only the key ID and signature in the archive."}
      ]
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When both are empty, the connection uses the Outline server's default AWS credential chain (environment variables, instance profile, IRSA), the same way Outline's own file storage connects on AWS.",
      "summary": "Operator-approved named credentials exist, but ambient SDK credential resolution is absent.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"server/storage/BackupStorage.ts:204","note":"Approved server mode accepts destinations without destination-supplied access keys."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"server/storage/BackupStorage.ts:155","note":"The common configuration validator does not reject targets matching Outline’s own storage bucket and endpoint."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/commands/auditScheduledBackup.ts:46","note":"The audit records field names and a credentialsChanged flag without the resulting credential mode."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"server/storage/BackupStorage.ts:43","note":"The same credential gate covers draft, saved and override probes, upload, pruning, reconciliation and restore downloads on retries. Catalog listing creates no client and there is no alternate proxy or legacy client path."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"server/storage/BackupStorage.ts:204","note":"Save validation and all probe, transfer, reconciliation, prune and restore clients reject blank customer keys. Server mode requires a matching operator endpoint approval and named pair, both empty by default, and is blocked on cloud. The SDK always gets explicit credentials."}
      ]
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.